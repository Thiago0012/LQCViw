"""Interplanar spacing for cell vectors supplied as rows in Å."""
import numpy as np


def plane_spacing(cell, indices):
    hkl = np.asarray(indices)
    if hkl.shape != (3,) or not np.issubdtype(hkl.dtype, np.integer) or not hkl.any():
        raise ValueError("índices de Miller inválidos")
    reciprocal_normal = np.linalg.solve(np.asarray(cell, dtype=float), hkl)
    return float(1 / np.linalg.norm(reciprocal_normal))


def frame_cell(calculation, frame):
    cells = calculation.metadata.get("frame_cells_angstrom")
    value = cells[frame] if cells is not None else calculation.metadata.get("cell_angstrom")
    return np.asarray(value, dtype=float) if value is not None else None


def miller_section(cell, indices):
    """Ordered section of the unit cell by h*u+k*v+l*w=n in fractional coordinates."""
    from itertools import product

    spacing = plane_spacing(cell, indices)
    normal = np.linalg.solve(cell, indices)
    corners = np.array(list(product((0, 1), repeat=3)))
    levels = corners @ indices
    level = int(np.floor((levels.min() + levels.max()) / 2))
    points = []
    for i, start in enumerate(corners):
        for j, end in enumerate(corners[i + 1:], i + 1):
            if np.count_nonzero(start != end) != 1:
                continue
            a, b = levels[i] - level, levels[j] - level
            if a == 0:
                points.append(start)
            if b == 0:
                points.append(end)
            if a * b < 0:
                points.append(start + (end - start) * (a / (a - b)))
    xyz = np.unique(points, axis=0) @ cell
    offsets = xyz - xyz.mean(axis=0)
    axis = offsets[0] / np.linalg.norm(offsets[0])
    other = np.cross(normal * spacing, axis)
    order = np.argsort(np.arctan2(offsets @ other, offsets @ axis))
    return spacing, level, xyz[order]


def periodic_shell(calc, frame, center, cutoff=10.0, *, cancel=None):
    """Hoppe effective coordination for one site, including translated self-images."""
    from itertools import product
    from scipy.spatial import cKDTree

    if calc.metadata.get("pbc") != [True] * 3 or not np.isfinite(cutoff) or cutoff <= 0:
        raise ValueError("A vizinhança requer célula periódica 3D e corte positivo.")
    if not 0 <= center < len(calc.atom_ids):
        raise ValueError("Sítio periódico inválido.")
    cell = frame_cell(calc, frame)
    inv = np.linalg.inv(cell)
    xyz = calc.coords_angstrom[frame]
    frac = (xyz - xyz[center]) @ inv
    base = -np.rint(frac).astype(np.int64)
    reduced = (frac + base) @ cell
    extent = cutoff * np.linalg.norm(inv, axis=0) + 0.5
    if np.any(extent > 10000):
        raise ValueError("Célula muito estreita para o raio de busca.")
    bounds = np.floor(extent + 1e-10).astype(int)
    if int(np.prod(2 * bounds + 1)) > 100000:
        raise ValueError("Raio de busca excede o limite de imagens para este sítio.")
    tree = cKDTree(reduced)
    sites, shifts, distances = [], [], []
    for offset in product(*(range(-v, v + 1) for v in bounds)):
        if cancel:
            cancel.check()
        delta = np.asarray(offset) @ cell
        for j in tree.query_ball_point(-delta, cutoff):
            shift = base[j] + offset
            if j == center and not shift.any():
                continue
            d = float(np.linalg.norm(reduced[j] + delta))
            if d < 1e-7:
                raise ValueError("Há sítios periódicos coincidentes.")
            sites.append(j)
            shifts.append(shift)
            distances.append(d)
        if len(sites) > 100000:
            raise ValueError("Busca periódica excede 100.000 vizinhos. Reduza o raio.")
    if not sites:
        return {"center": center, "frame": frame, "cutoff": cutoff, "mean": None,
                "econ": 0.0, "neighbors": []}
    d = np.array(distances)
    average = d.min()
    for _ in range(256):
        weights = np.exp(1 - (d / average) ** 6)
        updated = np.average(d, weights=weights)
        if abs(updated - average) < 1e-5:
            break
        average = updated
    else:
        raise ValueError("O comprimento médio de Hoppe não convergiu.")
    weights = np.exp(1 - (d / updated) ** 6)
    order = np.argsort(d, kind="stable")
    return {"center": center, "frame": frame, "cutoff": cutoff, "mean": float(updated),
            "econ": float(weights.sum()), "neighbors": [
                (int(sites[i]), tuple(map(int, shifts[i])), float(d[i]), float(weights[i]))
                for i in order if weights[i] > 0.2]}
