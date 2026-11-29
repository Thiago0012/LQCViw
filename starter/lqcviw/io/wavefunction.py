"""Read a single scalar Gaussian CUBE field in its native grid convention."""
from dataclasses import dataclass
from pathlib import Path

import numpy as np

BOHR_ANGSTROM = 0.529177210903
DENSITY_HEADER = "Electron density in real space (e/Bohr^3)"
SPIN_DENSITY_HEADER = "Spin density alpha - beta (e/Bohr^3)"
MEP_HEADER = "Molecular electrostatic potential (Eh/e; all-electron)"
FIELD_QUANTITIES = {
    DENSITY_HEADER: ("Densidade eletrônica total", "e/bohr³"),
    SPIN_DENSITY_HEADER: ("Densidade de spin α−β", "e/bohr³"),
    MEP_HEADER: ("Potencial eletrostático molecular", "Eh/e"),
}


@dataclass(frozen=True)
class ScalarGrid:
    origin_angstrom: np.ndarray
    axes_angstrom: np.ndarray
    values: np.ndarray
    comments: tuple[str, str]
    atoms: tuple = ()


def read_cube(path, *, cancel=None, progress=None):
    with Path(path).open(encoding="ascii") as source:
        comments = (source.readline().rstrip(), source.readline().rstrip())
        header = source.readline().split()
        if len(header) not in (4, 5):
            raise ValueError("cabeçalho CUBE incompleto")
        atom_count = int(header[0])
        if atom_count < 0 or (len(header) == 5 and int(header[4]) != 1):
            raise ValueError("somente CUBE com um campo escalar é suportado")
        origin = np.array(header[1:4], dtype=float)
        axes, counts = [], []
        for _ in range(3):
            count, *axis = source.readline().split()
            if len(axis) != 3:
                raise ValueError("eixo CUBE inválido")
            counts.append(int(count))
            axes.append(axis)
        if not (all(n > 0 for n in counts) or all(n < 0 for n in counts)):
            raise ValueError("dimensões ou convenção de unidade CUBE inconsistentes")
        scale = BOHR_ANGSTROM if counts[0] > 0 else 1.0
        shape = tuple(abs(n) for n in counts)
        size = shape[0] * shape[1] * shape[2]
        axes = np.array(axes, dtype=float)
        if (not np.isfinite(origin).all() or not np.isfinite(axes).all()
                or np.linalg.matrix_rank(axes) != 3 or size > 16_000_000):
            raise ValueError("grade CUBE inválida ou acima do limite de 16 milhões de pontos")
        atoms = []
        for _ in range(atom_count):
            atom = source.readline().split()
            if len(atom) != 5:
                raise ValueError("lista de átomos CUBE incompleta")
            atoms.append((int(atom[0]), np.array(atom[2:], dtype=float) * scale))
        def scalar_values():
            for i, line in enumerate(source):
                if i % 128 == 0:
                    if cancel:
                        cancel.check()
                    if progress:
                        progress(min(0.99, source.buffer.tell() / file_size))
                for token in line.split():
                    yield float(token.replace("D", "E"))
        file_size = Path(path).stat().st_size
        values = scalar_values()
        output = np.fromiter(values, dtype=float, count=size)
        if next(values, None) is not None or not np.isfinite(output).all():
            raise ValueError("valores CUBE incompatíveis com a grade")
    return ScalarGrid(origin * scale, axes * scale, output.reshape(shape), comments, tuple(atoms))


def read_cube_calculation(path, *, cancel=None, progress=None):
    from ..model.records import Calculation

    grid = read_cube(path, cancel=cancel, progress=progress)
    if not grid.atoms:
        raise ValueError("CUBE sem átomos: use --cube-iso para exportar a superfície")
    numbers, points = zip(*grid.atoms)
    properties = {}
    quantity = FIELD_QUANTITIES.get(grid.comments[0])
    if quantity:
        properties["scalar_quantity"] = {
            "value": quantity[0],
            "unit": quantity[1],
            "origin": "identificação no cabeçalho CUBE",
        }
    return Calculation(
        str(path),
        "CUBE",
        numbers,
        [points],
        properties,
        metadata={"grid_shape": list(grid.values.shape), "comments": grid.comments},
        volume=grid,
    )


def read_molden_calculation(path, *, projected_atoms=None, cancel=None):
    """Read molecular levels and optionally resolve their symmetric-Löwdin AO weights."""
    from pyscf.tools import molden
    from scipy.constants import physical_constants
    from ..model.records import Calculation

    mol, energies, coeff, occupations, _, _ = molden.load(str(path), verbose=0)
    blocks = zip(energies, coeff, occupations) if isinstance(coeff, tuple) else [(energies, coeff, occupations)]
    levels, populations, frontiers, weights = [], [], [], []
    projected = projected_atoms is not None
    if projected:
        ids = np.asarray(projected_atoms)
        if (ids.ndim != 1 or not ids.size or not np.issubdtype(ids.dtype, np.integer)
                or ids.min() < 1 or ids.max() > mol.natm or len(set(ids)) != len(ids)):
            raise ValueError("Selecione átomos válidos para a projeção.")
        if mol.nao_nr() > 600 or mol.has_ecp() or np.any(mol.atom_charges() == 0):
            raise ValueError("PDOS molecular validada para até 600 AOs de todos os elétrons, sem centros fantasma.")
        overlap = mol.intor_symmetric("int1e_ovlp")
        eigenvalues, axes = np.linalg.eigh(overlap)
        if eigenvalues[0] <= len(axes) * np.finfo(float).eps * eigenvalues[-1]:
            raise ValueError("A base de projeção é linearmente dependente.")
        root = (axes * np.sqrt(eigenvalues)) @ axes.T
        slices = mol.aoslice_by_atom()[ids - 1, 2:]
        mask = np.zeros(mol.nao_nr(), dtype=bool)
        for start, stop in slices:
            mask[start:stop] = True
    for energy, vectors, occ in blocks:
        if cancel:
            cancel.check()
        if (energy.ndim != 1 or energy.shape != occ.shape or vectors.shape != (mol.nao_nr(), len(energy))
                or not np.isfinite(energy).all() or not np.isfinite(occ).all()):
            raise ValueError("Energias e ocupações Molden incompatíveis.")
        levels.append((energy * physical_constants["Hartree energy in eV"][0]).tolist())
        populations.append(occ.tolist())
        filled = np.flatnonzero(occ > 0)
        frontiers.append(int(filled[-1]) if np.array_equal(filled, np.arange(len(filled))) and len(filled)
                         and np.all(np.diff(energy) >= -1e-7) and np.array_equal(occ, np.round(occ)) else None)
        if projected:
            projected_coeff = root @ vectors
            gram = projected_coeff.T @ projected_coeff
            if not np.allclose(gram, np.eye(len(energy)), rtol=0, atol=2e-4):
                raise ValueError("Os coeficientes não satisfazem a ortonormalidade da base dentro de 0,0002.")
            weights.append(np.square(projected_coeff[mask]).sum(axis=0))
    props = {"moenergies": {"value": levels, "unit": "eV", "origin": "Molden [MO] · energia em Eh via PySCF"},
             "mo_occupations": {"value": populations, "unit": "e", "origin": "Molden [MO] · Occup"}}
    if all(value is not None for value in frontiers):
        props["homos"] = {"value": frontiers, "unit": "1", "origin": "Ocupações Molden · índice de base zero"}
    calc = Calculation(str(path), "Molden", mol.atom_charges(), [mol.atom_coords(unit="Angstrom")], props,
                       metadata={"parser": "PySCF · Molden"})
    return (calc, weights) if projected else calc
