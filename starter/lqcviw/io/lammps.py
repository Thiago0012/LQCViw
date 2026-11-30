"""LAMMPS self-describing custom text dumps with persistent particle identities."""
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryFile

import numpy as np
from ase.io.lammpsrun import construct_cell

from ..model.records import Calculation
from .xyz import DISK_BACKED_BYTES, _SYMBOLS


def box(header, lines):
    flags = header.split()[3:]
    bounds = flags[-3:]
    if len(bounds) != 3 or any(len(v) != 2 or set(v) - set("pfsm") or ("p" in v and v != "pp") for v in bounds):
        raise ValueError("Contornos LAMMPS inválidos.")
    rows = np.asarray([[float(x) for x in line.split()] for line in lines])
    axes = flags[:-3]
    if axes == ["abc", "origin"] and rows.shape == (3, 4):
        cell, origin = rows[:, :3], rows[:, 3]
    elif (not axes and rows.shape == (3, 2)) or (axes == ["xy", "xz", "yz"] and rows.shape == (3, 3)):
        cell, origin = construct_cell(rows[:, :2].ravel(), rows[:, 2] if axes else (0., 0., 0.))
    else:
        raise ValueError("Representação da caixa LAMMPS não reconhecida.")
    if not np.isfinite(rows).all() or np.linalg.det(cell) <= 1e-10:
        raise ValueError("Caixa LAMMPS degenerada ou inválida.")
    return cell, origin, [v == "pp" for v in bounds]


