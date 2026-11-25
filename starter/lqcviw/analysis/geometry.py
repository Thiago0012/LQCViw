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
    reference, mobile = (np.asarray(p, dtype=float) for p in (reference, mobile))
    if reference.shape != mobile.shape or reference.ndim != 2 or reference.shape[1] != 3 or not len(reference):
        raise ValueError("geometrias incompatíveis para alinhamento")
    a, b = (p - p.mean(axis=0) for p in (reference, mobile))
    u, _, vt = np.linalg.svd(b.T @ a)
    sign = np.sign(np.linalg.det(u @ vt))
    rotation = u @ np.diag([1, 1, sign]) @ vt
    return float(np.sqrt(np.mean(np.sum((b @ rotation - a) ** 2, axis=1))))
