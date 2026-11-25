"""Transfer cclib attributes with their native units and provenance."""
import math
from pathlib import Path

import numpy as np

from ..model.records import Calculation


UNITS = {
    "scfenergies": "eV", "mpenergies": "eV", "ccenergies": "eV", "moenergies": "eV", "freeenergy": "Eh", "enthalpy": "Eh",
    "entropy": "Eh/K", "temperature": "K", "pressure": "atm", "zpve": "Eh",
    "vibfreqs": "cm^-1", "vibirs": "km/mol", "vibramans": "Å^4/Da",
    "vibdisps": "Å", "vibsyms": "1", "etenergies": "cm^-1", "etoscs": "1",
    "scanenergies": "eV", "scanparm": None, "scannames": None,
    "charge": "e", "mult": "1", "atomcharges": "e",
    "homos": "1", "optdone": "1", "optstatus": "1",
    "geovalues": None, "geotargets": None, "scfvalues": None, "scftargets": None,
}


def _json_value(value):
    if isinstance(value, np.ndarray):
        return _json_value(value.tolist())
    if isinstance(value, np.generic):
        return _json_value(value.item())
    if isinstance(value, dict):
        return {str(key): _json_value(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_json_value(item) for item in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


class _ProgressStream:
    def __init__(self, source, size, cancel, progress):
        self.source = source
        self.name = source.name
        self.size = max(1, size)
        self.cancel = cancel
        self.progress = progress
        self.lines = 0
        self.last = 0.0
        self.gaussian_starts = 0
        self.internal_steps = set()

    def __getattr__(self, name):
        return getattr(self.source, name)

    def seek(self, *args):
        pos = self.source.seek(*args)
        if pos == 0:
            self.gaussian_starts = 0
            self.internal_steps.clear()
        return pos

    def __iter__(self):
        return self

    def __next__(self):
        if self.cancel:
            self.cancel.check()
        line = next(self.source)
        if "Entering Gaussian System, Link 0=" in line:
            self.gaussian_starts += 1
            if self.gaussian_starts > 1:
                raise ValueError("outputs Gaussian concatenados: abra cada execução separadamente")
        if "Link1:" in line and "Proceeding to internal job step number" in line:
            self.internal_steps.add(line.split()[-1].rstrip("."))
        self.lines += 1
        if self.progress and self.lines % 1024 == 0:
            fraction = min(0.99, self.source.buffer.tell() / self.size)
            if fraction > self.last:
                self.last = fraction
                self.progress(fraction)
        return line


def read_cclib(path, *, cancel=None, progress=None):
    import cclib
    from cclib.io import ccopen

    path = Path(path)
    if path.suffix.lower() in {".zip", ".gz", ".bz2", ".xz"}:
        raise ValueError("extraia o arquivo antes de importar")
    size = path.stat().st_size
    with path.open(encoding="utf-8", errors="replace") as source:
        stream = _ProgressStream(source, size, cancel, progress)
        parser = ccopen(stream)
        if parser is None:
            raise ValueError("formato de cálculo não reconhecido pelo cclib")
        data = parser.parse()
    if cancel:
        cancel.check()
    if not (hasattr(data, "atomnos") and hasattr(data, "atomcoords")):
        raise ValueError("o cálculo não contém uma geometria legível")
    properties = {
        name: {"value": _json_value(getattr(data, name)), "unit": unit, "origin": f"cclib:{name}"}
        for name, unit in UNITS.items() if hasattr(data, name)
    }
    metadata = _json_value(getattr(data, "metadata", {}))
    metadata.update(parser=type(parser).__name__, cclib_version=cclib.__version__)
    if stream.internal_steps:
        metadata["gaussian_internal_steps"] = sorted(stream.internal_steps)
        metadata["property_scope"] = "cclib consolidou etapas internas; associação individual requer conferência do output"
    status = "normal termination" if metadata.get("success") is True else "unknown or incomplete"
    return Calculation(
        str(path), metadata.get("package", type(parser).__name__),
        data.atomnos, data.atomcoords, properties, status, metadata,
    )
