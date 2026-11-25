import numpy as np

from lqcviw.analysis.reaction import cartesian_path


def test_path_preserves_direction_order():
    coordinates = np.zeros((3, 1, 3))
    coordinates[:, 0, 0] = [0, 2, -1]
    np.testing.assert_array_equal(cartesian_path(coordinates), [0, 2, 5])


def test_gaussian_scan_profile(corpus):
    from cclib.parser.utils import convertor
    from lqcviw.io.registry import load

    calc = load(corpus / "Gaussian/basicGaussian09/dvb_scan.log")
    profile = calc.properties["scanenergies"]
    assert profile["unit"] == "eV"
    energies = convertor(np.array(profile["value"]), "eV", "hartree")
    assert len(energies) == 13
    np.testing.assert_allclose(energies[[0, -1]], [-382.30827, -382.30826], atol=1e-6, rtol=0)
    assert len(calc.properties["scanparm"]["value"][0]) == len(energies)
