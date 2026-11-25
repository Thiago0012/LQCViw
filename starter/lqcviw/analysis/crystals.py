"""Interplanar spacing for cell vectors supplied as rows in Å."""
import numpy as np


def plane_spacing(cell, indices):
    hkl = np.asarray(indices)
    if hkl.shape != (3,) or not np.issubdtype(hkl.dtype, np.integer) or not hkl.any():
        raise ValueError("índices de Miller inválidos")
    reciprocal_normal = np.linalg.solve(np.asarray(cell, dtype=float), hkl)
    return float(1 / np.linalg.norm(reciprocal_normal))
