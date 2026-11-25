import hashlib
import json
from pathlib import Path


def test_source_lock_matches_local_licenses():
    vendor = Path(__file__).parents[2] / "vendor"
    lock = json.loads((vendor / "source-lock.json").read_text())
    assert set(lock) >= {"cclib", "PyQtGraph", "VTK", "AvogadroLibs", "PySCF", "cclib-data"}
    for name in ("cclib", "PyQtGraph"):
        for path, digest in lock[name]["license_sha256"].items():
            assert hashlib.sha256((vendor / name / path).read_bytes()).hexdigest() == digest
