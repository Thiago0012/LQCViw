"""Cartesian geometry in Å and degrees."""
import numpy as np


def distance(a, b):
    return float(np.linalg.norm(np.asarray(a) - np.asarray(b)))


def angle(a, b, c):
    u = np.asarray(a) - np.asarray(b)
    v = np.asarray(c) - np.asarray(b)
    norm = np.linalg.norm(u) * np.linalg.norm(v)
    if norm == 0:
        raise ValueError("ângulo indefinido")
    return float(np.degrees(np.arccos(np.clip(np.dot(u, v) / norm, -1, 1))))


def dihedral(a, b, c, d):
    points = np.asarray([a, b, c, d], dtype=float)
    ab, bc, cd = np.diff(points, axis=0)
    axis = np.linalg.norm(bc)
    if axis == 0:
        raise ValueError("diedro indefinido")
    bc /= axis
    u = -ab + np.dot(ab, bc) * bc
    v = cd - np.dot(cd, bc) * bc
    if np.linalg.norm(u) == 0 or np.linalg.norm(v) == 0:
        raise ValueError("diedro indefinido")
    return float(np.degrees(np.arctan2(np.dot(np.cross(bc, u), v), np.dot(u, v))))


def kabsch_rmsd(reference, mobile):
    return kabsch_alignment(reference, mobile)[1]


def kabsch_alignment(reference, mobile):
    reference, mobile = (np.asarray(p, dtype=float) for p in (reference, mobile))
    if reference.shape != mobile.shape or reference.ndim != 2 or reference.shape[1] != 3 or not len(reference):
        raise ValueError("geometrias incompatíveis para alinhamento")
    a, b = (p - p.mean(axis=0) for p in (reference, mobile))
    u, _, vt = np.linalg.svd(b.T @ a)
    sign = np.sign(np.linalg.det(u @ vt))
    rotation = u @ np.diag([1, 1, sign]) @ vt
    rotated = b @ rotation
    return rotated + reference.mean(axis=0), float(np.sqrt(np.mean(np.sum((rotated - a) ** 2, axis=1))))


def compare_structures(reference, ref_frame, ref_bonds, mobile, mobile_frame, mobile_bonds):
    if reference.metadata.get("pbc") or mobile.metadata.get("pbc"):
        raise ValueError("a sobreposição requer estruturas moleculares sem periodicidade")
    if not np.array_equal(reference.atomic_numbers, mobile.atomic_numbers):
        raise ValueError("confira a identidade e a ordem dos átomos entre as duas fontes")
    a, b = reference.coords_angstrom[ref_frame], mobile.coords_angstrom[mobile_frame]
    aligned, rmsd = kabsch_alignment(a,b)
    def edges(bonds):
        return {tuple(sorted((int(i)+1,int(j)+1))) for i,j,*_ in bonds}
    current, other = edges(ref_bonds), edges(mobile_bonds)
    return aligned, rmsd, sorted(other-current), sorted(current-other)
