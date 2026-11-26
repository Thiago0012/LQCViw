"""Read the final XYZ block and summary from an xTB text output."""
import re
from pathlib import Path

from ..model.records import Calculation
from .xyz import read_frame

XTB_VERSION = re.compile(rb"^\s*\*\s*xtb version\s+(\S+)", re.M | re.I)


def read_xtb(path, *, cancel=None, progress=None):
    path = Path(path)
    size = path.stat().st_size
    version = None
    frame = None
    normal = False
    properties = {}
    with path.open("rb") as source:
        for index, line in enumerate(source):
            if index % 256 == 0:
                if cancel:
                    cancel.check()
                if progress:
                    progress(min(0.99, source.tell() / size))
            match = XTB_VERSION.match(line)
            if match:
                version = match[1].decode("ascii")
            elif line.strip() == b"final structure:":
                header = source.readline()
                while header and not header.strip().strip(b"="):
                    header = source.readline()
                if not header.strip().isdigit():
                    raise ValueError("estrutura final xTB não está no formato XYZ")
                frame = read_frame(source, header, cancel=cancel)
            elif b"* finished run on" in line:
                normal = True
            match = re.match(rb"\s*\|\s*TOTAL ENERGY\s+([\d.Ee+-]+)\s+Eh\s*\|", line)
            if match:
                properties["totalenergy"] = {
                    "value": float(match[1]), "unit": "Eh", "origin": "xTB:TOTAL ENERGY"
                }
    if cancel:
        cancel.check()
    if frame is None:
        raise ValueError("saída xTB sem estrutura final XYZ")
    numbers, coords, comment = frame
    return Calculation(
        str(path), "xTB", numbers, [coords], properties,
        "normal termination" if normal else "unknown or incomplete",
        {"parser": "lqcviw.xtb", "package_version": version}, (comment,),
    )
