"""Evaluate an explicitly selected molecular orbital from stored Molden coefficients."""

from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryFile

import numpy as np

from ..io.wavefunction import MEP_HEADER, SPIN_DENSITY_HEADER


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


def molden_density(source, destination, points=96, *, spin_density=False):
    """Evaluate the density from the stored occupations of all spin channels."""
    from pyscf.tools import cubegen

    _validate_grid(points)
    molecule, matrix, electrons, trace = _molden_density_matrix(source, spin_density=spin_density)
    cubegen.density(molecule, str(destination), matrix, nx=points, ny=points, nz=points, margin=6.0)
    if spin_density:
        _annotate_cube(destination, SPIN_DENSITY_HEADER)
    return electrons, trace


def _validate_grid(points):
    if not 8 <= points <= 160:
        raise ValueError("use 8 a 160 pontos por eixo")


def _molden_density_matrix(source, *, spin_density=False):
    from pyscf.tools import molden

    molecule, _, coefficients, occupations, _, _ = molden.load(str(source), verbose=0)
    blocks = (
        zip(coefficients, occupations) if isinstance(coefficients, tuple) else [(coefficients, occupations)]
    )
    if spin_density and not isinstance(coefficients, tuple):
        raise ValueError("a densidade de spin exige canais α e β explícitos no Molden")
    matrix = np.zeros((molecule.nao, molecule.nao))
    overlap = molecule.intor_symmetric("int1e_ovlp")
    electrons = 0.0
    for channel, (vectors, occupancies) in enumerate(blocks):
        occupancies = np.asarray(occupancies)
        if not np.isfinite(occupancies).all() or np.any(occupancies < 0) or np.any(occupancies > 2):
            raise ValueError("ocupações Molden inválidas")
        if isinstance(coefficients, tuple) and np.any(occupancies > 1):
            raise ValueError("ocupação maior que um em orbital de spin")
        dm = (vectors * occupancies) @ vectors.T
        count = float(occupancies.sum())
        tr = float(np.einsum("ij,ji->", dm, overlap))
        if not np.isfinite(tr) or abs(tr - count) > 0.005:
            raise ValueError("traço eletrônico incompatível com o canal de spin")
        sign = -1 if spin_density and channel == 1 else 1
        matrix += sign * dm
        electrons += sign * count
    trace = float(np.einsum("ij,ji->", matrix, overlap))
    if not np.isfinite(trace) or (not spin_density and electrons <= 0) or abs(trace - electrons) > 0.005:
        raise ValueError("traço da densidade incompatível com as ocupações Molden")
    return molecule, matrix, electrons, trace


def _annotate_cube(destination, comment):
    target = Path(destination)
    with target.open("rb") as original, TemporaryFile(dir=target.parent) as scratch:
        original.readline()
        scratch.write((comment + "\n").encode("ascii"))
        copyfileobj(original, scratch)
        scratch.seek(0)
        with target.open("wb") as out:
            copyfileobj(scratch, out)


def molden_mep(source, destination, charge, *, points=64):
    """Evaluate nuclear minus electronic electrostatic potential in Eh/e."""
    from pyscf.tools import cubegen

    _validate_grid(points)
    molecule, matrix, electrons, _ = _molden_density_matrix(source)
    nuclear_charge = molecule.atom_charges().sum()
    if molecule.has_ecp() or molecule.pseudo or abs(nuclear_charge - electrons - charge) > 1e-3:
        raise ValueError("para o potencial, a carga informada deve corresponder a uma base de todos os elétrons")
    if np.any(molecule.atom_charges() <= 0):
        raise ValueError("potencial com centros fantasma ainda indisponível")
    grid = cubegen.Cube(molecule, points, points, points, resolution=None, margin=6.0)
    fractional = np.linalg.solve(grid.box.T, (molecule.atom_coords() - grid.boxorig).T).T
    indexes = np.rint(fractional * (points - 1)) / (points - 1)
    if np.any(np.linalg.norm((fractional - indexes) @ grid.box, axis=1) < 1e-9):
        raise ValueError("um nó da grade coincide com um núcleo; escolha outro número de pontos")
    values = cubegen.mep(molecule, str(destination), matrix, nx=points, ny=points, nz=points,
                         resolution=None, margin=6.0)
    if not np.isfinite(values).all():
        raise ValueError("valores não finitos no potencial eletrostático")
    _annotate_cube(destination, MEP_HEADER)


def integrate_density(grid, *, signed=False):
    """Trapezoidal integral over the sampled finite box, axes converted to bohr."""
    from ..io.wavefunction import BOHR_ANGSTROM

    if min(grid.values.shape) < 2 or (not signed and grid.values.min() < -1e-10):
        raise ValueError("a integração requer densidade total não negativa e ao menos dois pontos por eixo")
    values = grid.values
    for _ in range(3):
        values = values[..., 1:-1].sum(axis=-1) + (values[..., 0] + values[..., -1]) / 2
    return float(values * abs(np.linalg.det(grid.axes_angstrom / BOHR_ANGSTROM)))
