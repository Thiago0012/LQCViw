"""Paths A–X–B through a shared periodic image, expressed in X's reference cell."""
from bisect import bisect_right
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from .allen import ALLEN
from ..analysis.crystals import frame_cell
from ..analysis.geometry import angle


@dataclass(frozen=True)
class PeriodicBridge:
    a: int
    image_a: tuple
    site: int
    b: int
    image_b: tuple

    def points(self, calc, frame):
        xyz = calc.coords_angstrom[frame]
        cell = frame_cell(calc, frame)
        return np.array([xyz[self.a] + self.image_a @ cell, xyz[self.site],
                         xyz[self.b] + self.image_b @ cell])

    def record(self, calc, frame):
        a, site, b = self.points(calc, frame)
        return {"A": self.a+1, "imagem_A": self.image_a, "X": self.site+1,
                "imagem_X": (0,0,0), "B": self.b+1, "imagem_B": self.image_b,
                "AX_Angstrom": float(np.linalg.norm(a-site)),
                "XB_Angstrom": float(np.linalg.norm(b-site)), "AXB_graus": angle(a, site, b)}


class PeriodicBridges(Sequence):
    """Index center pairs without materializing O(coordination²) paths per ligand."""
    def __init__(self, numbers, directed_edges):
        neighbors = defaultdict(set)
        for center, site, shift, _, _ in directed_edges:
            if ALLEN[numbers[center]] < ALLEN[1] <= ALLEN[numbers[site]]:
                # Hoppe found X in cell shift about A. Place X at zero and translate A back.
                neighbors[site].add((center, tuple(-v for v in shift)))
        self.rows = []
        self.ends = []
        count = 0
        for site, arms in sorted(neighbors.items()):
            arms = sorted(arms)
            for i in range(len(arms)-1):
                self.rows.append((site, arms, i))
                count += len(arms) - 1 - i
                self.ends.append(count)

    def __len__(self):
        return self.ends[-1] if self.ends else 0

    def __getitem__(self, idx):
        if isinstance(idx, slice):
            return [self[i] for i in range(*idx.indices(len(self)))]
        if idx < 0:
            idx += len(self)
        if not 0 <= idx < len(self):
            raise IndexError(idx)
        group = bisect_right(self.ends, idx)
        site, arms, i = self.rows[group]
        offset = idx - (self.ends[group-1] if group else 0)
        a, ia = arms[i]
        b, ib = arms[i+1+offset]
        return PeriodicBridge(a, ia, site, b, ib)
