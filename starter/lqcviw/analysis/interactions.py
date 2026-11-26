"""Geometric candidates for nonperiodic structures with explicit hydrogen coordinates."""

import numpy as np
from ase.data import vdw_radii
from scipy.spatial import cKDTree


DISPLAY_LIMIT = 500


class ContactLimitError(ValueError):
    """An optional contact search exceeded its work budget."""


def geometric_contacts(numbers, coords, bonds, cancel=None):
    numbers = np.asarray(numbers)
    coords = np.asarray(coords, dtype=float)
    neighbors = [set() for _ in numbers]
    for bond in bonds:
        i, j = map(int, bond[:2])
        neighbors[i].add(j)
        neighbors[j].add(i)
    tree = cKDTree(coords)
    contacts, hydrogen = [], []
    radii = np.full(len(numbers), np.nan)
    known = numbers < len(vdw_radii)
    radii[known] = vdw_radii[numbers[known]]
    bound = max(3.5, 2 * max((r for r in radii if np.isfinite(r)), default=0))
    budget = 0
    for i, point in enumerate(coords):
        if cancel and i % 64 == 0:
            cancel.check()
        hits = tree.query_ball_point(point, bound)
        budget += len(hits)
        if budget > 2_000_000:
            raise ContactLimitError("densidade de vizinhos acima do limite da análise de contatos")
        for j in hits:
            if j == i or j in neighbors[i] or neighbors[i] & neighbors[j]:
                continue
            delta = coords[j] - point
            length = np.linalg.norm(delta)
            if length < 0.3:
                continue
            if i < j and numbers[i] != 1 and numbers[j] != 1 and length < radii[i] + radii[j]:
                contacts.append((i, j))
            if numbers[i] != 1 or numbers[j] not in (7, 8, 9) or length > 2.5:
                continue
            for donor in neighbors[i]:
                if numbers[donor] not in (7, 8, 9) or np.linalg.norm(coords[donor] - coords[j]) > 3.5:
                    continue
                dh = coords[donor] - point
                if dh @ delta <= -0.5 * np.linalg.norm(dh) * length:
                    hydrogen.append((i, j))
                    break
    return {"hydrogen": hydrogen, "contact": contacts}
