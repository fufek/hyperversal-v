"""Offline ground laboratory diagnostics."""
import json
import platform
import sys
from pathlib import Path

def report():
    root = Path(__file__).resolve().parents[2]
    return {
        "system": platform.system(),
        "python": platform.python_version(),
        "package_present": (root / "hv5" / "__init__.py").is_file(),
        "network_required": False,
        "flight_software": False,
    }

if __name__ == "__main__":
    result = report()
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["system"] == "Linux" and result["package_present"] else 1)
