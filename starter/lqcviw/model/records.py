"""Records shared by readers, analysis and the view."""
from dataclasses import dataclass, field
from uuid import uuid4

import numpy as np


@dataclass
class Calculation:
    source: str
    engine: str
    atomic_numbers: np.ndarray
    coords_angstrom: np.ndarray
    properties: dict = field(default_factory=dict)
    status: str = "unknown"
    metadata: dict = field(default_factory=dict)
    frame_comments: tuple[str, ...] = ()
    id: str = field(default_factory=lambda: str(uuid4()))
    bonds: tuple | None = None
    volume: object | None = None
    velocities_angstrom_per_ps: np.ndarray | None = None
    atom_ids: np.ndarray = field(init=False)

    def __post_init__(self):
        numbers = np.asarray(self.atomic_numbers)
        if (
            numbers.ndim != 1
            or not numbers.size
            or not np.issubdtype(numbers.dtype, np.integer)
            or not np.all((1 <= numbers) & (numbers <= 118))
        ):
            raise ValueError("números atômicos inválidos")
        coordinates = np.asarray(self.coords_angstrom, dtype=float)
        if (
            coordinates.ndim != 3
            or coordinates.shape[1:] != (numbers.size, 3)
            or not coordinates.shape[0]
        ):
            raise ValueError("coordenadas inválidas")
        disk_backed = isinstance(self.coords_angstrom, np.memmap) and self.coords_angstrom.mode == "r" and self.coords_angstrom.dtype == np.float64
        flat = coordinates.reshape(-1, 3)
        for start in range(0, len(flat), 65536):
            if not np.isfinite(flat[start:start + 65536]).all():
                raise ValueError("coordenadas inválidas")
        if self.frame_comments and len(self.frame_comments) != len(coordinates):
            raise ValueError("comentários não correspondem aos quadros")
        self.atomic_numbers = numbers.astype(np.int16, copy=True)
        self.coords_angstrom = self.coords_angstrom if disk_backed else coordinates.copy()
        if self.velocities_angstrom_per_ps is not None:
            velocity = np.asarray(self.velocities_angstrom_per_ps, dtype=float)
            if velocity.shape != coordinates.shape or any(not np.isfinite(velocity[i:i+1]).all() for i in range(len(velocity))):
                raise ValueError("velocidades incompatíveis com a trajetória")
            self.velocities_angstrom_per_ps = velocity.copy() if velocity.flags.writeable else velocity
            self.velocities_angstrom_per_ps.flags.writeable = False
        self.atom_ids = np.arange(1, numbers.size + 1)
        self.atomic_numbers.flags.writeable = False
        self.coords_angstrom.flags.writeable = False
        self.atom_ids.flags.writeable = False
