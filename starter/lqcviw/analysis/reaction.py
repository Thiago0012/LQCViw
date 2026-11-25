"""Cumulative Cartesian path length for an ordered sequence of equal-composition frames."""
import numpy as np


def cartesian_path(coords):
    coordinates = np.asarray(coords, dtype=float)
    if coordinates.ndim != 3 or coordinates.shape[-1] != 3 or not len(coordinates):
        raise ValueError("trajetória inválida")
    return np.r_[0., np.cumsum(np.linalg.norm(np.diff(coordinates, axis=0), axis=(1, 2)))]
