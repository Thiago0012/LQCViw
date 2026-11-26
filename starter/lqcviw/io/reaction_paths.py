"""Associate energies and convergence tests with the coordinate block that produced them."""

import re

import numpy as np

from .xyz import ELEMENTS

_NUMBER = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[EDed][+-]?\d+)?"
_ENERGY = re.compile(r"(?:SCF Done:.*?=\s*|FINAL SINGLE POINT ENERGY\s+)(" + _NUMBER + ")")
_CRITERION = re.compile(
    r"\s*(Maximum Force|RMS\s+Force|Maximum Displacement|RMS\s+Displacement|"
    r"RMS gradient|MAX gradient|RMS step|MAX step|Energy change)\s+("
    + _NUMBER
    + r")\s+("
    + _NUMBER
    + r")\s+(YES|NO)\s*$",
    re.I,
)
_DIRECTION = re.compile(r"(?:following direction\s*=\s*|in\s+)(FORWARD|BACKWARD|REVERSE)\b", re.I)
_CORRECTED = re.compile(r"Corrected End Point Energy\s*=\s*(" + _NUMBER + r")")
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
    header = (
        "CARTESIAN COORDINATES (ANGSTROEM)"
        if orca
        else ("Standard orientation:" if standard else "Input orientation:")
    )
    records, current, direction = [], None, None
    accepted = {}
    pending_irc = coords = corrected = None
    with path.open(encoding="utf8", errors="replace") as lines:
        try:
            for i, line in enumerate(lines):
                if cancel and i % 1024 == 0:
                    cancel.check()
                if line.strip() == header:
                    pending_irc = coords = corrected = None
                    frame = len(records)
                    if frame >= len(data.atomcoords):
                        # Gaussian sometimes prints the converged orientation again without a new step.
                        current = None
                        continue
                    if not coordinates_match(lines, data.atomnos, data.atomcoords[frame], orca=orca):
                        return [], data.atomcoords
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
                    current["energy_origin"] = (
                        "ORCA:FINAL SINGLE POINT ENERGY" if orca else "Gaussian:SCF Done"
                    )
                match = _CRITERION.fullmatch(line)
                if match:
                    name = " ".join(match[1].split())
                    current["criteria"][name] = [
                        number(match[2]),
                        number(match[3]),
                        match[4].upper() == "YES",
                    ]
                if not orca:
                    match = _CORRECTED.search(line)
                    if match:
                        corrected = number(match[1])
                    match = _POINT.search(line)
                    if match and direction:
                        point, branch = map(int, match.groups())
                        pending_irc = point, branch, direction
                        coords = None
                        if point == 0:
                            accepted.setdefault(pending_irc, (current, None, None, None))
                    if pending_irc and line.strip() == "Cartesian Coordinates (Ang):":
                        coords = accepted_coordinates(lines, data.atomnos)
                    if (
                        pending_irc
                        and coords is not None
                        and "NET REACTION COORDINATE UP TO THIS POINT" in line
                    ):
                        coordinate = number(line.rsplit("=", 1)[1])
                        if np.isfinite(coordinate):
                            accepted[pending_irc] = (
                                current,
                                coords,
                                corrected,
                                coordinate,
                            )
                        pending_irc = coords = corrected = None
        except (IndexError, ValueError, StopIteration):
            return [], data.atomcoords
    if len(records) != len(data.atomcoords):
        return [], data.atomcoords
    extra = []
    for (point, branch, direction), (current, coords, corrected, coordinate) in sorted(accepted.items()):
        matching = coords is None or np.allclose(
            coords, data.atomcoords[current["frame"]], rtol=0, atol=1.1e-5
        )
        if matching and "irc" not in current:
            record = current
        elif coords is not None:
            record = {"frame": len(records), "criteria": {}}
            records.append(record)
            extra.append(coords)
        else:
            continue
        record["irc"] = {"point": point, "path": branch, "direction": direction}
        if coordinate is not None:
            record["irc"]["coordinate_printed"] = coordinate
        if matching and current.get("energy_Eh") is not None:
            record["irc_energy_Eh"] = current["energy_Eh"]
            record["irc_energy_origin"] = current["energy_origin"]
        elif corrected is not None and np.isfinite(corrected):
            record["irc_energy_Eh"] = corrected
            record["irc_energy_origin"] = "Gaussian: Corrected End Point Energy"
    frames = np.concatenate((data.atomcoords, extra)) if extra else data.atomcoords
    return records, frames


