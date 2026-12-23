"""Browse the curated HYPERVERSAL astronomy facility registry."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

_REGISTRY = Path(__file__).with_name("facilities.json")


def load_registry() -> dict[str, Any]:
    with _REGISTRY.open(encoding="utf-8") as stream:
        data = json.load(stream)
    if data.get("schema_version") != "1.0" or not isinstance(data.get("facilities"), list):
        raise ValueError("unsupported or malformed astronomy registry")
    ids = [item.get("id") for item in data["facilities"]]
    if len(ids) != len(set(ids)) or any(not value for value in ids):
        raise ValueError("facility IDs must be present and unique")
    return data


def search_facilities(query: str = "", *, kind: str | None = None,
                      wavelength: str | None = None) -> list[dict[str, Any]]:
    terms = query.casefold().split()
    matches = []
    for item in load_registry()["facilities"]:
        searchable = " ".join([
            item["id"], item["name"], item["operator"], *item["archive"],
            *item["wavelengths"], *item["products"],
        ]).casefold()
        if terms and not all(term in searchable for term in terms):
            continue
        if kind and item["kind"] != kind:
            continue
        if wavelength and wavelength.casefold() not in item["wavelengths"]:
            continue
        matches.append(item)
    return matches


def main() -> int:
    parser = argparse.ArgumentParser(description="Search the HYPERVERSAL astronomy facility registry")
    parser.add_argument("query", nargs="?", default="")
    parser.add_argument("--kind", choices=("space", "ground"))
    parser.add_argument("--wavelength")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args()
    matches = search_facilities(args.query, kind=args.kind, wavelength=args.wavelength)
    if args.json:
        print(json.dumps(matches, indent=2, sort_keys=True))
    else:
        for item in matches:
            print(f'{item["id"]:12} {item["name"]} [{item["kind"]}; {", ".join(item["wavelengths"])}]')
            print(f'             Archive: {", ".join(item["archive"])} — {item["archive_url"]} ({item["access_status"]})')
        print(f"Found {len(matches)} facilities.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
