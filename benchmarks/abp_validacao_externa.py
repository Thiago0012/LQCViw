"""Blind the current ABP to the CCD graph, then identify its pair-level errors."""
from collections import Counter
from pathlib import Path

from lqcviw.io.registry import load
from lqcviw.model.abp import perceive
from lqcviw.io.xyz import ELEMENTS

ROOT = Path(__file__).parent / "data/ccd/pos_dev11"


def evaluate(path, method):
    explicit = load(path)
    reference = {tuple(sorted(edge[:2])) for edge in explicit.bonds}
    # Only atomic numbers and Cartesian coordinates enter perception.
    from lqcviw.model.records import Calculation
    blinded = Calculation(str(path), "XYZ", explicit.atomic_numbers, explicit.coords_angstrom)
    result = perceive(blinded, 0, mode=method)
    assert result.method != "explicit"
    found = {tuple(sorted(edge[:2])) for edge in result.pairs}
    counts = Counter(TP=len(found & reference), FP=len(found-reference), FN=len(reference-found))
    errors = Counter()
    for kind, pairs in (("FP",found-reference), ("FN",reference-found)):
        for a,b in pairs:
            elements = sorted(ELEMENTS[explicit.atomic_numbers[i]] for i in (a,b))
            errors[kind,"–".join(elements)] += 1
    return counts,errors


if __name__ == "__main__":
    for method in ("legacy","auto"):
        total, groups = Counter(), Counter()
        for path in sorted(ROOT.glob("*_ideal.sdf")):
            counts,errors = evaluate(path,method)
            total.update(counts)
            groups.update(errors)
            print(method, path.stem, dict(counts), dict(errors))
        print(method, "total", dict(total), dict(groups))
