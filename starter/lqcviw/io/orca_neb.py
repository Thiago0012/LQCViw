"""Read the converged ORCA elastic-band summary and its explicitly named structures."""

import re

import numpy as np

from ..model.records import Calculation
from .xyz import ELEMENTS


def _geometry(lines):
    if set(next(lines).strip()) != {"-"}:
        raise ValueError("separador da geometria NEB ausente")
    elements, coords = [], []
    for line in lines:
        if not line.strip():
            break
        symbol, x, y, z = line.split()
        elements.append(ELEMENTS.index(symbol))
        coords.append([float(x), float(y), float(z)])
    if not coords:
        raise ValueError("geometria NEB vazia")
    return elements, coords


def read_orca_neb(path, *, cancel=None):
    """Use the energies ORCA printed. Interior points can lack a coordinate block."""
    labels = {
        "REACTANT (ANGSTROEM)": "reactant",
        "PRODUCT (ANGSTROEM)": "product",
        "SADDLE POINT (ANGSTROEM)": "climbing",
    }
    geometries, table = {}, []
    engines = counts = 0
    nimages = climbing = ts = None
    converged = terminated = in_summary = in_ts = False
    with path.open(encoding="utf8", errors="replace") as lines:
        for i, raw in enumerate(lines):
            if cancel and i % 512 == 0:
                cancel.check()
            line = raw.strip()
            if line == "* O   R   C   A *":
                engines += 1
            elif line.startswith("Number of images (incl. end points)"):
                counts += 1
                nimages = int(line.split()[-1])
            elif "THE NEB OPTIMIZATION HAS CONVERGED" in line:
                converged = True
            elif line == "PATH SUMMARY":
                if in_summary or table:
                    raise ValueError("há múltiplas bandas NEB no output")
                in_summary = True
            elif line == "PATH SUMMARY FOR NEB-TS":
                in_ts = True
            elif in_summary and line.split() == [
                "Image",
                "Dist.(Ang.)",
                "E(Eh)",
                "dE(kcal/mol)",
                "max(|Fp|)",
                "RMS(Fp)",
            ]:
                for row in lines:
                    if not row.strip():
                        break
                    fields = row.split()
                    if int(fields[0]) != len(table) or len(fields) < 6:
                        raise ValueError("sequência de imagens ORCA NEB inválida")
                    distance, energy, relative, _, _ = map(float, fields[1:6])
                    if not np.isfinite([distance, energy, relative]).all():
                        raise ValueError("valor não finito no perfil NEB")
                    table.append(
                        {
                            "image": len(table),
                            "distance_angstrom": distance,
                            "energy_Eh": energy,
                            "relative_kcal_mol": relative,
                            "frame": None,
                        }
                    )
                in_summary = False
            elif line in labels:
                name = labels[line]
                if name in geometries:
                    raise ValueError("mais de uma geometria NEB para a mesma identificação")
                geometries[name] = _geometry(lines)
            elif re.fullmatch(r"Climbing image\s+\.{2,}\s+\d+", line):
                climbing = int(line.split()[-1])
            elif in_ts and line.startswith("TS ") and line.endswith("<= TS"):
                fields = line.split()
                ts = float(fields[1]), float(fields[2])
                if not np.isfinite(ts).all():
                    raise ValueError("energia do TS refinado inválida")
            elif "****ORCA TERMINATED NORMALLY****" in line:
                terminated = True
    if engines != 1 or counts != 1 or not converged or not nimages or nimages < 3 or len(table) != nimages:
        raise ValueError("output ORCA sem uma única banda NEB convergida e completa")
    if not {"reactant", "product"} <= geometries.keys():
        raise ValueError("extremidades explícitas da banda NEB indisponíveis")
    mapping = [(0, "reactant"), (nimages - 1, "product")]
    if "climbing" in geometries:
        if climbing is None or not 0 < climbing < nimages - 1:
            raise ValueError("imagem de escalada sem índice válido")
        mapping.append((climbing, "climbing"))
    atomic_numbers, _ = geometries["reactant"]
    positions, steps = [], []
    for image, name in sorted(mapping):
        numbers, coords = geometries[name]
        if numbers != atomic_numbers:
            raise ValueError("a ordem ou composição difere entre estruturas da banda")
        frame = len(positions)
        positions.append(coords)
        table[image]["frame"] = frame
        steps.append(
            {
                "frame": frame,
                "criteria": {},
                "energy_Eh": table[image]["energy_Eh"],
                "energy_origin": "ORCA: PATH SUMMARY E(Eh)",
                "neb_image": image,
            }
        )
    values = [row["relative_kcal_mol"] for row in table]
    props = {
        "neb_barrier": {
            "value": max(values) - values[0],
            "unit": "kcal/mol",
            "origin": "LQCViw: máximo discreto do perfil ORCA PATH SUMMARY",
        },
        "neb_reverse_barrier": {
            "value": max(values) - values[-1],
            "unit": "kcal/mol",
            "origin": "LQCViw: máximo discreto menos a imagem final",
        },
    }
    if ts:
        props["neb_ts_relative"] = {
            "value": ts[1],
            "unit": "kcal/mol",
            "origin": "ORCA: PATH SUMMARY FOR NEB-TS, linha TS",
        }
        props["neb_ts_energy"] = {
            "value": ts[0],
            "unit": "Eh",
            "origin": "ORCA: PATH SUMMARY FOR NEB-TS, linha TS",
        }
    return Calculation(
        str(path),
        "ORCA NEB",
        atomic_numbers,
        positions,
        props,
        "normal termination" if terminated else "término não confirmado",
        {
            "parser": "LQCViw: ORCA PATH SUMMARY",
            "package": "ORCA",
            "orca_neb_profile": table,
            "geometry_steps": steps,
        },
    )
