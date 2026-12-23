"""Federated astronomy archive search with explicit per-archive query capabilities.

The dispatcher never invents ADQL table names or silently converts object names
into sky coordinates. Provider adapters remain independently testable.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROVIDERS = ("heasarc", "irsa", "eso", "mast", "noirlab")
TAP_PROVIDERS = ("heasarc", "irsa", "eso")

_FIELD_ALIASES = {
    "obs_id": ("obs_id", "observation_id", "obsid", "observation"),
    "target_name": ("target_name", "object", "object_name", "target", "targetid"),
    "ra": ("s_ra", "ra", "ra_deg", "raj2000"),
    "dec": ("s_dec", "dec", "dec_deg", "dej2000"),
    "instrument": ("instrument_name", "instrument", "instrume"),
    "start_time": ("t_min", "start_time", "date_obs", "dateobs", "obs_start"),
    "end_time": ("t_max", "end_time", "obs_end"),
    "dataproduct_type": ("dataproduct_type", "dataproducttype", "product_type"),
    "access_url": ("access_url", "data_url", "product_url", "download_url"),
}


def _normalise_row(row: dict[str, Any]) -> dict[str, Any]:
    """Return a shallow normalized view while preserving all provider fields."""
    by_lower = {str(key).casefold(): key for key in row}
    normalized: dict[str, Any] = {}
    for canonical, aliases in _FIELD_ALIASES.items():
        for alias in aliases:
            original = by_lower.get(alias.casefold())
            if original is not None and row[original] not in (None, ""):
                normalized[canonical] = row[original]
                break
    return {"normalized": normalized, "raw": row}


def _rows_from_report(report: dict[str, Any]) -> list[dict[str, Any]]:
    rows = report.get("results", [])
    if not isinstance(rows, list):
        raise ValueError("provider report 'results' must be a list")
    return [item for item in rows if isinstance(item, dict)]


def _query_provider(provider: str, *, ra: float | None, dec: float | None,
                    radius: float, object_name: str | None,
                    tap_adql: str | None, timeout: int, limit: int) -> dict[str, Any]:
    if provider in TAP_PROVIDERS:
        if not tap_adql:
            return {"status": "not_queried", "reason":
                    "TAP requires explicit provider-specific ADQL; inspect TAP_SCHEMA first."}
        module = importlib.import_module(f".{provider}", package=__package__)
        return module.search(tap_adql, max_records=limit, timeout=timeout)

    if provider == "mast":
        if ra is None or dec is None:
            return {"status": "not_queried", "reason":
                    "MAST adapter currently supports a sky-coordinate cone search only."}
        module = importlib.import_module(".mast", package=__package__)
        return module.search_cone(ra, dec, radius, timeout=timeout)

    if provider == "noirlab":
        if not object_name:
            return {"status": "not_queried", "reason":
                    "NOIRLab adapter currently supports metadata substring search by object name."}
        module = importlib.import_module(".noirlab", package=__package__)
        return module.search_metadata("object", object_name, limit=limit)

    raise ValueError(f"unknown provider: {provider}")


def federated_search(*, providers: tuple[str, ...] = PROVIDERS,
                     ra: float | None = None, dec: float | None = None,
                     radius: float = 0.2, object_name: str | None = None,
                     tap_adql: dict[str, str] | None = None,
                     timeout: int = 60, limit: int = 100) -> dict[str, Any]:
    """Query compatible selected archives; isolate failures per provider."""
    selected = tuple(dict.fromkeys(providers))
    unknown = set(selected) - set(PROVIDERS)
    if unknown:
        raise ValueError(f"unsupported providers: {', '.join(sorted(unknown))}")
    if not selected:
        raise ValueError("select at least one archive")
    if (ra is None) != (dec is None):
        raise ValueError("RA and Dec must be supplied together")
    if ra is not None and not 0 <= ra < 360:
        raise ValueError("RA must be in [0, 360) degrees")
    if dec is not None and not -90 <= dec <= 90:
        raise ValueError("Dec must be in [-90, 90] degrees")
    if not 0 < radius <= 10:
        raise ValueError("radius must be in (0, 10] degrees")
    if not 1 <= limit <= 10000:
        raise ValueError("limit must be between 1 and 10000")
    if timeout <= 0:
        raise ValueError("timeout must be positive")

    started = datetime.now(timezone.utc).isoformat()
    per_archive: dict[str, Any] = {}
    merged: list[dict[str, Any]] = []
    for provider in selected:
        try:
            report = _query_provider(
                provider, ra=ra, dec=dec, radius=radius,
                object_name=object_name, tap_adql=(tap_adql or {}).get(provider),
                timeout=timeout, limit=limit,
            )
            if report.get("status") == "not_queried":
                per_archive[provider] = report
                continue
            rows = _rows_from_report(report)
            normalized = [_normalise_row(row) for row in rows]
            per_archive[provider] = {
                "status": "success",
                "archive_report": report,
                "record_count": len(rows),
                "results": normalized,
            }
            merged.extend({"archive": provider, **row} for row in normalized)
        except ModuleNotFoundError as exc:
            per_archive[provider] = {
                "status": "unavailable",
                "error_type": type(exc).__name__,
                "error": str(exc),
                "reason": "The corresponding archive adapter is not present on this branch yet.",
            }
        except Exception as exc:  # provider failures must not erase other archive results
            per_archive[provider] = {
                "status": "error",
                "error_type": type(exc).__name__,
                "error": str(exc),
            }

    payload = {
        "schema_version": "1.0",
        "kind": "hyperversal-federated-astronomy-search",
        "started_at": started,
        "query": {
            "providers": list(selected), "ra_deg": ra, "dec_deg": dec,
            "radius_deg": radius, "object_name": object_name,
            "tap_adql": tap_adql or {}, "timeout_seconds": timeout,
            "limit_per_archive": limit,
        },
        "archives": per_archive,
        "record_count": len(merged),
        "results": merged,
        "limitations": [
            "Object-name search is currently supported only by the NOIRLab metadata adapter.",
            "MAST currently supports coordinate cone search only.",
            "HEASARC, IRSA and ESO require explicit provider-specific ADQL; table names are never guessed.",
            "Provider schemas and units are preserved in raw rows; normalization is a convenience view, not scientific validation.",
            "No archive product files are downloaded, calibrated, or scientifically interpreted.",
        ],
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    payload["manifest_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Federated search across HYPERVERSAL astronomy archives")
    parser.add_argument("--provider", action="append", choices=(*PROVIDERS, "all"),
                        help="repeat to select archives; defaults to all")
    parser.add_argument("--ra", type=float, help="ICRS right ascension in degrees")
    parser.add_argument("--dec", type=float, help="ICRS declination in degrees")
    parser.add_argument("--radius", type=float, default=0.2, help="MAST cone radius in degrees")
    parser.add_argument("--object", dest="object_name", help="object-name substring (NOIRLab)")
    parser.add_argument("--adql", action="append", default=[], metavar="ARCHIVE=SELECT",
                        help="explicit ADQL for HEASARC, IRSA or ESO; repeat per archive")
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--output", required=True, help="write JSON report to this path")
    args = parser.parse_args()
    adql: dict[str, str] = {}
    for entry in args.adql:
        provider, sep, query = entry.partition("=")
        if not sep or provider not in TAP_PROVIDERS or not query.strip():
            parser.error("--adql must be ARCHIVE=SELECT, where ARCHIVE is heasarc, irsa or eso")
        if provider in adql:
            parser.error(f"ADQL supplied more than once for {provider}")
        adql[provider] = query
    providers = tuple(PROVIDERS if not args.provider or "all" in args.provider else args.provider)
    report = federated_search(
        providers=providers, ra=args.ra, dec=args.dec, radius=args.radius,
        object_name=args.object_name, tap_adql=adql,
        timeout=args.timeout, limit=args.limit,
    )
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
                           encoding="utf-8")
    print(f"Archived {report['record_count']} records from "
          f"{sum(x.get('status') == 'success' for x in report['archives'].values())} archive(s); "
          f"manifest SHA-256 {report['manifest_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
