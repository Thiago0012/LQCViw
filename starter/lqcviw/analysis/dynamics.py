"""Displacements for pre-unwrapped trajectories with stable atom ordering."""
import numpy as np


def mean_square_displacement(positions):
    positions = np.asarray(positions, dtype=float)
    if (positions.ndim != 3 or positions.shape[-1] != 3
            or not positions.shape[0] or not positions.shape[1] or not np.isfinite(positions).all()):
        raise ValueError("trajetória inválida")
    displacement = positions - positions[0]
    return np.mean(np.sum(displacement ** 2, axis=-1), axis=1)
