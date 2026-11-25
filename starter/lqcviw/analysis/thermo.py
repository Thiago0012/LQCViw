"""Relative electronic energies in kcal/mol from a common Eh reference."""
import numpy as np

KCAL_PER_EH = 627.509474063


def relative_eh(values, reference=0):
    energies = np.asarray(values, dtype=float)
    return (energies - energies[reference]) * KCAL_PER_EH
