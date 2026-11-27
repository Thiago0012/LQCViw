"""Cumulative Cartesian path length for an ordered sequence of equal-composition frames."""

import numpy as np


def cartesian_path(coords):
    coordinates = np.asarray(coords, dtype=float)
    if coordinates.ndim != 3 or coordinates.shape[-1] != 3 or not len(coordinates):
        raise ValueError("trajetória inválida")
    return np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(coordinates, axis=0), axis=(1, 2)))]


def reaction_profile(calc):
    """Expose path points independently of whether their geometries were saved."""
    from ..io.orca_irc import _XYZ_COMMENT

    meta, props = calc.metadata, calc.properties
    if "joined_irc_profile" in meta:
        return meta["joined_irc_profile"]
    if "orca_irc_profile" in meta:
        return meta["orca_irc_profile"]
    if "orca_neb_profile" in meta:
        points = [dict(row, step=row["image"]) for row in meta["orca_neb_profile"]]
        return _profile("NEB ORCA", "ORCA: PATH SUMMARY", points)
    if "nebenergies" in props or "scanenergies" in props:
        neb = "nebenergies" in props
        record = props["nebenergies" if neb else "scanenergies"]
        matches = range(len(record["value"])) if neb else meta.get("scan_frames")
        from cclib.parser.utils import convertor

        points = [
            {
                "step": i + 1,
                "frame": matches[i] if matches is not None else None,
                "energy_Eh": float(convertor(e, "eV", "hartree")) if e is not None else None,
            }
            for i, e in enumerate(record["value"])
        ]
        return _profile("NEB ASE" if neb else "SCAN", record["origin"], points)
    if "gaussian_irc" in meta:
        info = meta["gaussian_irc"]
        raw = [r for r in meta.get("geometry_steps", ()) if "irc" in r]
        ts = next((r for r in raw if r["irc"]["point"] == 0), None)
        backwards = sorted(
            (r for r in raw if r["irc"]["point"] > 0 and r["irc"]["direction"] in {"reverse", "backward"}),
            key=lambda r: r["irc"]["point"],
            reverse=True,
        )
        forwards = sorted(
            (r for r in raw if r["irc"]["point"] > 0 and r["irc"]["direction"] == "forward"),
            key=lambda r: r["irc"]["point"],
        )
        # A single document may contain verified directions from the same initial geometry.
        ordered = backwards + ([ts] if ts is not None else []) + forwards
        points = [
            {
                "step": i + 1,
                "frame": r["frame"],
                "energy_Eh": r.get("irc_energy_Eh"),
                "role": "TS" if r["irc"]["point"] == 0 else "",
                "direction": r["irc"]["direction"],
                "native_point": r["irc"]["point"],
                "origin": r.get("irc_energy_origin"),
            }
            for i, r in enumerate(ordered)
        ]
        result = _profile("IRC Gaussian", "Gaussian: registro de pontos aceitos", points)
        result["ts"] = len(backwards) if ts is not None else None
        result["notes"] = [
            f"{info['termination']} · {info['accepted']} pontos aceitos · "
            f"{info['scf_evaluations']} avaliações SCF"
        ]
        if info.get("reason"):
            result["notes"].append(info["reason"])
        return result
    n = len(calc.coords_angstrom)
    if not 1 < n <= 50000:
        raise ValueError("Trajetória indisponível ou acima de 50.000 quadros para este painel.")
    comments = [_XYZ_COMMENT.fullmatch(c) for c in calc.frame_comments]
    confirmed = len(comments) == n and all(comments) and len({m[1] for m in comments}) == 1
    points = [{"step": i + 1, "frame": i, "energy_Eh": None} for i in range(n)]
    result = _profile(
        "Trajetória",
        "ORCA: energia nos comentários XYZ" if confirmed else "Coordenadas da trajetória",
        points,
    )
    if confirmed:
        for point, comment in zip(points, comments):
            value = float(comment[2].replace("D", "E").replace("d", "e"))
            point["reported_energy"] = value if np.isfinite(value) else None
        result["notes"].append("A energia nos comentários XYZ vem sem unidade declarada.")
    else:
        length = cartesian_path(calc.coords_angstrom)
        for point, value in zip(points, length):
            point["cartesian_path"] = float(value)
    return result


def _profile(kind, source, points):
    return {
        "kind": kind,
        "source": source,
        "points": points,
        "ts": None,
        "monitors": [],
        "convergence": {},
        "notes": [],
    }


def relative_path_energies(points, reference):
    from .thermo import KCAL_PER_EH

    origin = points[reference]
    # Prefer the explicitly printed relative energies, which can be printed with higher
    # effective precision than differences of the rounded absolute Hartree energies.
    if all(row.get("relative_kcal_mol") is not None for row in points):
        return [row["relative_kcal_mol"] - origin["relative_kcal_mol"] for row in points]
    value = origin["energy_Eh"]
    return [
        None if value is None or row["energy_Eh"] is None else (row["energy_Eh"] - value) * KCAL_PER_EH
        for row in points
    ]


