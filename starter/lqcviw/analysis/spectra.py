"""Gaussian broadening with unit-area profiles and bounded working memory."""
import numpy as np


def gaussian_spectrum(grid, positions, intensities, fwhm):
    x, p, y = [np.asarray(values, dtype=float) for values in (grid, positions, intensities)]
    if (x.ndim != 1 or p.ndim != 1 or p.shape != y.shape
            or not all(np.isfinite(values).all() for values in (x, p, y))
            or not np.isfinite(fwhm) or fwhm <= 0):
        raise ValueError("dados espectrais inválidos")
    sigma = fwhm / (2 * np.sqrt(2 * np.log(2)))
    spectrum = np.zeros_like(x)
    block = max(1, 262144 // max(1, x.size))
    for start in range(0, p.size, block):
        centers = p[start:start + block, None]
        scaled = (x[None, :] - centers) / sigma
        spectrum += (y[start:start + block, None] * np.exp(-0.5 * scaled ** 2)).sum(axis=0)
    return spectrum / (sigma * np.sqrt(2 * np.pi))
