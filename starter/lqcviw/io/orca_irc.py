"""Read ORCA IRC summaries and verify trajectories declared by that execution."""

import re
from pathlib import Path

import numpy as np

from ..analysis.thermo import KCAL_PER_EH
from .reaction_paths import _NUMBER, number
from .xyz import ELEMENTS, read_xyz


_START = "Intrinsic Reaction Coordinate Calculation"
_SUMMARY = "IRC PATH SUMMARY"
_HEADER = re.compile(r"^(?:Step|Iteration)\s+E\(Eh\)\s+dE\(kcal/mol\)\s+max\(\|G\|\)\s+RMS\(G\)(.*)$")
_MONITOR = re.compile(r"([BAD])\(([^()]+)\)")
_ROW = re.compile(r"^\d+\s+" + _NUMBER + r"\s")
_TRAJECTORY = re.compile(r"^Storing (full IRC|forward|backward) trajectory in\s+\.{2,}\s+(.+)$", re.I)
_XYZ_COMMENT = re.compile(r"^Coordinates from ORCA-job\s+(.+?)\s+E\s+(" + _NUMBER + r")\s*$", re.I)
_BRANCH = re.compile(r"^\*\s+(FORWARD|BACKWARD) IRC\s+\*$")
_TS_ENERGY = re.compile(r"^FINAL SINGLE POINT ENERGY\s+(" + _NUMBER + r")")
_BOND = re.compile(r"^B\(\s*([A-Z][a-z]?)\s*(\d+)\s*,\s*([A-Z][a-z]?)\s*(\d+)\s*\)$")
_UNIT = {"B": "Å", "A": "°", "D": "°"}


def _row(content, nmonitors, *, allow_ts):
    fields = content.split()
    is_ts = allow_ts and fields[-2:] == ["<=", "TS"]
    if is_ts:
        fields = fields[:-2]
    if len(fields) != 5 + nmonitors:
        return None
    try:
        values = [number(x) for x in fields[1:]]
    except ValueError:
        return None
    if not np.isfinite(values).all() or min(values[2:4]) < 0:
        return None
    return int(fields[0]), values, is_ts


def _scan(path, numbers, cancel):
    sections = {"forward": {}, "backward": {}}
    convergence = {}
    names = {}
    rows = []
    monitoring = []
    active = summary = header_seen = False
    branch = coords = energy = ts_coords = ts_energy = None
    nmonitors = 0
    with path.open(encoding="utf8", errors="replace") as lines:
        for i, raw in enumerate(lines):
            if cancel and i % 1024 == 0:
                cancel.check()
            line = raw.strip()
            if not active and line == "CARTESIAN COORDINATES (ANGSTROEM)":
                next(lines, "")
                atoms = [next(lines, "").split() for _ in numbers]
                if all(len(row) == 4 and row[0] == ELEMENTS[z] for row, z in zip(atoms, numbers)):
                    coords = np.array([[number(x) for x in row[1:]] for row in atoms])
                    energy = None
            elif not active and (match := _TS_ENERGY.match(line)):
                energy = number(match[1])
            elif line == _START:
                if active:
                    raise ValueError("mais de um IRC ORCA na mesma execução")
                active = True
                ts_coords, ts_energy = coords, energy
            elif active and (match := _TRAJECTORY.fullmatch(line)):
                kind = match[1].lower().split()[0]
                name = match[2]
                if Path(name).name == name and "\\" not in name and name.lower().endswith(".xyz"):
                    names[kind] = name
            elif active and (match := _BRANCH.fullmatch(line)):
                branch = match[1].lower()
                convergence[branch] = "indeterminado"
            elif active and branch and "THE IRC HAS CONVERGED" in line:
                convergence[branch] = "convergido"
            elif active and branch and re.search(r"IRC\s+(?:DID NOT CONVERGE|HAS NOT CONVERGED)", line):
                convergence[branch] = "não convergido"
            elif line == _SUMMARY:
                if summary:
                    raise ValueError("mais de um resumo IRC ORCA")
                active = summary = True
                branch = None
            elif active and (match := _HEADER.fullmatch(line)):
                nmonitors = len(_MONITOR.findall(match[1]))
                if summary:
                    if header_seen:
                        raise ValueError("cabeçalho IRC ORCA repetido")
                    header_seen = True
                    monitoring = [
                        {"label": m[0] + "(" + m[1] + ")", "unit": _UNIT[m[0]]}
                        for m in _MONITOR.findall(match[1])
                    ]
            elif active and _ROW.match(line):
                record = _row(line, nmonitors, allow_ts=summary)
                if summary and header_seen:
                    if record is None or record[0] != len(rows) + 1:
                        raise ValueError("linha ou numeração inválida no resumo IRC ORCA")
                    rows.append(record)
                elif branch and record and record[0] == len(sections[branch]):
                    sections[branch][record[0]] = record[1]
            elif rows and line:
                # End of the contiguous summary. Subsequent tables belong to other sections.
                break
    return rows, monitoring, sections, convergence, names, ts_coords, ts_energy


