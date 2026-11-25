"""Evaluate an explicitly selected molecular orbital from stored Molden coefficients."""
import numpy as np


def molden_orbital(source, destination, orbital, spin="alpha", points=64):
    """Write a scalar Gaussian CUBE. Orbital indices are one-based within each spin."""
    from pyscf.tools import cubegen, molden

    if not 8 <= points <= 160 or orbital < 1 or spin not in {"alpha", "beta"}:
        raise ValueError("use orbital ≥ 1, spin alpha/beta e 8 a 160 pontos por eixo")
    molecule, _, coefficients, _, _, labels = molden.load(str(source), verbose=0)
    if isinstance(coefficients, tuple):
        channel = 0 if spin == "alpha" else 1
        coefficients, labels = coefficients[channel], labels[channel]
    columns = [i for i, label in enumerate(labels) if label.lower() == spin]
    if orbital > len(columns):
        raise ValueError(f"orbital {orbital} indisponível no canal {spin}")
    vector = coefficients[:, columns[orbital - 1]]
    overlap = molecule.intor_symmetric("int1e_ovlp")
    norm = float(vector @ overlap @ vector)
    if not np.isfinite(norm) or abs(norm - 1.0) > 0.005:
        raise ValueError(f"normalização do orbital incompatível com a base (CᵀSC = {norm:g})")
    cubegen.orbital(molecule, str(destination), vector, nx=points, ny=points, nz=points)
    return norm
