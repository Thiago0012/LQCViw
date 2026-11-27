"""Displacements for pre-unwrapped trajectories with stable atom ordering."""
import numpy as np


def mean_square_displacement(positions):
    positions = np.asarray(positions, dtype=float)
    if (positions.ndim != 3 or positions.shape[-1] != 3
            or not positions.shape[0] or not positions.shape[1] or not np.isfinite(positions).all()):
        raise ValueError("trajetória inválida")
    displacement = positions - positions[0]
    return np.mean(np.sum(displacement ** 2, axis=-1), axis=1)


def pair_rdf(calculation, atomic_a, atomic_b, radius, bins=80, *, cancel=None, progress=None):
    """Partial g_AB(r) with finite-size normalization for fully periodic orthorhombic cells."""
    from scipy.spatial import cKDTree

    if (calculation.metadata.get("pbc") != [True] * 3 or not np.isfinite(radius)
            or radius <= 0 or not 1 <= bins <= 10000):
        raise ValueError("RDF requer PBC tridimensional, raio positivo e 1 a 10000 intervalos")
    numbers = calculation.atomic_numbers
    mask_a, mask_b = numbers == atomic_a, numbers == atomic_b
    same = atomic_a == atomic_b
    pairs = int(mask_a.sum()) * (int(mask_b.sum()) - int(same))
    if pairs <= 0:
        raise ValueError("a estrutura não contém pares das espécies selecionadas")
    cells = calculation.metadata.get("frame_cells_angstrom")
    if cells is None:
        cells = [calculation.metadata["cell_angstrom"]] * len(calculation.coords_angstrom)
    edges = np.linspace(0, radius, bins + 1)
    shells = (4 * np.pi / 3) * np.diff(edges**3)
    profile = np.zeros(bins)
    for frame, (positions, cell) in enumerate(zip(calculation.coords_angstrom, cells, strict=True)):
        if cancel:
            cancel.check()
        cell = np.asarray(cell)
        lengths = np.linalg.norm(cell, axis=1)
        directions = cell / lengths[:, None]
        if not np.allclose(directions @ directions.T, np.eye(3), atol=1e-9, rtol=0):
            raise ValueError("RDF implementada para células ortorrômbicas")
        if 2 * radius > lengths.min():
            raise ValueError("raio do RDF excede metade da menor aresta")
        box_coords = (positions @ directions.T) % lengths
        box_coords = np.where(box_coords >= lengths, 0.0, box_coords)
        tree_a = cKDTree(box_coords[mask_a], boxsize=lengths)
        tree_b = tree_a if same else cKDTree(box_coords[mask_b], boxsize=lengths)
        counts = tree_a.count_neighbors(tree_b, edges[1:], cumulative=False)
        if same:
            counts[0] -= int(mask_a.sum())
        profile += counts * lengths.prod() / (pairs * shells)
        if progress:
            progress((frame + 1) / len(cells))
    return (edges[:-1] + edges[1:]) / 2, profile / len(cells)
