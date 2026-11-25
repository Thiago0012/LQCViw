"""Infer contacts for display from Cordero covalent radii and Cartesian distances.

This does not establish bond orders, metal coordination chemistry, or PBC links.
"""
import numpy as np
import periodictable
from scipy.spatial import cKDTree


def infer_bonds(atomic_numbers, positions, *, cancel=None, progress=None):
    radii = np.array([
        periodictable.elements[int(number)].covalent_radius or 0
        for number in atomic_numbers
    ])
    positions = np.asarray(positions, dtype=float)
    known = np.flatnonzero(radii > 0)
    if len(known) < 2:
        return np.empty((0, 2), dtype=np.intp)
    points, usable = positions[known], radii[known]
    if cancel:
        cancel.check()
    tree = cKDTree(points)
    result = []
    candidates = 0
    max_radius = usable.max()
    for start in range(0, len(known), 256):
        if cancel:
            cancel.check()
        stop = min(start + 256, len(known))
        search = 1.20 * (usable[start:stop] + max_radius)
        counts = tree.query_ball_point(points[start:stop], search, return_length=True)
        candidates += int(counts.sum())
        if candidates > 4_000_000:
            raise ValueError("geometria densa demais para inferência segura de ligações")
        hits = tree.query_ball_point(points[start:stop], search, return_sorted=True)
        left = np.repeat(np.arange(start, stop), counts)
        right = np.concatenate(hits, dtype=np.intp)
        forward = left < right
        left, right = left[forward], right[forward]
        separation = np.linalg.norm(points[left] - points[right], axis=1)
        keep = (separation > 0.3) & (separation <= 1.20 * (usable[left] + usable[right]))
        result.append(np.column_stack((known[left[keep]], known[right[keep]])))
        if progress:
            progress(stop / len(known))
    return np.concatenate(result)
