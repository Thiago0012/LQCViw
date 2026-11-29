"""Compare rendered direct bonds to wwPDB CCD annotations; coordinates only as input."""
from collections import Counter
from pathlib import Path

from lqcviw.io.registry import load
from lqcviw.model.abp import adaptive_pairs, bridged_centers
from lqcviw.model.connectivity import infer_legacy_bonds


def compare(folder):
    scores = {method: Counter() for method in ("legado", "dev9", "contexto")}
    for path in sorted(folder.glob("*_ideal.sdf")):
        calc = load(path)
        numbers, points = calc.atomic_numbers, calc.coords_angstrom[0]
        reference = {tuple(sorted(row[:2])) for row in calc.bonds}
        old = adaptive_pairs(numbers, points, include_prior=True).connected()
        new, unresolved = bridged_centers(numbers, old)
        for name, pairs in (("legado", infer_legacy_bonds(numbers, points)), ("dev9", old), ("contexto", new)):
            edges = set(map(tuple, pairs))
            scores[name].update(structures=1, TP=len(edges & reference), FP=len(edges - reference),
                                FN=len(reference - edges))
        scores["contexto"].update(unresolved=len(unresolved),
                                  unresolved_in_reference=sum((a, b) in reference for a, b, _ in unresolved))
    return scores


if __name__ == "__main__":
    root = Path(__file__).parent / "data/ccd"
    for folder in (root, root / "external", root / "calibration"):
        for method, score in compare(folder).items():
            print(folder.name, method, dict(score))
