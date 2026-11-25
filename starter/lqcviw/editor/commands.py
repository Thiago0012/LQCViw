"""Create a separate geometry after a Cartesian coordinate edit."""
import numpy as np

from ..model.records import Calculation


def move_atom(calculation, frame, atom_id, point):
    point = np.asarray(point, dtype=float)
    if point.shape != (3,) or not np.isfinite(point).all():
        raise ValueError("coordenada inválida")
    if not 1 <= atom_id <= len(calculation.atom_ids):
        raise ValueError("átomo fora da faixa")
    positions = calculation.coords_angstrom[frame].copy()
    positions[atom_id - 1] = point
    metadata = {k: calculation.metadata[k] for k in ("cell_angstrom", "pbc") if k in calculation.metadata}
    metadata.update(parent=calculation.id, parent_frame=frame, edited=True)
    return Calculation(calculation.source, "Geometria editada", calculation.atomic_numbers,
                       [positions], metadata=metadata, bonds=calculation.bonds)
