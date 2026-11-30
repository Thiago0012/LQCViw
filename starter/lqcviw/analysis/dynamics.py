"""Displacements for pre-unwrapped trajectories with stable atom ordering."""
import numpy as np


def mean_square_displacement(positions):
    positions = np.asarray(positions, dtype=float)
    if (positions.ndim != 3 or positions.shape[-1] != 3
            or not positions.shape[0] or not positions.shape[1] or not np.isfinite(positions).all()):
        raise ValueError("trajetória inválida")
    displacement = positions - positions[0]
    return np.mean(np.sum(displacement ** 2, axis=-1), axis=1)


def rdf_radius_limit(cell):
    """Half the shortest nonzero lattice translation, invariant under basis changes."""
    from ase.geometry import minkowski_reduce

    reduced, _ = minkowski_reduce(cell)
    return 0.5 * np.min(np.linalg.norm(reduced, axis=1))


def _triclinic_counts(positions, cell, mask_a, mask_b, edges, cancel):
    from ase.geometry import find_mic, minkowski_reduce
    from scipy.spatial import cKDTree

    reduced, _ = minkowski_reduce(cell)
    if edges[-1] > 0.5 * np.linalg.norm(reduced, axis=1).min():
        raise ValueError("O raio do RDF excede metade da menor translação periódica.")
    # A real-space neighbor at r must have toroidal fractional distance <= r/σmin.
    # Count each site once and evaluate its displacement under the true lattice metric.
    fractional = np.linalg.solve(np.asarray(reduced).T, positions.T).T % 1.0
    fractional[fractional >= 1.0] = 0.0
    a, b = np.flatnonzero(mask_a), np.flatnonzero(mask_b)
    tree = cKDTree(fractional[b], boxsize=1.)
    reach = np.nextafter(edges[-1] / np.linalg.svd(reduced, compute_uv=False)[-1], np.inf)
    counts = np.zeros(len(edges)-1, dtype=np.int64)
    for first in range(0, len(a), 128):
        if cancel:
            cancel.check()
        ids = a[first:first+128]
        # Keep candidate allocations bounded, even in a dense or highly skewed box.
        for idx in ids:
            hits = b[tree.query_ball_point(fractional[idx], reach)]
            for offset in range(0, len(hits), 4096):
                if cancel:
                    cancel.check()
                _, distances = find_mic(positions[hits[offset:offset+4096]] - positions[idx], reduced)
                bins = np.searchsorted(edges[1:], distances)
                counts += np.bincount(bins[bins < len(counts)], minlength=len(counts))
    return counts


def pair_rdf(calculation, atomic_a, atomic_b, radius, bins=80, *, cancel=None, progress=None):
    """Partial g_AB(r) with finite-size normalization for fully periodic cells, including triclinic metrics."""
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
        if np.allclose(directions @ directions.T, np.eye(3), atol=1e-9, rtol=0):
            if 2 * radius > lengths.min():
                raise ValueError("raio do RDF excede metade da menor aresta")
            box_coords = (positions @ directions.T) % lengths
            box_coords = np.where(box_coords >= lengths, 0.0, box_coords)
            tree_a = cKDTree(box_coords[mask_a], boxsize=lengths)
            tree_b = tree_a if same else cKDTree(box_coords[mask_b], boxsize=lengths)
            counts = tree_a.count_neighbors(tree_b, edges[1:], cumulative=False)
        else:
            counts = _triclinic_counts(positions, cell, mask_a, mask_b, edges, cancel)
        if same:
            counts[0] -= int(mask_a.sum())
        profile += counts * abs(np.linalg.det(cell)) / (pairs * shells)
        if progress:
            progress((frame + 1) / len(cells))
    return (edges[:-1] + edges[1:]) / 2, profile / len(cells)


