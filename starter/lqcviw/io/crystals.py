"""Read a VASP 5 POSCAR/CONTCAR with a single positive scale factor."""
from pathlib import Path

import numpy as np

from ..model.records import Calculation
from .xyz import ELEMENTS


def read_poscar(path, *, cancel=None, progress=None):
    with Path(path).open(encoding="utf-8") as source:
        title = source.readline().strip()
        scale = float(source.readline())
        if not np.isfinite(scale) or scale <= 0:
            raise ValueError("POSCAR exige um fator de escala positivo")
        cell = scale * np.array([source.readline().split() for _ in range(3)], dtype=float)
        if cell.shape != (3, 3) or not np.isfinite(cell).all() or np.linalg.matrix_rank(cell) != 3:
            raise ValueError("célula POSCAR singular ou inválida")
        species = [ELEMENTS.index(s) for s in source.readline().split()]
        counts = [int(n) for n in source.readline().split()]
        if len(species) != len(counts) or any(n < 0 for n in counts):
            raise ValueError("contagens POSCAR inválidas")
        mode = source.readline().strip().lower()
        if mode.startswith("s"):
            mode = source.readline().strip().lower()
        if not mode.startswith(("d", "c", "k")):
            raise ValueError("modo de coordenadas POSCAR inválido")
        positions = []
        for i in range(sum(counts)):
            if cancel and i % 256 == 0:
                cancel.check()
            row = source.readline().split()
            if len(row) < 3:
                raise ValueError("POSCAR truncado")
            positions.append([float(x) for x in row[:3]])
        coords = np.asarray(positions)
        coords = coords @ cell if mode.startswith("d") else coords * scale
    return Calculation(str(path), "VASP POSCAR", np.repeat(species, counts), [coords],
                       metadata={"title": title, "cell_angstrom": cell.tolist(), "pbc": [True]*3})