def read_orca_irc(path, numbers, frames, *, directory=None, cancel=None):
    rows, monitoring, sections, convergence, names, ts_coords, ts_energy = _scan(path, numbers, cancel)
    info = {
        "engine": "ORCA",
        "kind": "IRC",
        "source": "ORCA: IRC PATH SUMMARY",
        "monitors": monitoring,
        "convergence": convergence,
        "notes": [],
        "points": [],
    }
    if not rows:
        info["notes"].append("O output não contém uma tabela IRC PATH SUMMARY completa.")
        return info, frames
    ts_ids = [i for i, (_, _, ts) in enumerate(rows) if ts]
    if len(ts_ids) != 1:
        info["notes"].append("Posição do TS indisponível ou ambígua no resumo.")
    ts = ts_ids[0] if len(ts_ids) == 1 else None
    if ts is not None:
        target = rows[ts][1][0]
        error = max(abs((v[0] - target) * KCAL_PER_EH - v[1]) for _, v, _ in rows)
        if error > 0.001 or abs(rows[ts][1][1]) > 1e-6:
            raise ValueError("energias relativas do IRC ORCA incompatíveis com o TS impresso")
    points = [
        {
            "step": step,
            "energy_Eh": v[0],
            "relative_kcal_mol": v[1],
            "max_gradient": v[2],
            "rms_gradient": v[3],
            "monitored": v[4:],
            "frame": None,
            "role": "TS" if i == ts else "Extremidade" if i in (0, len(rows) - 1) else "",
        }
        for i, (step, v, _) in enumerate(rows)
    ]
    regions = {"full": points}
    if ts is not None:
        for direction, ordered in (("backward", points[:ts][::-1]), ("forward", points[ts + 1 :])):
            branch = list(sections[direction].values())
            if (
                ordered
                and len(branch) == len(ordered)
                and np.allclose([r["energy_Eh"] for r in ordered], [p[0] for p in branch], rtol=0, atol=1e-6)
            ):
                for point in ordered:
                    point["direction"] = direction
                regions[direction] = [points[ts], *ordered]
            elif ordered:
                info["notes"].append(f"Resumo sem sequência verificável para o ramo {direction}.")
        if (
            ts_coords is not None
            and ts_energy is not None
            and abs(ts_energy - points[ts]["energy_Eh"]) <= 5.1e-7
        ):
            for index, frame in enumerate(frames):
                if np.allclose(frame, ts_coords, rtol=0, atol=1.1e-5):
                    points[ts]["frame"] = index
                    break
    info["points"] = points
    info["ts"] = ts
    return info, _attach(info, names, regions, Path(directory or path.parent), numbers, frames, cancel)


def _attach(info, names, regions, directory, numbers, frames, cancel):
    points = info["points"]
    additional = {}
    bond_checks = []
    for i, item in enumerate(info["monitors"]):
        if match := _BOND.fullmatch(item["label"]):
            a, b = int(match[2]), int(match[4])
            if max(a, b) < len(numbers) and (ELEMENTS[numbers[a]], ELEMENTS[numbers[b]]) == (
                match[1],
                match[3],
            ):
                bond_checks.append((i, a, b))
    for kind in ("full", "forward", "backward"):
        if kind not in names or kind not in regions:
            continue
        filename = directory / names[kind]
        if not filename.is_file():
            continue
        # The declared basename supplies the job identifier used in ORCA XYZ comments.
        match = re.fullmatch(r"(.+)_IRC_(?:Full|F|B)_trj\.xyz", filename.name, re.I)
        region = regions[kind]
        try:
            if not match:
                raise ValueError("identificador ORCA ausente no nome declarado")
            xyz = read_xyz(filename, cancel=cancel)
            candidates = [_XYZ_COMMENT.fullmatch(comment) for comment in xyz.frame_comments]
            if not np.array_equal(xyz.atomic_numbers, numbers) or any(
                not c or c[1] != match[1] for c in candidates
            ):
                raise ValueError("elementos, ordem ou identificador da execução incompatível")
            energies = [number(c[2]) for c in candidates]
            orders = [region, region[::-1]]
            if kind != "full":
                orders += [region[1:], region[1:][::-1]]
            matches = [
                order
                for order in orders
                if len(order) == len(energies)
                and np.allclose([r["energy_Eh"] for r in order], energies, rtol=0, atol=5.1e-7)
            ]
            distinct = {tuple(p["step"] for p in order): order for order in matches}
            if len(distinct) != 1:
                raise ValueError("sequência de energias não confere com o resumo")
            order = next(iter(distinct.values()))
            for point, coords in zip(order, xyz.coords_angstrom):
                existing = (
                    frames[point["frame"]] if point["frame"] is not None else additional.get(point["step"])
                )
                if existing is not None and not np.allclose(existing, coords, rtol=0, atol=1.1e-5):
                    raise ValueError("geometria conflita com o output ou outra trajetória verificada")
                for i, a, b in bond_checks:
                    if abs(np.linalg.norm(coords[a] - coords[b]) - point["monitored"][i]) > 0.0051:
                        raise ValueError("distância monitorada não corresponde à tabela IRC")
            for point, coords in zip(order, xyz.coords_angstrom):
                if point["frame"] is None:
                    additional[point["step"]] = coords
        except (ValueError, OSError) as error:
            info["notes"].append(f"Trajetória {kind} sem vínculo: {error}.")
    extra = []
    for point in points:
        if point["step"] in additional:
            point["frame"] = len(frames) + len(extra)
            extra.append(additional[point["step"]])
    covered = sum(p["frame"] is not None for p in points)
    info["notes"].append(f"Geometria verificada em {covered} de {len(points)} pontos.")
    return np.concatenate((frames, extra)) if extra else frames
