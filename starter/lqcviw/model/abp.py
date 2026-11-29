"""LQCViw Adaptive Bond Perception. Pair-specific evidence for non-periodic coordinates."""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy.special import expit
from scipy.spatial import cKDTree

# ABP-G1, Å. Reproduce with benchmarks/abp_calibracao.py and the locked RDKit corpus.
# Longest labeled bond, nearest labeled nonbond, positive examples, positive molecules.
PAIR_EVIDENCE = {
    (1, 6): (1.146058, 1.885899, 489, 32),
    (1, 7): (1.009036, 1.917331, 18, 9),
    (1, 8): (0.96709, 1.793965, 53, 23),
    (6, 6): (1.577462, 2.028238, 1209, 132),
    (6, 7): (1.49451, 2.010113, 282, 93),
    (6, 8): (1.453932, 2.16252, 416, 122),
    (6, 9): (1.380184, 2.272004, 161, 68),
    (6, 16): (1.821509, 2.407156, 26, 16),
    (6, 17): (1.803094, 2.513324, 29, 20),
    (6, 35): (1.914893, 2.835728, 7, 7),
    (7, 7): (1.427915, 2.256302, 14, 13),
    (7, 8): (1.415961, 2.221067, 28, 15),
    (7, 16): (1.730122, 2.585015, 4, 4),
    (8, 16): (1.522016, 2.796994, 15, 6),
}


def geometric_score(distance, inner, outer):
    """Continuous display scale. Endpoints map to 0.9 and 0.1 by convention."""
    return expit(2 * np.log(9) * ((inner + outer) / 2 - distance) / (outer - inner))


@dataclass(frozen=True)
class GeometricPairs:
    indices: np.ndarray
    scores: np.ndarray
    accepted: np.ndarray

    def connected(self):
        return self.indices[self.accepted]


def adaptive_pairs(numbers, positions, *, include_prior=False, pair_limits=None, cancel=None, progress=None):
    """Report calibrated pair classes within their sampled transition interval."""
    numbers, positions = np.asarray(numbers), np.asarray(positions, dtype=float)
    if (positions.shape != (len(numbers), 3) or not np.isfinite(positions).all()
            or not np.issubdtype(numbers.dtype, np.integer) or np.any((numbers < 1) | (numbers > 118))):
        raise ValueError("espécies ou coordenadas inválidas para ABP")
    upper = np.zeros((119, 119))
    lower = np.full_like(upper, 0.3)
    if include_prior:
        ref, scale = radius_prior()
        upper[:] = ref + RADIUS_SCALE * scale
    calibrated = np.zeros_like(upper, dtype=bool)
    inner = np.zeros_like(upper)
    for (a, b), (lo, hi, _, _) in PAIR_EVIDENCE.items():
        upper[a, b] = upper[b, a] = hi
        inner[a, b] = inner[b, a] = lo
        calibrated[a, b] = calibrated[b, a] = True
    for (a, b), (lo, hi) in (pair_limits or {}).items():
        if not 1 <= a <= 118 or not 1 <= b <= 118 or not 0 <= lo < hi or not np.isfinite(hi):
            raise ValueError("intervalo de distâncias inválido")
        upper[a, b] = upper[b, a] = hi
        lower[a, b] = lower[b, a] = lo
        calibrated[a, b] = calibrated[b, a] = False
    reach = upper[:, np.unique(numbers)].max(axis=1) if len(numbers) else np.zeros(119)
    tree = cKDTree(positions)
    chunks, values, accepted = [], [], []
    visits = 0
    for start in range(0, len(numbers), 256):
        if cancel:
            cancel.check()
        stop = min(start + 256, len(numbers))
        points, radii = positions[start:stop], reach[numbers[start:stop]]
        counts = tree.query_ball_point(points, radii, return_length=True)
        visits += int(np.sum(counts))
        if visits > 4_000_000:
            raise ValueError("geometria densa demais para a busca ABP")
        right = np.concatenate(tree.query_ball_point(points, radii, return_sorted=True), dtype=np.intp)
        left = np.repeat(np.arange(start, stop), counts)
        unique = right > left
        left, right = left[unique], right[unique]
        a, b = numbers[left], numbers[right]
        distances = np.linalg.norm(positions[left] - positions[right], axis=1)
        mask = (distances > lower[a, b]) & (distances <= upper[a, b])
        chunks.append(np.column_stack((left[mask], right[mask])))
        a, b, distances = a[mask], b[mask], distances[mask]
        use_score = calibrated[a, b]
        scores = np.full(len(a), np.nan)
        ai, bi = a[use_score], b[use_score]
        scores[use_score] = geometric_score(distances[use_score], inner[ai, bi], upper[ai, bi])
        values.append(scores)
        accepted.append(~use_score | (scores >= 0.5))
        if progress:
            progress(stop / len(numbers))
    if not chunks:
        return GeometricPairs(np.empty((0, 2), dtype=np.intp), np.empty(0), np.empty(0, dtype=bool))
    return GeometricPairs(np.concatenate(chunks), np.concatenate(values), np.concatenate(accepted))


