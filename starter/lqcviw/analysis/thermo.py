"""Relative electronic energies in kcal/mol from a common Eh reference."""
import numpy as np

KCAL_PER_EH = 627.509474063


def relative_eh(values, reference=0):
    energies = np.asarray(values, dtype=float)
    return (energies - energies[reference]) * KCAL_PER_EH


def vibrational_thermo(frequencies, temperature):
    """Harmonic vibrational contribution per mole for strictly positive wavenumbers."""
    from scipy.constants import R, h, c, k

    wavenumbers = np.asarray(frequencies, dtype=float)
    if (wavenumbers.ndim != 1 or not wavenumbers.size or not np.isfinite(wavenumbers).all()
            or (wavenumbers <= 0).any() or not np.isfinite(temperature) or temperature <= 0):
        raise ValueError("a termoquímica vibracional requer modos positivos e temperatura em K > 0")
    theta = h * c * 100 / k * wavenumbers
    x = theta / temperature
    decay = np.exp(-x)
    denominator = -np.expm1(-x)
    mean_quanta = decay / denominator
    zpe = R * theta.sum() / 2
    internal = zpe + R * (theta * mean_quanta).sum()
    entropy = R * (x * mean_quanta - np.log(denominator)).sum()
    cv = R * np.sum((x / denominator)**2 * decay)
    return {"temperature_K": float(temperature), "modes": int(wavenumbers.size),
            "zpe_kJ_mol": float(zpe/1000), "U_vib_kJ_mol": float(internal/1000),
            "A_vib_kJ_mol": float((internal - temperature*entropy)/1000),
            "S_vib_J_mol_K": float(entropy), "Cv_vib_J_mol_K": float(cv)}
