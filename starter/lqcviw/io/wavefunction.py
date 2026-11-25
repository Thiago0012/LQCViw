"""Read a single scalar Gaussian CUBE field in its native grid convention."""
from dataclasses import dataclass
from pathlib import Path

import numpy as np

BOHR_ANGSTROM = 0.529177210903


@dataclass(frozen=True)
class ScalarGrid:
    origin_angstrom: np.ndarray
    axes_angstrom: np.ndarray
    values: np.ndarray
    comments: tuple[str, str]


def read_cube(path):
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
        for _ in range(atom_count):
            if len(source.readline().split()) != 5:
                raise ValueError("lista de átomos CUBE incompleta")
        values = (float(token.replace("D", "E")) for line in source for token in line.split())
        output = np.fromiter(values, dtype=float, count=size)
        if next(values, None) is not None or not np.isfinite(output).all():
            raise ValueError("valores CUBE incompatíveis com a grade")
    return ScalarGrid(origin * scale, axes * scale, output.reshape(shape), comments)
