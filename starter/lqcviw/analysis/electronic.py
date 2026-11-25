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


def molden_density(source, destination, points=96):
    """Evaluate total electron density from the stored occupations of all spin channels."""
    from pyscf.tools import cubegen, molden

    if not 8 <= points <= 160:
        raise ValueError("use 8 a 160 pontos por eixo")
    molecule, _, coefficients, occupations, _, _ = molden.load(str(source), verbose=0)
    blocks = zip(coefficients, occupations) if isinstance(coefficients, tuple) else [(coefficients, occupations)]
    matrix = np.zeros((molecule.nao, molecule.nao))
    electrons = 0.0
    for vectors, occupancies in blocks:
        occupancies = np.asarray(occupancies)
        if not np.isfinite(occupancies).all() or np.any(occupancies < 0) or np.any(occupancies > 2):
            raise ValueError("ocupações Molden inválidas")
        matrix += (vectors * occupancies) @ vectors.T
        electrons += float(occupancies.sum())
    trace = float(np.einsum("ij,ji->", matrix, molecule.intor_symmetric("int1e_ovlp")))
    if not np.isfinite(trace) or electrons <= 0 or abs(trace - electrons) > 0.005:
        raise ValueError("traço da densidade incompatível com as ocupações Molden")
    cubegen.density(molecule, str(destination), matrix, nx=points, ny=points, nz=points, margin=6.0)
    return electrons, trace


def integrate_density(grid):
    """Trapezoidal integral over the sampled finite box, axes converted to bohr."""
    from ..io.wavefunction import BOHR_ANGSTROM

    if min(grid.values.shape) < 2 or grid.values.min() < -1e-10:
        raise ValueError("a integração requer densidade total não negativa e ao menos dois pontos por eixo")
    values = grid.values
    for _ in range(3):
        values = values[..., 1:-1].sum(axis=-1) + (values[..., 0] + values[..., -1]) / 2
    return float(values * abs(np.linalg.det(grid.axes_angstrom / BOHR_ANGSTROM)))