RADIUS_SCALE = 5.078412284529917  # fit_radius_scale, RDKit training sets, ABP-G1


@lru_cache(maxsize=1)
def radius_prior():
    """Reference sums in Å and pair scale for classes outside the labeled calibration."""
    from periodictable import elements
    from periodictable.covalent_radius import CorderoPyykko

    single = np.zeros(119)
    cordero = np.zeros(119)
    errors = np.zeros(119)
    for line in CorderoPyykko.splitlines():
        fields = line.split()
        if not fields or not fields[0].isdigit():
            continue
        z = int(fields[0])
        single[z] = float(fields[3])
        cordero[z] = elements[z].covalent_radius or 0.0
        errors[z] = elements[z].covalent_radius_uncertainty or 0.0
    ref = np.maximum(single[:, None] + single, cordero[:, None] + cordero)
    # The 0.028 Å is the published residual SD of the molecular single-bond fit.
    scale = np.maximum(np.hypot(errors[:, None], errors), 0.028)
    return ref, scale


@dataclass(frozen=True)
class Perception:
    pairs: object
    method: str
    origin: str
    geometry: GeometricPairs | None = None
    periodic_images: tuple = ()
    unreported_candidates: tuple = ()
    shared_ligands: tuple = ()

    @property
    def display_candidates(self):
        return self.unreported_candidates + tuple((a, b) for a, b, _ in self.shared_ligands)


def perceive(calc, frame, *, mode="auto", pair_limits=None, cancel=None, progress=None):
    """Resolve the molecular display for one frame without changing the source record."""
    if calc.bonds is not None:
        return Perception(calc.bonds, "explicit", calc.metadata.get("bond_origin", "MDL V2000 · conectividade explícita"))
    if any(calc.metadata.get("pbc", ())):
        from ..analysis.crystals import periodic_shell

        if not all(calc.metadata["pbc"]) or len(calc.atom_ids) > 128:
            return Perception((), "periodic", "Busca automática de imagens disponível para células 3D até 128 sítios.")
        # Each directed segment starts at a primary site and ends at the midpoint
        # towards its periodic neighbour. Never connect unshifted atom IDs across a boundary.
        images = []
        for site in range(len(calc.atom_ids)):
            try:
                shell = periodic_shell(calc, frame, site, 6.0, cancel=cancel)
            except ValueError as error:
                return Perception((), "periodic", f"Coordenação automática indisponível: {error}")
            images.extend((site, *neighbor) for neighbor in shell["neighbors"])
            if progress:
                progress((site + 1) / len(calc.atom_ids))
        return Perception((), "periodic", "Coordenação geométrica de Hoppe · imagens até 6 Å, peso > 0,2",
                          periodic_images=tuple(images))
    if mode == "legacy":
        from .connectivity import infer_legacy_bonds

        pairs = infer_legacy_bonds(calc.atomic_numbers, calc.coords_angstrom[frame], pair_limits=pair_limits,
                            cancel=cancel, progress=progress)
        return Perception(pairs, "legacy", "Legado dev7 · 1,20 × soma dos raios de Cordero")
    if mode not in ("auto", "geometry"):
        raise ValueError("método de percepção desconhecido")
    method, title, electronic = electronic_pairs(calc, frame)
    if electronic and mode == "auto" and not pair_limits:
        # Preserve the printed index in its own table. A cylinder denotes a reported pair.
        pairs = np.array([(a, b) for a, b, _ in electronic["pairs"]], dtype=np.intp)
        origin = f"{title} · pares impressos, limite {electronic['threshold']:g}"
        # The cutoff censors the electronic evidence. Keep geometry-only candidates separate.
        try:
            estimates = adaptive_pairs(calc.atomic_numbers, calc.coords_angstrom[frame],
                                       include_prior=True, cancel=cancel, progress=progress)
        except ValueError as exc:
            return Perception(pairs, method, f"{origin} · avaliação geométrica indisponível ({exc})")
        printed = {tuple(sorted((a,b))) for a,b in pairs}
        candidates = tuple((int(a),int(b)) for a,b in estimates.connected() if (a,b) not in printed)
        if candidates:
            origin += f" · {len(candidates)} candidatos geométricos sem índice impresso"
        return Perception(pairs, method, origin, unreported_candidates=candidates)
    geometry = adaptive_pairs(calc.atomic_numbers, calc.coords_angstrom[frame], include_prior=True,
                              pair_limits=pair_limits, cancel=cancel, progress=progress)
    pairs = geometry.connected()
    origin = "ABP-G1 · intervalos calibrados por elementos e extrapolação por raios"
    if mode == "auto":
        pairs, ambiguous = bridged_centers(calc.atomic_numbers, pairs, pair_limits)
        if ambiguous:
            return Perception(pairs, "geometry", origin + " · centros com ligantes compartilhados",
                              geometry, shared_ligands=ambiguous)
    return Perception(pairs, "geometry", origin, geometry)


