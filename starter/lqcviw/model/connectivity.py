"""Cartesian connectivity for display and optional closed-shell valence assignment."""
import numpy as np
import periodictable
from scipy.spatial import cKDTree


def infer_bonds(atomic_numbers, positions, *, cancel=None, progress=None, pair_limits=None):
    """Adaptive default for coordinate-only callers."""
    from .abp import adaptive_pairs

    return adaptive_pairs(atomic_numbers, positions, include_prior=True, pair_limits=pair_limits,
                          cancel=cancel, progress=progress).connected()


def infer_legacy_bonds(atomic_numbers, positions, *, cancel=None, progress=None, pair_limits=None):
    """Reproduce the dev7 distance rule for an explicitly requested comparison."""
    radii = np.array([
        periodictable.elements[int(number)].covalent_radius or 0
        for number in atomic_numbers
    ])
    positions = np.asarray(positions, dtype=float)
    numbers = np.asarray(atomic_numbers)
    limits = {}
    for (a, b), (lo, hi) in (pair_limits or {}).items():
        if not 1 <= a <= 118 or not 1 <= b <= 118 or not 0 <= lo < hi or not np.isfinite(hi):
            raise ValueError("intervalo de distâncias inválido")
        limits[tuple(sorted((a, b)))] = (lo, hi)
    custom = {z for pair in limits for z in pair}
    known = np.flatnonzero((radii > 0) | np.isin(numbers, list(custom))) if limits else np.flatnonzero(radii > 0)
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
        for (a, b), (_, hi) in limits.items():
            mask = np.isin(numbers[known[start:stop]], (a, b))
            search[mask] = np.maximum(search[mask], hi)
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
        if limits:
            keep &= (usable[left] > 0) & (usable[right] > 0)
            za, zb = numbers[known[left]], numbers[known[right]]
            for (a, b), (lo, hi) in limits.items():
                mask = ((za == a) & (zb == b)) | ((za == b) & (zb == a))
                keep[mask] = (separation[mask] > lo) & (separation[mask] <= hi)
        result.append(np.column_stack((known[left[keep]], known[right[keep]])))
        if progress:
            progress(stop / len(known))
    return np.concatenate(result)


def perceive_bond_orders(calculation, frame, total_charge):
    """Closed-shell, nonperiodic main-group XYZ with explicit hydrogens. IDs are one-based."""
    from rdkit import Chem, rdBase
    from rdkit.Chem import rdDetermineBonds

    if calculation.bonds is not None:
        raise ValueError("arquivo com tabela de ligações explícita")
    if calculation.metadata.get("pbc") or len(calculation.atom_ids) > 256:
        raise ValueError("percepção de valência restrita a moléculas isoladas até 256 átomos")
    if not set(calculation.atomic_numbers) <= {1, 5, 6, 7, 8, 9, 14, 15, 16, 17, 35, 53}:
        raise ValueError("elemento fora da cobertura de percepção de valência")
    known_charge = calculation.properties.get("charge", {}).get("value")
    mult = calculation.properties.get("mult", {}).get("value")
    if known_charge is not None and known_charge != total_charge:
        raise ValueError("carga solicitada diverge do cálculo")
    if (mult is not None and mult != 1) or (sum(map(int, calculation.atomic_numbers)) - total_charge) % 2:
        raise ValueError("percepção de valência requer camada fechada")
    coords = calculation.coords_angstrom[frame]
    graph = Chem.RWMol()
    conformer = Chem.Conformer(len(coords))
    for index, (number, point) in enumerate(zip(calculation.atomic_numbers, coords)):
        atom = Chem.Atom(int(number))
        atom.SetNoImplicit(True)
        graph.AddAtom(atom)
        conformer.SetAtomPosition(index, tuple(point))
    graph.AddConformer(conformer)
    from .abp import perceive

    for a, b in perceive(calculation, frame, mode="geometry").pairs:
        graph.AddBond(int(a), int(b), Chem.BondType.SINGLE)
    try:
        rdDetermineBonds.DetermineBondOrders(graph, charge=total_charge, maxIterations=10000)
    except RuntimeError as exc:
        raise ValueError(f"atribuição de valência falhou: {exc}") from exc
    return {
        "origin": f"RDKit {rdBase.rdkitVersion} DetermineBondOrders",
        "frame": frame + 1, "charge_e": total_charge,
        "formal_charges_e": [atom.GetFormalCharge() for atom in graph.GetAtoms()],
        "bonds": [[b.GetBeginAtomIdx() + 1, b.GetEndAtomIdx() + 1, b.GetBondTypeAsDouble()] for b in graph.GetBonds()],
    }
