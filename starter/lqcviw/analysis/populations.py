"""Read population schemes reported by a computational engine."""

def atomic_charges(calculation, scheme):
    values = calculation.properties.get("atomcharges", {}).get("value", {})
    if scheme not in values:
        raise ValueError(f"esquema de cargas indisponível: {scheme}")
    if len(values[scheme]) != len(calculation.atom_ids):
        raise ValueError("cargas não correspondem à geometria")
    return dict(zip(map(int, calculation.atom_ids), values[scheme]))


def molden_bond_indices(path, calculation, frame, *, cancel=None):
    """Closed-shell Mayer and Wiberg (symmetric Löwdin AO basis), for a matched geometry."""
    from pathlib import Path
    import numpy as np
    import pyscf
    from pyscf.tools import molden

    mol, _, coeff, occupations, _, _ = molden.load(str(path), verbose=0)
    if (not np.array_equal(mol.atom_charges(), calculation.atomic_numbers)
            or not np.allclose(mol.atom_coords(unit="Angstrom"), calculation.coords_angstrom[frame],
                               rtol=0, atol=1e-5)):
        raise ValueError("A geometria e a ordem atômica do Molden devem corresponder ao quadro aberto (10⁻⁵ Å).")
    if isinstance(coeff, tuple) or mol.has_ecp() or mol.nao_nr() > 600:
        raise ValueError("Índices Molden requerem base de todos os elétrons, até 600 AOs e um canal restrito.")
    occ = np.asarray(occupations)
    if not np.all((occ == 0) | (occ == 2)) or not np.any(occ == 2):
        raise ValueError("Índices Molden requerem ocupações restritas explícitas 0 ou 2.")
    if cancel:
        cancel.check()
    occupied = coeff[:, occ == 2]
    overlap = mol.intor_symmetric("int1e_ovlp")
    gram = occupied.T @ overlap @ occupied
    if not np.allclose(gram, np.eye(gram.shape[0]), atol=1e-4, rtol=0):
        raise ValueError("Orbitais ocupados incompatíveis com a normalização da base.")
    eig, vec = np.linalg.eigh(overlap)
    if eig[0] <= np.finfo(float).eps * len(eig) * eig[-1]:
        raise ValueError("Base linearmente dependente.")
    root = (vec * np.sqrt(eig)) @ vec.T
    density = 2 * occupied @ occupied.T
    ps = density @ overlap
    orth = root @ density @ root
    if cancel:
        cancel.check()
    slices = mol.aoslice_by_atom()[:, 2:]
    mayer, wiberg, mulliken = [], [], []
    for a, (start, stop) in enumerate(slices):
        if cancel:
            cancel.check()
        left = slice(start, stop)
        for b in range(a + 1, len(slices)):
            right = slice(*slices[b])
            mulliken.append((a, b, 2 * float(np.sum(density[left,right] * overlap[left,right]))))
            mayer.append((a, b, float(np.einsum("ij,ji->", ps[left,right], ps[right,left]))))
            wiberg.append((a, b, float(np.sum(orth[left,right] ** 2))))
    return {"source": str(Path(path).resolve()), "engine": f"PySCF {pyscf.__version__}",
            "frame": frame, "mayer_matrix": mayer, "wiberg_lowdin": wiberg,
            "overlap_population": mulliken,
            "electrons": int(occ.sum()), "trace_PS": float(np.trace(ps))}