def trajectory_displacements(calc, atom_ids, *, unwrap=False, align=False, cancel=None, progress=None):
    """Equal-weight single-origin MSD and RMSD; time-population RMSF via Welford."""
    from .geometry import kabsch_alignment
    from .crystals import frame_cell
    from ase.geometry import find_mic

    ids = np.asarray(atom_ids)
    if (ids.ndim != 1 or not np.issubdtype(ids.dtype, np.integer) or not len(ids)
            or np.any(ids < 1) or np.any(ids > len(calc.atom_ids)) or len(np.unique(ids)) != len(ids)):
        raise ValueError("A seleção requer identificadores atômicos únicos e presentes em todos os quadros.")
    if len(calc.coords_angstrom) < 2:
        raise ValueError("A análise requer pelo menos dois quadros.")
    if align and unwrap:
        raise ValueError("O ajuste rígido requer coordenadas moleculares já contínuas e a molécula inteira.")
    if unwrap and calc.metadata.get("pbc") != [True]*3:
        raise ValueError("A reconstrução por imagem mínima requer periodicidade 3D.")
    reference_cell = frame_cell(calc, 0) if unwrap else None
    ix = ids - 1
    ref = calc.coords_angstrom[0,ix]
    if align and (len(ix) < 3 or np.linalg.matrix_rank(ref - ref.mean(axis=0)) < 2):
        raise ValueError("O ajuste rígido requer pelo menos três átomos não colineares.")
    mean = np.zeros_like(ref)
    squared = np.zeros_like(ref)
    n_frames = len(calc.coords_angstrom)
    msd, rmsd = np.empty(n_frames), np.empty(n_frames)
    previous, unwrapped = ref, ref.copy()
    for f, positions in enumerate(calc.coords_angstrom):
        if cancel:
            cancel.check()
        raw = positions[ix]
        if unwrap:
            if not np.allclose(frame_cell(calc, f), reference_cell, rtol=1e-8, atol=1e-9):
                raise ValueError("A reconstrução de imagens exige uma célula constante; forneça coordenadas contínuas para célula variável.")
            if f:
                step, _ = find_mic(raw-previous, reference_cell)
                unwrapped += step
            previous = raw
            current = unwrapped
        else:
            current = raw
        msd[f] = np.sum((current-ref)**2) / len(ix)
        if align:
            current, rmsd[f] = kabsch_alignment(ref, current)
        else:
            rmsd[f] = np.sqrt(msd[f])
        delta = current-mean
        mean += delta/(f+1)
        squared += delta*(current-mean)
        if progress:
            progress((f+1)/n_frames)
    rmsf = np.sqrt(np.maximum(0., squared.sum(axis=1)/n_frames))
    return {"ids": ids, "msd": msd, "rmsd": rmsd, "rmsf": rmsf, "unwrap": unwrap, "align": align}


def velocity_autocorrelation(calc, atom_ids, *, cancel=None, progress=None):
    """Average v(t)·v(t+lag) over atoms and all available time origins, in Å²/ps²."""
    from scipy.fft import next_fast_len, rfft, irfft

    velocities = calc.velocities_angstrom_per_ps
    times = np.asarray(calc.metadata.get("frame_times_ps", []), dtype=float)
    if velocities is None or len(times) != len(velocities) or len(times) < 2:
        raise ValueError("VACF requer velocidades registradas e tempos físicos por quadro.")
    dt = np.diff(times)
    if dt[0] <= 0 or not np.allclose(dt, dt[0], rtol=1e-7, atol=0):
        raise ValueError("VACF por FFT requer tempos uniformemente espaçados e crescentes.")
    ids = np.asarray(atom_ids)
    if (ids.ndim != 1 or not len(ids) or not np.issubdtype(ids.dtype, np.integer)
            or len(np.unique(ids)) != len(ids) or ids.min() < 1 or ids.max() > len(calc.atom_ids)):
        raise ValueError("Seleção de sítios inválida.")
    n = len(times)
    length = next_fast_len(2 * n - 1, real=True)
    if length > 2_000_000:
        raise ValueError("A trajetória excede o limite de memória por série da VACF.")
    batch = max(1, 16_000_000 // (48 * length))
    power = np.zeros(length // 2 + 1)
    continuous = calc.metadata.get("unwrapped") or not any(calc.metadata.get("pbc", []))
    if continuous:
        position_power = np.zeros_like(power)
        square_sum = np.zeros(n)
    for start in range(0, len(ids), batch):
        if cancel:
            cancel.check()
        indices = ids[start:start+batch]-1
        values = velocities[:, indices, :]
        spectrum = rfft(values, n=length, axis=0)
        power += np.sum(spectrum.real**2 + spectrum.imag**2, axis=(1, 2))
        del spectrum
        if continuous:
            xyz = calc.coords_angstrom[:, indices, :] - calc.coords_angstrom[0, indices, :]
            square_sum += np.sum(xyz**2, axis=(1, 2))
            transform = rfft(xyz, n=length, axis=0)
            position_power += np.sum(transform.real**2 + transform.imag**2, axis=(1, 2))
            del transform
        if progress:
            progress(min(1., (start+batch)/len(ids)))
    origins = np.arange(n, 0, -1)
    vacf = irfft(power, n=length)[:n] / (origins * len(ids))
    from scipy.integrate import cumulative_trapezoid
    lags = np.arange(n) * dt[0]
    # In 3D, the trace of the self-diffusion tensor divided by 3.
    running = cumulative_trapezoid(vacf, x=lags, initial=0.) / 3
    result = {"ids": ids, "lag_ps": lags, "origins": origins, "values": vacf, "running_gk": running}
    if continuous:
        # Sum both endpoints of each squared displacement, then subtract the cross term.
        prefix = np.r_[0., np.cumsum(square_sum)]
        endpoints = prefix[n - np.arange(n)] + (prefix[n] - prefix[:n])
        cross = irfft(position_power, n=length)[:n]
        total = endpoints - 2 * cross
        tolerance = (8 * n * np.finfo(float).eps) * prefix[-1]
        if np.any(total < -tolerance):
            raise ValueError("Precisão numérica insuficiente para o MSD por FFT.")
        total[0] = 0.
        result["msd_multi"] = np.maximum(0., total) / (len(ids) * origins)
    return result
