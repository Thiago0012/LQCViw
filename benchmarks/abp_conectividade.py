"""Compare distance-only predictions against held-out 3D connection tables."""
import argparse
from collections import Counter
from pathlib import Path

import numpy as np
from rdkit import Chem
from abp_calibracao import records, fit, fit_radius_scale
from lqcviw.io.registry import load
from lqcviw.model.abp import PAIR_EVIDENCE, adaptive_pairs, RADIUS_SCALE
from lqcviw.model.connectivity import infer_legacy_bonds

HOLDOUT = {
    "CDK2": "Contrib/Fastcluster/testdata/cdk2.sdf",
    "não tetraédricos": "Code/GraphMol/test_data/nontetrahedral_3d.sdf",
}


def compare(cases):
    scores = {name: Counter() for name in ("ABP-G1", "ABP-G1 + extrapolação", "legado")}
    for z, xyz, reference in cases:
        predictions = {"ABP-G1": adaptive_pairs(z, xyz).connected(), "ABP-G1 + extrapolação": adaptive_pairs(z, xyz, include_prior=True).connected(),
                       "legado": infer_legacy_bonds(z, xyz)}
        for name, bonds in predictions.items():
            pairs = {tuple(row) for row in bonds}
            scores[name].update(structures=1, TP=len(pairs & reference), FP=len(pairs - reference),
                                FN=len(reference - pairs))
    for name, totals in scores.items():
        tp, fp, fn = (totals[k] for k in ("TP", "FP", "FN"))
        p = tp / (tp + fp) if tp + fp else None
        r = tp / (tp + fn) if tp + fn else None
        print(name, dict(totals), "precisão", p, "revocação", r)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rdkit", type=Path)
    parser.add_argument("fchk", type=Path)
    args = parser.parse_args()
    table, training = fit(args.rdkit)
    assert table == PAIR_EVIDENCE, "calibração difere da revisão fixada"
    assert np.isclose(fit_radius_scale(args.rdkit)[0], RADIUS_SCALE, rtol=0, atol=1e-8)
    for title, name in HOLDOUT.items():
        seen = set(training)
        cases = []
        for mol, z, xyz, bonds in records(args.rdkit / name):
            identity = Chem.MolToSmiles(mol, canonical=True)
            if identity not in seen:
                cases.append((z, xyz, bonds))
                seen.add(identity)
        print(title)
        compare(cases)
    from ase.build import molecule
    from ase.collections import s22
    for label, names in {
        "ASE G2 · radicais e diatômicas": ("CH3", "CH2_s3B1d", "O2", "H2", "BeH"),
        "ASE G2 · inorgânicos e hipervalentes": ("AlF3", "AlCl3", "NaCl", "ClF3", "SiH4"),
    }.items():
        print(label)
        cases = []
        for name in names:
            atoms = molecule(name)
            # Published star/diatomic chemical formula, center first in these entries.
            cases.append((atoms.numbers, atoms.positions, {(0, i) for i in range(1, len(atoms))}))
        compare(cases)
    print("ASE S22 · covalência intramolecular em dímeros")
    cases = []
    for name in ("Water_dimer", "Ammonia_dimer", "Methane_dimer"):
        atoms = s22[name]
        half = len(atoms) // 2
        reference = {(i, j) for i in (0, half) for j in range(i+1, i+half)}
        cases.append((atoms.numbers, atoms.positions, reference))
    compare(cases)
    for label, entries in {
        "wwPDB CCD · centros metálicos": ["HEM", "HEC", "B12", "CNC", "FES", "SF4"],
        "wwPDB CCD · cofatores e peptídeo": ["ATP", "NAD", "FAD", "GSH", "SAM", "PLP"],
    }.items():
        cases = []
        for entry in entries:
            source = Path(__file__).parent / "data/ccd" / f"{entry}_ideal.sdf"
            calc = load(source)
            cases.append((calc.atomic_numbers, calc.coords_angstrom[0], {tuple(sorted(row[:2])) for row in calc.bonds}))
        print(label)
        compare(cases)
    for name in ("water_ccsd.fchk", "dvb_gopt.fchk", "Mo4OCl4-sp.fchk"):
        calc = load(args.fchk / name)
        reference = {tuple(row[:2]) for row in calc.bonds}
        print(name)
        compare([(calc.atomic_numbers, calc.coords_angstrom[0], reference)])


if __name__ == "__main__":
    main()
