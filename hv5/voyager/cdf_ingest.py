"""Provenance-preserving reader for local NASA Common Data Format files.

The reader deliberately preserves stored values and CDF attributes. It does not
reinterpret fill values, infer physical units, calibrate measurements, or claim
that a file is authentic merely because its metadata names a mission.
"""
from __future__ import annotations

import base64
import hashlib
import math
from datetime import date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


def _json_value(value: Any) -> Any:
    """Convert CDF/numpy values to loss-minimizing JSON-compatible values."""
    if hasattr(value, "tolist"):
        return _json_value(value.tolist())
    if hasattr(value, "item"):
        return _json_value(value.item())
    if isinstance(value, dict):
        return {str(key): _json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_value(item) for item in value]
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, bytes):
        return {"__bytes_base64__": base64.b64encode(value).decode("ascii")}
    if isinstance(value, complex):
        return {"__complex__": {"real": _json_value(value.real), "imag": _json_value(value.imag)}}
    if isinstance(value, float) and not math.isfinite(value):
        return {"__float__": repr(value)}
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return {"__repr__": repr(value), "__type__": type(value).__name__}


def _object_fields(value: Any) -> dict[str, Any]:
    """Expose public fields from cdflib's variable-information record."""
    if hasattr(value, "_asdict"):
        return _json_value(value._asdict())
    if hasattr(value, "__dict__"):
        return _json_value({
            key: item for key, item in vars(value).items()
            if not key.startswith("_")
        })
    return {"representation": repr(value)}


def ingest_cdf(
    path: str | Path,
    *,
    source_url: str,
    retrieved_at: str,
    license_note: str,
    dataset_id: str,
    max_records: int | None = None,
    variables: list[str] | None = None,
) -> dict[str, Any]:
    """Read a local CDF file and return raw values plus provenance/metadata.

    max_records is an explicit truncation limit per variable. When omitted,
    the complete contents of every selected variable are read.
    """
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(source)
    parsed = urlparse(source_url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("source_url must be an absolute http(s) URL")
    if not retrieved_at.strip() or not license_note.strip() or not dataset_id.strip():
        raise ValueError("retrieved_at, license_note and dataset_id are required")
    if max_records is not None and max_records < 1:
        raise ValueError("max_records must be a positive integer")

    try:
        import cdflib
    except ImportError as exc:
        raise RuntimeError(
            "CDF support is optional; install with python -m pip install 'hyperversal-v[voyager]'"
        ) from exc

    raw = source.read_bytes()
    cdf = cdflib.CDF(str(source), validate=True)
    info = cdf.cdf_info()
    z_variables = list(getattr(info, "zVariables", None) or [])
    r_variables = list(getattr(info, "rVariables", None) or [])
    available = z_variables + r_variables
    selected = list(variables) if variables else available
    unknown = sorted(set(selected) - set(available))
    if unknown:
        raise ValueError(f"unknown CDF variable(s): {', '.join(unknown)}")

    global_attributes = _json_value(cdf.globalattsget())
    output_variables: dict[str, Any] = {}
    for name in selected:
        if max_records is None:
            data = cdf.varget(name)
        else:
            data = cdf.varget(name, startrec=0, endrec=max_records - 1)
        converted = _json_value(data)
        shape = list(getattr(data, "shape", []))
        if not shape and isinstance(converted, list):
            shape = [len(converted)]
        attrs = _json_value(cdf.varattsget(name))
        inquiry = _object_fields(cdf.varinq(name))
        output_variables[name] = {
            "inquiry": inquiry,
            "attributes": attrs,
            "shape": shape,
            "values": converted,
            "truncated_to_max_records": max_records is not None,
        }

    return {
        "kind": "cdf_dataset_ingest",
        "scope": "ground_side_local_cdf_file",
        "dataset_id": dataset_id,
        "source_url": source_url,
        "source_host": parsed.netloc,
        "retrieved_at": retrieved_at,
        "license_note": license_note,
        "file_name": source.name,
        "format": "NASA Common Data Format (CDF)",
        "sha256": hashlib.sha256(raw).hexdigest(),
        "byte_count": len(raw),
        "cdf_info": _object_fields(info),
        "global_attributes": global_attributes,
        "available_z_variables": z_variables,
        "available_r_variables": r_variables,
        "selected_variables": selected,
        "max_records_per_variable": max_records,
        "variables": output_variables,
        "interpretation_note": (
            "Stored CDF values and metadata are preserved; no calibration, "
            "unit inference, fill-value replacement, or scientific validation is performed."
        ),
    }
