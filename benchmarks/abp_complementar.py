"""Fit MMFF94 pair limits and evaluate on disjoint identities and both held-out CCD sets.
Pass the locked RDKit Code/ForceField/MMFF/test_data/MMFF94_hypervalent.sdf.
"""

from collections import defaultdict
from pathlib import Path
import sys
from hashlib import sha256
from rdkit import Chem
from abp_calibracao import records
import numpy as np
from abp_metais import ROOT, molecules
from lqcviw.model.abp import radius_prior, RADIUS_SCALE


def measurements(folder):
    if folder.is_file():
        entries = (
            (None, Chem.MolToSmiles(m), z, coords, bonds)
            for m, z, coords, bonds in records(folder)
        )
    else:
        entries = molecules(folder)
    for _, name, z, coords, bonds in entries:
        i, j = np.triu_indices(len(z), 1)
        lengths = np.linalg.norm(coords[i] - coords[j], axis=1)
        yield (
            name,
            [
                (tuple(sorted((int(z[a]), int(z[b])))), d, (a, b) in bonds)
                for a, b, d in zip(i, j, lengths)
            ],
        )


def evaluate():
    held = {
        name: rows
        for folder in (ROOT, ROOT / "external")
        for name, rows in measurements(folder)
    }
    seen = set(held)
    groups = defaultdict(lambda: [[], [], set()])
    for name, rows in measurements(Path(sys.argv[1])):
        if name in seen:
            continue
        seen.add(name)
        if sha256(name.encode()).digest()[0] < 64:
            held[name] = rows
            continue
        for pair, d, bonded in rows:
            positives, negatives, names = groups[pair]
            if bonded:
                names.add(name)
            (positives if bonded else negatives).append(d)
    ref, scale = radius_prior()
    for pair, (pos, neg, molecules_fit) in sorted(groups.items()):
        if len(molecules_fit) < 3 or not neg:
            continue
        lower, upper = max(pos), min(neg)
        if not lower < upper <= 1.5 * lower:
            continue
        test = [
            (d, bonded)
            for rows in held.values()
            for key, d, bonded in rows
            if key == pair
        ]
        npos = sum(b for d, b in test)
        if not npos or npos == len(test):
            continue

        def errors(limit):
            return (
                sum(d <= limit and not b for d, b in test),
                sum(d > limit and b for d, b in test),
            )

        print(
            pair,
            (round(lower, 6), round(upper, 6), len(pos), len(molecules_fit)),
            "controle +/-",
            npos,
            len(test) - npos,
            "erros FP/FN",
            errors(ref[pair] + RADIUS_SCALE * scale[pair]),
            errors((lower + upper) / 2),
        )


if __name__ == "__main__":
    evaluate()
