import numpy as np

from lqcviw.analysis.dynamics import mean_square_displacement


def test_displacement_in_square_angstrom():
    positions = np.array([[[0, 0, 0], [0, 0, 0]], [[1, 0, 0], [0, 2, 0]]])
    np.testing.assert_allclose(mean_square_displacement(positions), [0, 2.5])


def test_periodic_extended_xyz_partial_rdf(tmp_path):
    import pytest
    from lqcviw.analysis.dynamics import pair_rdf
    from lqcviw.io.registry import load

    file = tmp_path / "periodic.extxyz"
    frame = '3\nLattice="10 0 0 0 10 0 0 0 10" Properties=species:S:1:pos:R:3 pbc="T T T"\nC 0.2 0 0\nC 9.8 0 0\nO 0 0.4 0\n'
    file.write_text(frame * 2)
    calc = load(file)
    assert len(calc.coords_angstrom) == 2
    for a, b in ((6, 6), (6, 8)):
        radii, profile = pair_rdf(calc, a, b, 2, bins=2)
        np.testing.assert_allclose(radii, [.5, 1.5])
        np.testing.assert_allclose(profile, [1000 / (4*np.pi/3), 0])
    with pytest.raises(ValueError, match="menor aresta"):
        pair_rdf(calc, 6, 6, 6)
