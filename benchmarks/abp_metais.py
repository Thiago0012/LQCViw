"""Calibração de distâncias entre metal e doador a partir de componentes wwPDB CCD."""
from collections import defaultdict
from pathlib import Path
from hashlib import sha256
import numpy as np
from rdkit import Chem
from abp_calibracao import records

ROOT = Path(__file__).parent / "data/ccd"
METALS = {12, *range(21,31), *range(39,49), *range(72,81)}
DONORS = {6,7,8,9,15,16,17,34,35,53}


def molecules(folder):
    for path in sorted(folder.glob("*_ideal.sdf")):
        for mol,z,xyz,bonds in records(path):
            yield path, Chem.MolToSmiles(mol, canonical=True), z, xyz, bonds


def fit():
    excluded = {key for folder in (ROOT, ROOT/"external") for _,key,*_ in molecules(folder)}
    positive, negative, contributors = defaultdict(list), defaultdict(list), defaultdict(set)
    sources = {}
    for path,key,z,xyz,bonds in molecules(ROOT/"calibration"):
        if key in excluded or not any(v in METALS for v in z):
            continue
        excluded.add(key)
        sources[path.name] = sha256(path.read_bytes()).hexdigest()
        for site in range(len(z)):
            if z[site] not in METALS:
                continue
            for j in range(len(z)):
                if z[j] not in DONORS:
                    continue
                pair = tuple(sorted((int(z[site]), int(z[j]))))
                d = float(np.linalg.norm(xyz[site] - xyz[j]))
                if tuple(sorted((site,j))) in bonds:
                    positive[pair].append(d)
                    contributors[pair].add(key)
                else:
                    negative[pair].append(d)
    table = {}
    for pair, values in sorted(positive.items()):
        if len(contributors[pair]) < 3 or not negative[pair]:
            continue
        lo, hi = max(values), min(negative[pair])
        # Avoid an unconstrained upper bound when the nearest negative is in a distant shell.
        if lo < hi <= 1.5 * lo:
            table[pair] = (round(lo,6),round(hi,6),len(values),len(contributors[pair]))
    return table,sources


if __name__ == "__main__":
    print(fit()[0])
