"""ASE adapters for periodic extended XYZ and ordered single-block CIF files."""
from pathlib import Path

import ase
from ase.io import iread
import numpy as np

from ..model.records import Calculation


def read_ase_structure(path, *, cancel=None, progress=None):
    path = Path(path)
    fmt = "cif" if path.suffix.lower() == ".cif" else "extxyz"
    positions, cells, boundaries = [], [], []
    numbers = None
    metadata = {"parser": f"ase.io.{fmt}", "ase_version": ase.__version__}
    for atoms in iread(str(path), format=fmt, index=":", parallel=False):
        if cancel:
            cancel.check()
        if fmt == "cif":
            if positions:
                raise ValueError("selecione um único bloco estrutural do CIF")
            for site in atoms.info.get("occupancy", {}).values():
                if len(site) != 1 or not np.isclose(next(iter(site.values())), 1.0):
                    raise ValueError("CIF contém ocupações parciais ou desordem")
            group = atoms.info.get("spacegroup")
            if group is not None:
                metadata["space_group_number"] = int(group.no)
                metadata["space_group_symbol"] = group.symbol
        if numbers is None:
            numbers = atoms.numbers.copy()
        if not np.array_equal(numbers, atoms.numbers):
            raise ValueError("composição ou ordem variou na trajetória")
        periodic = atoms.pbc.tolist()
        if boundaries and periodic != boundaries:
            raise ValueError("condição de contorno mudou entre quadros")
        boundaries = periodic
        if any(periodic):
            cell = atoms.cell.array
            if not np.isfinite(cell).all() or abs(np.linalg.det(cell)) < 1e-10:
                raise ValueError("a célula periódica deve ter volume finito positivo")
            cells.append(cell.tolist())
        positions.append(atoms.positions.copy())
    if cells:
        metadata.update(pbc=boundaries, cell_angstrom=cells[-1], frame_cells_angstrom=cells)
    if progress:
        progress(1)
    return Calculation(str(path), fmt.upper(), numbers, positions, metadata=metadata)
