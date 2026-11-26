"""Associate energies and convergence tests with the coordinate block that produced them."""
import re

import numpy as np

from .xyz import ELEMENTS

_NUMBER = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[EDed][+-]?\d+)?"
_ENERGY = re.compile(r"(?:SCF Done:.*?=\s*|FINAL SINGLE POINT ENERGY\s+)(" + _NUMBER + ")")
_CRITERION = re.compile(r"\s*(Maximum Force|RMS\s+Force|Maximum Displacement|RMS\s+Displacement|"
                        r"RMS gradient|MAX gradient|RMS step|MAX step|Energy change)\s+("
                        + _NUMBER + r")\s+(" + _NUMBER + r")\s+(YES|NO)\s*$", re.I)
_DIRECTION = re.compile(r"(?:following direction\s*=\s*|in\s+)(FORWARD|BACKWARD|REVERSE)\b", re.I)
_POINT = re.compile(r"Point Number:\s*(\d+)\s+Path Number:\s*(\d+)", re.I)


def number(text):
    return float(text.replace("D", "E").replace("d", "e"))


def coordinates_match(lines, numbers, expected, *, orca):
    # After the header ORCA prints one separator, Gaussian prints four table header lines.
    for _ in range(1 if orca else 4):
        next(lines)
    for element, point in zip(numbers, expected):
        fields = next(lines).split()
        if orca:
            if len(fields) != 4 or fields[0] != ELEMENTS[element]:
                return False
        elif len(fields) not in (5, 6) or int(fields[1]) != element:
            return False
        if max(abs(number(v) - p) for v, p in zip(fields[-3:], point)) > 1.1e-5:
            return False
    return True


def read_steps(path, data, *, orca, standard, cancel=None):
    header = "CARTESIAN COORDINATES (ANGSTROEM)" if orca else (
        "Standard orientation:" if standard else "Input orientation:")
    records, current, direction = [], None, None
    with path.open(encoding="utf8", errors="replace") as lines:
        try:
            for i, line in enumerate(lines):
                if cancel and i % 1024 == 0:
                    cancel.check()
                if line.strip() == header:
                    frame = len(records)
                    if frame >= len(data.atomcoords):
                        # Gaussian sometimes prints the converged orientation again without a new step.
                        current = None
                        continue
                    if not coordinates_match(lines, data.atomnos, data.atomcoords[frame], orca=orca):
                        return []
                    current = {"frame": frame, "criteria": {}}
                    records.append(current)
                    continue
                if "direction" in line.lower():
                    match = _DIRECTION.search(line)
                    if match:
                        direction = match[1].lower()
                if current is None:
                    continue
                match = _ENERGY.search(line)
                if match:
                    if "energy_Eh" in current:
                        # Multiple energy records after a single orientation have ambiguous scope.
                        current["energy_Eh"] = None
                    else:
                        current["energy_Eh"] = number(match[1])
                    current["energy_origin"] = "ORCA:FINAL SINGLE POINT ENERGY" if orca else "Gaussian:SCF Done"
                match = _CRITERION.fullmatch(line)
                if match:
                    name = " ".join(match[1].split())
                    current["criteria"][name] = [number(match[2]), number(match[3]), match[4].upper() == "YES"]
                if "Point Number:" in line:
                    match = _POINT.search(line)
                    if match and direction:
                        current["irc"] = {"point": int(match[1]), "path": int(match[2]), "direction": direction}
                if "NET REACTION COORDINATE UP TO THIS POINT" in line and "irc" in current:
                    current["irc"]["coordinate_printed"] = number(line.split("=")[-1].strip())
        except (IndexError, ValueError, StopIteration):
            return []
    return records if len(records) == len(data.atomcoords) else []


def scan_frames(data):
    from cclib.parser.data import ccData
    if not all(hasattr(data, key) for key in ("scanenergies", "scancoords", "optstatus")):
        return []
    indexes = np.flatnonzero(np.asarray(data.optstatus) & ccData.OPT_DONE)
    if (len(indexes) != len(data.scanenergies) or len(data.scancoords) != len(indexes)
            or len(data.optstatus) != len(data.atomcoords)):
        return []
    if not np.allclose(data.atomcoords[indexes], data.scancoords, rtol=0, atol=1e-6):
        return []
    return indexes.tolist()