def measure_path(calc, points, selected):
    from .geometry import angle, dihedral, distance

    registry = {2: ("Distância", "Å", distance), 3: ("Ângulo", "°", angle), 4: ("Diedro", "°", dihedral)}
    if len(selected) not in registry or len(set(selected)) != len(selected):
        raise ValueError("Selecione dois, três ou quatro átomos distintos na cena.")
    atoms = np.asarray(selected, dtype=int) - 1
    if not np.all((0 <= atoms) & (atoms < len(calc.atom_ids))):
        raise ValueError("Átomos fora da estrutura.")
    name, unit, measure = registry[len(selected)]
    values = []
    for point in points:
        frame = point["frame"]
        try:
            value = None if frame is None else float(measure(*calc.coords_angstrom[frame, atoms]))
        except ValueError:
            value = None
        values.append(value)
    return name + " " + "–".join(map(str, selected)), unit, values


def join_gaussian_irc(first, second):
    """Join opposite, complete Gaussian IRC branches with the same verified TS."""
    from ..model.records import Calculation

    def side(calc):
        status = calc.metadata.get("gaussian_irc", {})
        if calc.engine != "Gaussian" or status.get("termination") != "normal":
            raise ValueError("A união requer dois IRC Gaussian com término normal.")
        profile = reaction_profile(calc)
        ts = profile["ts"]
        points = profile["points"]
        if ts is None or len(points) < 2 or any(p["frame"] is None or p["energy_Eh"] is None for p in points):
            raise ValueError(
                "O TS e todos os pontos aceitos dos dois ramos devem ter energia e geometria verificadas."
            )
        direction = {p["direction"] for p in points if p.get("role") != "TS"}
        if len(direction) != 1:
            raise ValueError("Cada arquivo deve representar um único ramo.")
        branch = direction.pop()
        return calc, profile, "forward" if branch == "forward" else "backward"

    def signature(calc):
        m, p = calc.metadata, calc.properties
        methods = tuple(dict.fromkeys(m.get("methods", [])))
        if (
            m.get("gaussian_internal_steps")
            or not methods
            or not m.get("basis_set")
            or ("DFT" in methods and not m.get("functional"))
        ):
            raise ValueError("Nível de teoria ou etapa de cálculo insuficiente para verificar a união.")
        counts = [p.get(k, {}).get("value") for k in ("charge", "mult")]
        if any(v is None for v in counts):
            raise ValueError("Carga ou multiplicidade indisponível para verificar a união.")
        configuration = [
            m.get(k) for k in ("functional", "basis_set", "solvent_model", "solvent_params", "ecp")
        ]
        return methods, counts, configuration

    left, right = map(side, (first, second))
    if left[2] == right[2]:
        raise ValueError("Selecione um ramo Forward e um ramo Reverse.")
    if left[2] == "forward":
        left, right = right, left
    if not np.array_equal(left[0].atomic_numbers, right[0].atomic_numbers):
        raise ValueError("Elemento ou ordem atômica difere entre os dois ramos.")
    if signature(left[0]) != signature(right[0]):
        raise ValueError("Carga, multiplicidade ou protocolo eletrônico diverge entre os ramos.")
    tls, trs = [profile["points"][profile["ts"]] for _, profile, _ in (left, right)]
    if (
        not np.allclose(
            left[0].coords_angstrom[tls["frame"]], right[0].coords_angstrom[trs["frame"]], rtol=0, atol=1.1e-5
        )
        or abs(tls["energy_Eh"] - trs["energy_Eh"]) > 1e-6
    ):
        raise ValueError("Os ramos não compartilham o mesmo TS na orientação e na energia impressas.")
    steps, frames = [], []
    new_ts = left[1]["ts"]
    for calc, profile, branch in (left, right):
        for row in profile["points"]:
            if branch == "forward" and row.get("role") == "TS":
                continue
            native = row["frame"]
            steps.append(
                dict(row, step=len(steps) + 1, frame=len(frames), source=calc.source, native_frame=native + 1)
            )
            frames.append(calc.coords_angstrom[native])
    for idx in (0, len(steps) - 1):
        steps[idx]["role"] = "Extremidade"
    joined = _profile("IRC Gaussian · ramos unidos", "Gaussian: pontos verificados de dois arquivos", steps)
    joined["ts"] = new_ts
    joined["notes"] = ["Mesmo TS, energia, ordem atômica e metadados eletrônicos verificados."]
    return Calculation(
        left[0].source,
        "Gaussian IRC unido",
        left[0].atomic_numbers,
        frames,
        metadata={"package": "Gaussian", "derived_reaction": True, "joined_irc_profile": joined},
    )


def bond_crossings(distances, threshold):
    """Find transitions between adjacent verified frames for a stated geometric cutoff."""
    if not np.isfinite(threshold) or threshold <= 0:
        raise ValueError("Use um limiar de distância positivo em Å.")
    return [
        (i, "Aproximação abaixo do limiar" if right <= threshold else "Afastamento acima do limiar")
        for i, (left, right) in enumerate(zip(distances[:-1], distances[1:]), 1)
        if left is not None and right is not None and (left <= threshold) != (right <= threshold)
    ]
