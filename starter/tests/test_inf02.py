import pytest

from lqcviw.model.records import Calculation


def test_records_are_stable_and_absence_is_preserved(water):
    assert water.atom_ids.tolist() == [1, 2, 3]
    assert water.properties == {}
    with pytest.raises(ValueError):
        water.coords_angstrom[0, 0, 1] = 5
    with pytest.raises(ValueError):
        Calculation("test", "XYZ", [1.5], [[[0, 0, 0]]])


def test_large_xyz_uses_readonly_backing(tmp_path, monkeypatch):
    import numpy as np
    from lqcviw.io import xyz

    monkeypatch.setattr(xyz, "DISK_BACKED_BYTES", 1)
    path = tmp_path / "frames.xyz"
    path.write_text("1\na\nH 1 2 3\n1\nb\nH 4 5 6\n")
    calc = xyz.read_xyz(path)
    path.unlink()
    assert isinstance(calc.coords_angstrom, np.memmap)
    np.testing.assert_array_equal(calc.coords_angstrom[:, 0, 2], [3, 6])
    assert not calc.coords_angstrom.flags.writeable