def electronic_pairs(calc, frame):
    for key, method, title in (("mayer_frames", "mayer", "Índices de Mayer · ORCA"),
                               ("xtb_wbo_frames", "wbo", "Índices WBO · xTB")):
        entry = calc.metadata.get(key, {}).get(frame)
        if entry is not None:
            return method, title, entry
    return None, None, None


_TRANSITION_METALS = frozenset((*range(21,31), *range(39,49), *range(72,81), *range(104,113)))


def bridged_centers(numbers, pairs, pair_limits=None):
    """Flag direct metal contacts indistinguishable from ligand-bridged proximity by distance alone."""
    metals = _TRANSITION_METALS | {4, 12, 20, 38, 56, 88}
    metal_sites = np.isin(numbers, list(metals))
    if not len(pairs) or np.count_nonzero(metal_sites) < 2:
        return pairs, ()
    left, right = pairs.T
    both = np.flatnonzero(metal_sites[left] & metal_sites[right])
    if not len(both):
        return pairs, ()
    # Common N/O/halide, P/S/Se donor sites are evidence for a possible bridge.
    # A direct electronic interaction can coexist; leave its existence unresolved.
    donor = np.isin(numbers, [7, 8, 9, 15, 16, 17, 34, 35, 53])
    from collections import defaultdict
    attached = defaultdict(set)
    for a, b in pairs[metal_sites[left] & donor[right]]:
        attached[a].add(int(b))
    for a, b in pairs[metal_sites[right] & donor[left]]:
        attached[b].add(int(a))
    keep = np.ones(len(pairs), dtype=bool)
    uncertain = []
    for index in both:
        a, b = pairs[index]
        if pair_limits and tuple(sorted((numbers[a], numbers[b]))) in pair_limits:
            continue
        shared = attached[a] & attached[b]
        if shared:
            keep[index] = False
            uncertain.append((int(a), int(b), tuple(sorted(shared))))
    return pairs[keep], tuple(uncertain)


def geometric_environment(a, b):
    """Qualify geometric candidates without asserting metal valence or formal order."""
    if a in _TRANSITION_METALS and b in _TRANSITION_METALS:
        return "Candidato metal–metal"
    if a in _TRANSITION_METALS or b in _TRANSITION_METALS:
        return "Candidato metal–ligante"
    return "Par geométrico"


def pair_report(calc, frame, mode="auto"):
    decision = perceive(calc, frame, mode=mode)
    kind, _, electronic = electronic_pairs(calc, frame)
    indices = {(a, b): v for a, b, v in electronic["pairs"]} if electronic else {}
    result = []
    xyz = calc.coords_angstrom[frame]
    for pair in decision.pairs:
        a, b = map(int, pair[:2])
        distance = float(np.linalg.norm(xyz[a] - xyz[b]))
        limits = PAIR_EVIDENCE.get(tuple(sorted(int(z) for z in calc.atomic_numbers[[a,b]])))
        item = {"atom_ids": [a+1, b+1], "distance_angstrom": distance}
        if decision.method == "explicit":
            item["file_bond_code"] = pair[2] if len(pair) > 2 else None
        if decision.method == "geometry":
            item["environment"] = geometric_environment(*calc.atomic_numbers[[a,b]])
            item["calibration"] = "ABP-G1" if limits else "extrapolated radii"
            item["geometric_score"] = float(geometric_score(distance, *limits[:2])) if limits else None
        if electronic:
            item[kind] = indices.get((a,b))
        result.append(item)
    report = {"frame": frame+1, "method": decision.method, "origin": decision.origin,
            "electronic_print_threshold": electronic["threshold"] if electronic else None, "pairs": result}
    if decision.shared_ligands:
        report["metal_contacts"] = [
            {"atom_ids": [a+1, b+1], "possible_bridge_ids": [i+1 for i in donors],
             "distance_angstrom": float(np.linalg.norm(xyz[a] - xyz[b])),
             "direct_bond": None, "origin": "proximidade geométrica com ligante compartilhado"}
            for a, b, donors in decision.shared_ligands]
    if decision.unreported_candidates:
        report["unreported_candidates"] = [
            {"atom_ids": [i+1, j+1], "distance_angstrom": float(np.linalg.norm(xyz[i]-xyz[j])),
             "origin": "ABP-G1" if tuple(sorted(calc.atomic_numbers[[i,j]])) in PAIR_EVIDENCE else "extrapolated radii",
             "electronic_index": None}
            for i,j in decision.unreported_candidates]
    if decision.method == "periodic":
        report["periodic_neighbors"] = [
            {"atom_ids": [i+1, j+1], "image": shift, "distance_angstrom": d, "hoppe_weight": weight}
            for i, j, shift, d, weight in decision.periodic_images]
    return report
