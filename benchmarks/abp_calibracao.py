"""Reproduce pair-specific geometric limits from pinned 3D connection tables."""
import argparse
from collections import defaultdict
from pathlib import Path
from hashlib import sha256

import numpy as np
from rdkit import Chem

TRAIN = ("External/pubchem_shape/test_data/bulk.pubchem.sdf",
         "Code/GraphMol/ForceFieldHelpers/MMFF/test_data/bulk.sdf")


def records(path):
    for molecule in Chem.SDMolSupplier(str(path), sanitize=False, removeHs=False):
        if molecule is None or not molecule.GetConformer().Is3D():
            continue
        numbers = np.array([atom.GetAtomicNum() for atom in molecule.GetAtoms()])
        if not (numbers > 0).all():
            continue
        bonds = {tuple(sorted((b.GetBeginAtomIdx(), b.GetEndAtomIdx()))) for b in molecule.GetBonds()}
        positions = molecule.GetConformer().GetPositions()
        if not np.isfinite(positions).all() or len(np.unique(positions, axis=0)) != len(numbers):
            continue  # Exact coincident sites cannot calibrate molecular distances.
        yield molecule, numbers, positions, bonds


def fit(root):
    positive, negative, sources = defaultdict(list), defaultdict(list), defaultdict(set)
    seen = set()
    for name in TRAIN:
        for mol, z, xyz, bonds in records(root / name):
            identity = Chem.MolToSmiles(mol, canonical=True)
            if identity in seen:
                continue
            seen.add(identity)
            for i, j in zip(*np.triu_indices(len(z), 1)):
                pair = tuple(sorted((int(z[i]), int(z[j]))))
                distance = float(np.linalg.norm(xyz[i] - xyz[j]))
                if (i, j) in bonds:
                    positive[pair].append(distance)
                    sources[pair].add(identity)
                else:
                    negative[pair].append(distance)
    table = {}
    for pair in sorted(positive):
        if len(sources[pair]) < 3 or not negative[pair]:
            continue
        inner, outer = max(positive[pair]), min(negative[pair])
        if 0 < inner < outer:
            table[pair] = (round(inner, 6), round(outer, 6), len(positive[pair]), len(sources[pair]))
    return table, seen


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("rdkit", type=Path)
    args = cli.parse_args()
    table, ids = fit(args.rdkit)
    print(len(ids), "structures")
    for name in TRAIN:
        print(sha256((args.rdkit / name).read_bytes()).hexdigest(), name)
    for pair, limits in table.items():
        print(f"    {pair}: {limits},")


def fit_radius_scale(root):
    from lqcviw.model.abp import radius_prior
    ref, scale = radius_prior()
    seen = set()
    scores, labels = [], []
    for path in TRAIN:
        for mol, z, xyz, bonds in records(root / path):
            tag = Chem.MolToSmiles(mol, canonical=True)
            if tag in seen:
                continue
            seen.add(tag)
            i, j = np.triu_indices(len(z), 1)
            dist = np.linalg.norm(xyz[i] - xyz[j], axis=1)
            scores.extend((dist - ref[z[i], z[j]]) / scale[z[i], z[j]])
            labels.extend((a, b) in bonds for a, b in zip(i, j))
    # Minimize FN + FP on the fit set. Include equal distances together.
    values, groups = np.unique(scores, return_inverse=True)
    delta = np.bincount(groups, weights=np.where(labels, -1, 1))
    errors = np.count_nonzero(labels) + np.cumsum(delta)
    first = int(np.argmin(errors[:-1]))
    return float((values[first] + values[first + 1]) / 2), int(errors[first])