def read_lammps_dump(path, *, cancel=None, progress=None):
    path = Path(path)
    size = path.stat().st_size
    disk = size >= DISK_BACKED_BYTES
    frames, velocities, cells, origins, times, steps = [], [], [], [], [], []
    reference_ids = reference_z = boundaries = layout = units = None
    with ExitStack() as stack:
        source = stack.enter_context(path.open("rb"))
        coords_file = stack.enter_context(TemporaryFile()) if disk else None
        speed_file = stack.enter_context(TemporaryFile()) if disk else None

        def read():
            raw = source.readline()
            if not raw:
                raise ValueError("Quadro LAMMPS truncado.")
            return raw.decode("ascii").strip()

        for header in source:
            key = header.strip()
            if not key:
                continue
            if cancel:
                cancel.check()
            if key == b"ITEM: UNITS":
                value = read()
                if value not in ("real", "metal") or (units is not None and value != units):
                    raise ValueError("Use unidades LAMMPS real ou metal constantes.")
                units = value
                continue
            physical_time = None
            if key == b"ITEM: TIME":
                physical_time = float(read())
                key = read().encode("ascii")
            if key != b"ITEM: TIMESTEP" or units is None:
                raise ValueError("O dump deve declarar ITEM: UNITS. No LAMMPS, use dump_modify com units yes.")
            step = int(read())
            if read() != "ITEM: NUMBER OF ATOMS":
                raise ValueError("Número de átomos ausente no dump.")
            n = int(read())
            if not 1 <= n <= min(1_000_000, size // 4) or (reference_ids is not None and n != len(reference_ids)):
                raise ValueError("Contagem de átomos inválida ou variável.")
            header = read()
            if not header.startswith("ITEM: BOX BOUNDS "):
                raise ValueError("Limites de caixa LAMMPS ausentes.")
            cell, origin, pbc = box(header, [read() for _ in range(3)])
            header = read().split()
            if header[:2] != ["ITEM:", "ATOMS"]:
                raise ValueError("Cabeçalho de colunas atômicas ausente.")
            columns = header[2:]
            if len(set(columns)) != len(columns) or not {"id", "element"} <= set(columns):
                raise ValueError("O dump custom deve conter id e element. Um tipo numérico não identifica a espécie.")
            coord = next((keys for keys in (("xu","yu","zu"), ("xsu","ysu","zsu"), ("x","y","z"), ("xs","ys","zs"))
                          if all(k in columns for k in keys)), None)
            if coord is None:
                raise ValueError("Coordenadas LAMMPS ausentes.")
            def indices(keys):
                present = [columns.index(k) for k in keys if k in columns]
                if present and len(present) != len(keys):
                    raise ValueError("Tripla vetorial incompleta no dump LAMMPS.")
                return present
            pos_cols, vel_cols, image_cols = indices(coord), indices(("vx","vy","vz")), indices(("ix","iy","iz"))
            xyz_unwrapped = "u" in coord[0] or bool(image_cols)
            signature = (coord, bool(image_cols), bool(vel_cols), physical_time is not None)
            if layout is not None and (signature != layout or pbc != boundaries):
                raise ValueError("Convenções de coordenadas, contorno, tempo ou velocidade variam entre quadros.")
            layout, boundaries = signature, pbc
            id_col, sym_col = columns.index("id"), columns.index("element")
            ids, z = np.empty(n, dtype=np.int64), np.empty(n, dtype=np.int16)
            xyz = np.empty((n, 3))
            vel = np.empty_like(xyz) if vel_cols else None
            for i in range(n):
                if i % 2048 == 0 and cancel:
                    cancel.check()
                row = read().split()
                if len(row) != len(columns) or row[sym_col] not in _SYMBOLS:
                    raise ValueError("Linha atômica incompleta ou elemento desconhecido.")
                ids[i], z[i] = int(row[id_col]), _SYMBOLS[row[sym_col]]
                point = np.array([float(row[k]) for k in pos_cols])
                if "s" in coord[0]:
                    point = origin + point @ cell
                if image_cols and "u" not in coord[0]:
                    point += np.array([int(row[k]) for k in image_cols]) @ cell
                xyz[i] = point
                if vel is not None:
                    vel[i] = [float(row[k]) for k in vel_cols]
            order = np.argsort(ids)
            if reference_ids is None:
                reference_ids, reference_z = ids[order], z[order]
                if reference_ids[0] <= 0 or np.any(np.diff(reference_ids) == 0):
                    raise ValueError("IDs LAMMPS repetidos ou inválidos.")
            elif not np.array_equal(ids[order], reference_ids) or not np.array_equal(z[order], reference_z):
                raise ValueError("Identidade ou espécie atômica mudou entre quadros.")
            xyz = xyz[order]
            if not np.isfinite(xyz).all() or (vel is not None and not np.isfinite(vel).all()):
                raise ValueError("Coordenadas ou velocidades não finitas.")
            if disk:
                xyz.tofile(coords_file)
            else:
                frames.append(xyz)
            if vel is not None:
                vel = vel[order] * (1000. if units == "real" else 1.)
                if disk:
                    vel.tofile(speed_file)
                else:
                    velocities.append(vel)
            cells.append(cell.tolist())
            origins.append(origin.tolist())
            steps.append(step)
            if physical_time is not None:
                if not np.isfinite(physical_time):
                    raise ValueError("Tempo físico inválido.")
                times.append(physical_time / (1000. if units == "real" else 1.))
            if progress:
                progress(source.tell() / size)
        if not steps:
            raise ValueError("Dump LAMMPS sem quadros.")
        if disk:
            def mapped(stream):
                stream.flush()
                return np.memmap(stream, dtype=np.float64, mode="r", shape=(len(steps), len(reference_z), 3))
            frames = mapped(coords_file)
            velocities = mapped(speed_file) if layout[2] else None
        elif velocities:
            velocities = np.asarray(velocities)
        else:
            velocities = None
        meta = dict(parser="LAMMPS custom dump", package="LAMMPS", pbc=boundaries, cell_angstrom=cells[-1],
                    frame_cells_angstrom=cells, frame_origins_angstrom=origins, lammps_steps=steps,
                    lammps_atom_ids=reference_ids.tolist(), lammps_units=units, unwrapped=xyz_unwrapped)
        if times:
            meta["frame_times_ps"] = times
        return Calculation(str(path), "LAMMPS dump", reference_z, frames, metadata=meta,
                           velocities_angstrom_per_ps=velocities)