def accepted_coordinates(lines, numbers):
    for _ in range(4):
        next(lines)
    coords = []
    for index, element in enumerate(numbers, 1):
        row = next(lines).split()
        if len(row) != 5 or int(row[0]) != index or int(row[1]) != element:
            raise ValueError("a estrutura IRC não corresponde à ordem atômica")
        coords.append(list(map(number, row[2:])))
    if not np.isfinite(coords).all():
        raise ValueError("coordenadas IRC inválidas")
    return coords


def scan_frames(data):
    from cclib.parser.data import ccData

    if not all(hasattr(data, key) for key in ("scanenergies", "scancoords", "optstatus")):
        return []
    indexes = np.flatnonzero(np.asarray(data.optstatus) & ccData.OPT_DONE)
    if (
        len(indexes) != len(data.scanenergies)
        or len(data.scancoords) != len(indexes)
        or len(data.optstatus) != len(data.atomcoords)
    ):
        return []
    if not np.allclose(data.atomcoords[indexes], data.scancoords, rtol=0, atol=1e-6):
        return []
    return indexes.tolist()


def read_neb_band(path, nimages, *, cancel=None, progress=None):
    """Read the last complete ASE band, using only energies stored with each image."""
    from ase.io.trajectory import Trajectory
    from ..model.records import Calculation

    if type(nimages) is not int or nimages < 3:
        raise ValueError("informe pelo menos três imagens, incluindo as duas extremidades")
    positions, energies = [], []
    with Trajectory(str(path), "r") as traj:
        if len(traj) < nimages or len(traj) % nimages:
            raise ValueError("trajetória incompleta para a contagem de imagens informada")
        start = len(traj) - nimages
        first = traj[start]
        for i in range(nimages):
            if cancel:
                cancel.check()
            atoms = traj[start + i]
            if (
                not np.array_equal(first.numbers, atoms.numbers)
                or not np.array_equal(first.pbc, atoms.pbc)
                or not np.allclose(first.cell, atoms.cell, rtol=0, atol=1e-7)
            ):
                raise ValueError("ordem, composição ou célula incompatível na banda")
            energy = atoms.calc.results.get("energy") if atoms.calc else None
            if energy is None or not np.isfinite(energy):
                raise ValueError(f"imagem {i + 1} sem energia armazenada em eV")
            positions.append(atoms.positions.copy())
            energies.append(float(energy))
            if progress:
                progress((i + 1) / nimages)
    meta = {
        "neb_images": nimages,
        "band_number": start // nimages + 1,
        "parser": "ase.io.trajectory",
    }
    if any(first.pbc):
        meta.update(pbc=first.pbc.tolist(), cell_angstrom=first.cell.tolist())
    props = {
        "nebenergies": {
            "value": energies,
            "unit": "eV",
            "origin": "ASE .traj: energia armazenada por imagem",
        },
        "neb_barrier": {
            "value": max(energies) - energies[0],
            "unit": "eV",
            "origin": "LQCViw: máximo discreto menos a imagem inicial",
        },
        "neb_reverse_barrier": {
            "value": max(energies) - energies[-1],
            "unit": "eV",
            "origin": "LQCViw: máximo discreto menos a imagem final",
        },
    }
    return Calculation(str(path), "ASE .traj", first.numbers, positions, props, metadata=meta)


def gaussian_vibration_frame(path, data, standard, cancel=None):
    """Verify the orientation and printed frequency list of a single harmonic block."""
    header = "Standard orientation:" if standard else "Input orientation:"
    printed, geometry, block_geometry, blocks = [], None, None, 0
    with path.open(encoding="utf8", errors="replace") as lines:
        try:
            for i, line in enumerate(lines):
                if cancel and i % 1024 == 0:
                    cancel.check()
                if "Proceeding to internal job step" in line:
                    geometry = None
                if line.strip() == header:
                    for _ in range(4):
                        next(lines)
                    positions = []
                    for z in data.atomnos:
                        row = next(lines).split()
                        if int(row[1]) != z:
                            return None
                        positions.append(list(map(number, row[-3:])))
                    geometry = np.asarray(positions)
                if "Harmonic frequencies (cm**-1)" in line:
                    blocks += 1
                    block_geometry = geometry
                if blocks and line.lstrip().startswith("Frequencies -- "):
                    printed.extend(map(number, line.split("--", 1)[1].split()))
        except (ValueError, StopIteration, IndexError):
            return None
    if (
        blocks != 1
        or block_geometry is None
        or len(printed) != len(data.vibfreqs)
        or not np.allclose(data.vibfreqs, printed, rtol=0, atol=0.0006)
    ):
        return None
    for frame in range(len(data.atomcoords) - 1, -1, -1):
        if np.allclose(data.atomcoords[frame], block_geometry, rtol=0, atol=1.1e-5):
            return frame
    return None
