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
