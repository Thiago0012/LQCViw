import pytest

from lqcviw.model.records import Calculation


def test_records_are_stable_and_absence_is_preserved(water):
    assert water.atom_ids.tolist() == [1, 2, 3]
    assert water.properties == {}
    with pytest.raises(ValueError):
        water.coords_angstrom[0, 0, 1] = 5
    with pytest.raises(ValueError):
        Calculation("test", "XYZ", [1.5], [[[0, 0, 0]]])
