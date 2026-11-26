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


def test_cif_symmetry_expansion(tmp_path):
    path = tmp_path / "cell.cif"
    path.write_text("""data_test
_cell_length_a 4
_cell_length_b 4
_cell_length_c 4
_cell_angle_alpha 90
_cell_angle_beta 90
_cell_angle_gamma 90
_space_group_IT_number 2
loop_
_space_group_symop_operation_xyz
'x,y,z'
'-x,-y,-z'
loop_
_atom_site_label
_atom_site_type_symbol
_atom_site_fract_x
_atom_site_fract_y
_atom_site_fract_z
Si1 Si 0.25 0.25 0.25
""")
    calc = load(path)
    assert calc.metadata["space_group_number"] == 2
    np.testing.assert_allclose(calc.coords_angstrom[0], [[1, 1, 1], [3, 3, 3]])
