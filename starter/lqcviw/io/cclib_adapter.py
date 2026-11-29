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
        self.engine_starts = 0
        self.ecd_length_tables = 0
        self.nmr_summaries = 0
        self.standard_orientation = False
        self.irc = False
        self.mayer = False
        self.orca_neb = False
        self.orca_irc = False
        self.irc_points_printed = 0
        self.irc_error = None
        self.internal_steps = set()

    def __getattr__(self, name):
        return getattr(self.source, name)

    def seek(self, *args):
        pos = self.source.seek(*args)
        if pos == 0:
            self.engine_starts = 0
            self.ecd_length_tables = 0
            self.nmr_summaries = 0
            self.internal_steps.clear()
            self.irc_points_printed = 0
        return pos

    def __iter__(self):
        return self

    def __next__(self):
        if self.cancel:
            self.cancel.check()
        line = next(self.source)
        if line.split()[:5] == ["state", "XX", "YY", "ZZ", "R(length)"]:
            self.ecd_length_tables += 1
        if line.strip() == "CHEMICAL SHIELDING SUMMARY (ppm)":
            self.nmr_summaries += 1
        if "Mayer bond orders larger than" in line:
            self.mayer = True
        if line.strip() == "Standard orientation:":
            self.standard_orientation = True
        if line.lstrip().startswith("Number of images (incl. end points)"):
            self.orca_neb = True
        if line.strip() in {"Intrinsic Reaction Coordinate Calculation", "IRC PATH SUMMARY"}:
            self.orca_irc = True
        if "NET REACTION COORDINATE UP TO THIS POINT" in line:
            self.irc_points_printed += 1
        if "Maximum number of corrector steps" in line:
            self.irc_error = "O integrador excedeu o limite de passos do corretor."
        elif "Error termination via Lnk1e" in line and not self.irc_error:
            self.irc_error = "O Gaussian registrou término com erro."
        if "Rxn path following direction" in line or line.lstrip().startswith("IRC-IRC-IRC-"):
            self.irc = True
        if line.lstrip().startswith("Entering Gaussian System, Link 0=") or line.strip() == "* O   R   C   A *":
            self.engine_starts += 1
            if self.engine_starts > 1:
                raise ValueError("outputs concatenados: selecione uma execução independente por índice")
        if "Link1:" in line and "Proceeding to internal job step number" in line:
            self.internal_steps.add(line.split()[-1].rstrip("."))
        self.lines += 1
        if self.progress and self.lines % 1024 == 0:
            fraction = min(0.99, self.source.buffer.tell() / self.size)
            if fraction > self.last:
                self.last = fraction
                self.progress(fraction)
        return line


