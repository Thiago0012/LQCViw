import numpy as np
import pytest

from lqcviw.core import load
from lqcviw.analysis.crystals import plane_spacing


def test_poscar_direct_and_spacing(tmp_path):
    path = tmp_path / "POSCAR"
    path.write_text("skew\n2\n1 0 0\n0.5 1 0\n0 0 2\nSi\n1\nDirect\n0 0.5 0.5\n")
    calc = load(path)
    np.testing.assert_allclose(calc.coords_angstrom[0, 0], [0.5, 1, 2])
    assert plane_spacing(calc.metadata["cell_angstrom"], [0, 0, 1]) == pytest.approx(4)
