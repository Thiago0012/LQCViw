"""Geometric candidates for nonperiodic structures with explicit hydrogen coordinates."""

import numpy as np
from ase.data import vdw_radii
from scipy.spatial import cKDTree


DISPLAY_LIMIT = 500


class ContactLimitError(ValueError):
    """An optional contact search exceeded its work budget."""


# Operational screens for nonperiodic geometry. Å and degrees; attractive energy is unknown.
CONTACT_LABELS = {
    "hydrogen": "Candidatos D–H···A",
    "halogen": "Candidatos R–X···A (halogênio)",
    "chalcogen": "Candidatos R–Ch···A (calcogênio)",
    "salt": "Pares de cargas formais opostas",
    "contact": "Contatos próximos",
}


def geometric_contacts(numbers, coords, bonds, cancel=None, *, formal_charges=None):
    numbers = np.asarray(numbers)
    coords = np.asarray(coords, dtype=float)
    neighbors = [set() for _ in numbers]
    for bond in bonds:
        i, j = map(int, bond[:2])
        neighbors[i].add(j)
        neighbors[j].add(i)
    tree = cKDTree(coords)
    result = {key: [] for key in CONTACT_LABELS}
    charges = None if formal_charges is None else np.asarray(formal_charges)
    if charges is not None and charges.shape != numbers.shape:
        raise ValueError("cargas formais incompatíveis com a geometria")
    radii = np.full(len(numbers), np.nan)
    known = numbers < len(vdw_radii)
    radii[known] = vdw_radii[numbers[known]]
    bound = max(4.0 if charges is not None else 3.5, 2 * max((r for r in radii if np.isfinite(r)), default=0))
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
            if i < j and charges is not None and charges[i] * charges[j] < 0 and length <= 4.0:
                result["salt"].append((i, j))
            close = length < radii[i] + radii[j]
            if i < j and numbers[i] != 1 and numbers[j] != 1 and close:
                result["contact"].append((i, j))
            if close and numbers[j] in (7, 8, 16):
                kind = ("halogen" if numbers[i] in (17, 35, 53) and len(neighbors[i]) == 1 else
                        "chalcogen" if numbers[i] in (16, 34, 52) and len(neighbors[i]) == 2 else None)
                if kind:
                    for anchor in neighbors[i]:
                        axis = coords[anchor] - point
                        norm = np.linalg.norm(axis)
                        if norm > 0 and axis @ delta <= -np.sqrt(0.75) * norm * length:
                            result[kind].append((i, j))
                            break
            if numbers[i] != 1 or numbers[j] not in (7, 8, 9) or length > 2.5:
                continue
            for donor in neighbors[i]:
                if numbers[donor] not in (7, 8, 9) or np.linalg.norm(coords[donor] - coords[j]) > 3.5:
                    continue
                dh = coords[donor] - point
                if dh @ delta <= -0.5 * np.linalg.norm(dh) * length:
                    result["hydrogen"].append((i, j))
                    break
    return result
