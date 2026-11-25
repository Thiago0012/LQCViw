import numpy as np

from lqcviw.analysis.dynamics import mean_square_displacement


def test_displacement_in_square_angstrom():
    positions = np.array([[[0, 0, 0], [0, 0, 0]], [[1, 0, 0], [0, 2, 0]]])
    np.testing.assert_allclose(mean_square_displacement(positions), [0, 2.5])
