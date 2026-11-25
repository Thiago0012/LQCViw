import pytest

from lqcviw.core import load
from lqcviw.analysis.populations import atomic_charges


def test_mulliken_sum_matches_molecular_charge(corpus):
    calc = load(corpus / "ORCA/basicORCA5.0/water_mp2.out")
    assert sum(atomic_charges(calc, "mulliken").values()) == pytest.approx(
        calc.properties["charge"]["value"], abs=2e-5)
