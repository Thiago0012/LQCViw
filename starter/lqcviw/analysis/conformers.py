"""Boltzmann probabilities for comparable energies in kcal/mol."""
import numpy as np

R_KCAL = 0.00198720425864083


def boltzmann(energies_kcal, temperature, degeneracy=None):
    energies = np.asarray(energies_kcal, dtype=float)
    weights = np.ones_like(energies) if degeneracy is None else np.asarray(degeneracy, dtype=float)
    if (energies.ndim != 1 or not energies.size or not np.isfinite(energies).all()
            or not np.isfinite(temperature) or temperature <= 0 or weights.shape != energies.shape
            or not np.isfinite(weights).all() or np.any(weights <= 0)):
        raise ValueError("dados de Boltzmann inválidos")
    log_weights = np.log(weights) - (energies - energies.min()) / (R_KCAL * temperature)
    probabilities = np.exp(log_weights - log_weights.max())
    return probabilities / probabilities.sum()