def read_cclib(path, *, cancel=None, progress=None, companion_directory=None):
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
        try:
            data = parser.parse()
        except (IndexError, ValueError, AssertionError):
            if type(parser).__name__ != "ORCA" or not stream.orca_neb:
                raise
        if type(parser).__name__ == "ORCA" and stream.orca_neb:
            from .orca_neb import read_orca_neb

            try:
                return read_orca_neb(path, cancel=cancel)
            except StopIteration as error:
                raise ValueError("Output ORCA NEB truncado.") from error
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
    engine = metadata.get("package", type(parser).__name__)
    if (engine == "Gaussian" and stream.ecd_length_tables == 1 and not stream.internal_steps
            and hasattr(data, "etrotats") and hasattr(data, "etenergies")
            and len(data.etrotats) == len(data.etenergies)):
        properties["etrotats"] = {"value": _json_value(data.etrotats),
                                   "unit": "10^-40 erg esu cm/G", "origin": "Gaussian R(length) · cclib:etrotats"}
    frames = data.atomcoords
    if engine in ("ORCA", "Gaussian") and not stream.internal_steps and (hasattr(data, "geovalues") or stream.irc):
        from .reaction_paths import read_steps, scan_frames
        steps, frames = read_steps(path, data, orca=engine == "ORCA", standard=stream.standard_orientation, cancel=cancel)
        if steps:
            metadata["geometry_steps"] = steps
        if engine == "Gaussian":
            mapping = scan_frames(data)
            if mapping:
                metadata["scan_frames"] = mapping
    if engine in ("Gaussian", "ORCA") and hasattr(data, "vibdisps") and hasattr(data, "vibfreqs"):
        from .vibration_reference import frame_for_modes

        verified, issue = frame_for_modes(
            path, data, orca=engine == "ORCA", standard=stream.standard_orientation, cancel=cancel
        )
        if issue:
            metadata["vibration_frame_issue"] = issue
        else:
            metadata["vibration_frame"] = verified
            metadata["vibration_frame_origin"] = f"{engine}: coordenadas, frequências e vetores impressos"
    if engine == "ORCA" and stream.orca_irc:
        from .orca_irc import read_orca_irc

        profile, frames = read_orca_irc(path, data.atomnos, frames, directory=companion_directory, cancel=cancel)
        metadata["orca_irc_profile"] = profile
    if engine == "ORCA" and stream.mayer and not stream.orca_irc:
        from .orca_bonds import read_mayer

        metadata["mayer_frames"] = read_mayer(path, data.atomnos, frames, cancel=cancel)
    if engine == "Gaussian" and stream.irc:
        accepted = sum(row.get("irc", {}).get("point", 0) > 0 for row in metadata.get("geometry_steps", ()))
        metadata["gaussian_irc"] = {
            "accepted": accepted, "printed_points": stream.irc_points_printed,
            "scf_evaluations": len(properties.get("scfenergies", {}).get("value", [])),
            "termination": "interrompido" if stream.irc_error else
                           "normal" if metadata.get("success") else "indeterminado",
            "reason": stream.irc_error,
        }
    if (engine == "ORCA" and stream.nmr_summaries == 1 and len(frames) == 1
            and metadata.get("success") and hasattr(data, "nmrtensors")):
        nuclei = {}
        for index, tensor in data.nmrtensors.items():
            total = np.asarray(tensor.get("total"), dtype=float)
            isotropic = tensor.get("isotropic")
            if (0 <= index < len(data.atomnos) and total.shape == (3, 3) and np.isfinite(total).all()
                    and isotropic is not None and np.isfinite(isotropic)):
                nuclei[str(index + 1)] = {"total": total.tolist(), "isotropic": float(isotropic)}
        if nuclei:
            properties["nmr_shielding"] = {"value": nuclei, "unit": "ppm", "frame": 0,
                                          "origin": "ORCA · cclib:nmrtensors · blindagem magnética"}
    status = "normal termination" if metadata.get("success") is True else "unknown or incomplete"
    calc = Calculation(
        str(path), metadata.get("package", type(parser).__name__),
        data.atomnos, frames, properties, status, metadata,
    )
    if type(parser).__name__ == "FChk":
        from .fchk_bonds import attach_fchk_connectivity

        return attach_fchk_connectivity(calc, path, cancel)
    return calc


def read_selected_job(path, number, *, cancel=None, progress=None):
    """Isolate one independently launched Gaussian/ORCA calculation by its startup banner."""
    from tempfile import TemporaryDirectory

    if number < 1:
        raise ValueError("o índice da execução começa em 1")
    path = Path(path)
    size = path.stat().st_size
    current = 0
    start = end = None
    offset = 0
    with path.open("rb") as source, TemporaryDirectory() as scratch:
        for index, line in enumerate(source):
            if index % 1024 == 0:
                if cancel:
                    cancel.check()
                if progress:
                    progress(0.25 * offset / max(size, 1))
            if line.lstrip().startswith(b"Entering Gaussian System, Link 0=") or line.strip() == b"* O   R   C   A *":
                current += 1
                if current == number:
                    start = offset
                elif current == number + 1:
                    end = offset
                    break
            offset += len(line)
        if start is None:
            raise ValueError(f"execução {number} sem cabeçalho independente Gaussian/ORCA")
        end = size if end is None else end
        source.seek(start)
        isolated = Path(scratch) / "calculation.log"
        with isolated.open("wb") as output:
            remaining = end - start
            while remaining:
                if cancel:
                    cancel.check()
                chunk = source.read(min(1024 * 1024, remaining))
                if not chunk:
                    raise ValueError("output mudou durante a leitura")
                output.write(chunk)
                remaining -= len(chunk)
        report = (lambda value: progress(0.25 + 0.75 * value)) if progress else None
        calc = read_cclib(isolated, cancel=cancel, progress=report, companion_directory=path.parent)
    calc.source = str(path)
    calc.metadata["source_job"] = number
    calc.metadata["source_byte_range"] = [start, end]
    return calc
