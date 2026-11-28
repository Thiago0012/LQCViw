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
    "stack": "Candidatos π–π paralelos",
    "cation_pi": "Candidatos cátion–π",
    "anion_pi": "Candidatos ânion–π",
    "salt": "Pares de cargas formais opostas",
    "contact": "Contatos próximos",
}


def geometric_contacts(numbers, coords, bonds, cancel=None, *, formal_charges=None, mdl_aromatic=False):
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
    if mdl_aromatic and any(order == 4 for _,_,order in bonds):
        aromatic_contacts(numbers, coords, bonds, neighbors, charges, result, cancel)
    return result


def contact_point(coords, site):
    """A ring endpoint is its geometric centroid; an atomic endpoint is its coordinate."""
    return coords[list(site)].mean(axis=0) if isinstance(site, tuple) else coords[site]


def aromatic_contacts(numbers, coords, bonds, neighbors, charges, result, cancel):
    # Ring candidates are restricted to explicit aromatic MDL edges, never inferred from proximity.
    from rdkit import Chem

    graph = Chem.RWMol()
    aromatic = [(a, b) for a, b, order in bonds if order == 4]
    atoms = sorted({i for pair in aromatic for i in pair})
    lookup = {i: graph.AddAtom(Chem.Atom(int(numbers[i]))) for i in atoms}
    for a, b in aromatic:
        graph.AddBond(lookup[a], lookup[b], Chem.BondType.AROMATIC)
    rings, centers, normals = [], [], []
    for cycle in Chem.GetSymmSSSR(graph):
        if len(cycle) not in (5, 6):
            continue
        ring = tuple(atoms[i] for i in cycle)
        points = coords[list(ring)]
        center = points.mean(axis=0)
        _, s, axes = np.linalg.svd(points - center, full_matrices=False)
        # Reject collinear/warped geometry. Planarity tolerance is 5 degrees (PLIP).
        if s[1] < 1e-6 or s[2] > s[1] * np.tan(np.deg2rad(5)):
            continue
        rings.append(ring)
        centers.append(center)
        normals.append(axes[-1])
    if not rings:
        return
    tree = cKDTree(centers)
    charged = np.flatnonzero(charges) if charges is not None else []
    ion_tree = cKDTree(coords[charged]) if len(charged) else None
    visits = 0
    for i, ring in enumerate(rings):
        if cancel:
            cancel.check()
        near = tree.query_ball_point(centers[i], 5.5)
        ions = ion_tree.query_ball_point(centers[i], 6.) if ion_tree else ()
        visits += len(near) + len(ions)
        if visits > 200000:
            raise ContactLimitError("muitos centros aromáticos próximos para a análise")
        bonded = set(ring).union(*(neighbors[a] for a in ring))
        for j in near:
            if j <= i or bonded.intersection(rings[j]):
                continue
            delta = centers[j] - centers[i]
            cosine = abs(normals[i] @ normals[j])
            offsets = [np.linalg.norm(delta - (delta @ axis) * axis) for axis in (normals[i], normals[j])]
            if np.linalg.norm(delta) > 0.5 and max(offsets) <= 2 and cosine >= np.cos(np.deg2rad(30)):
                result["stack"].append((ring, rings[j]))
        for idx in ions:
            j = int(charged[idx])
            delta = coords[j] - centers[i]
            height = abs(delta @ normals[i])
            offset = np.linalg.norm(delta - (delta @ normals[i]) * normals[i])
            if j not in bonded and height > 0.5 and offset <= 2 and height > offset:
                result["cation_pi" if charges[j] > 0 else "anion_pi"].append((ring, j))
