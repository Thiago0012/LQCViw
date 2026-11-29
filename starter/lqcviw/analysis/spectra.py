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


# Native cclib positions are wavenumbers, including excited-state transitions.
SPECTRUM_FIELDS = {
    "IR": ("vibfreqs", "vibirs", 15.0, "(km/mol)/(cm⁻¹)"),
    "Raman": ("vibfreqs", "vibramans", 15.0, "(Å⁴/Da)/(cm⁻¹)"),
    "ECD": ("etenergies", "etrotats", 1500.0, "(10⁻⁴⁰ erg esu cm/G)/(cm⁻¹)"),
    "UV-vis": ("etenergies", "etoscs", 1500.0, "1/(cm⁻¹)"),
}


def calculated_profile(calculation, kind, fwhm=None):
    centers, weights, width, unit = SPECTRUM_FIELDS[kind]
    if fwhm is not None:
        if not np.isfinite(fwhm) or fwhm <= 0:
            raise ValueError("A largura espectral deve ser positiva e finita.")
        width = fwhm
    positions = np.asarray(calculation.properties.get(centers, {}).get("value", []), dtype=float)
    strengths = np.asarray(calculation.properties.get(weights, {}).get("value", []), dtype=float)
    if positions.ndim != 1 or positions.shape != strengths.shape:
        raise ValueError(f"transições e intensidades {kind} incompatíveis")
    valid = np.isfinite(positions) & np.isfinite(strengths) & (positions > 0)
    if kind != "ECD":
        valid &= strengths >= 0
    if not valid.any():
        raise ValueError(f"sem transições {kind} com pesos disponíveis")
    x, weights = positions[valid], strengths[valid]
    # Resolve narrow vibrational lines even across large wavenumber ranges.
    count = max(1500, int(12 * (np.ptp(x) / width + 6)))
    if count > 100_000:
        raise ValueError("Aumente a largura FWHM para resolver a faixa do espectro.")
    grid = np.linspace(x.min() - 3 * width, x.max() + 3 * width, count)
    return grid, gaussian_spectrum(grid, x, weights, width), width, unit
