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
