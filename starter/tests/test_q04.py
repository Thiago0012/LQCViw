import numpy as np

from lqcviw.analysis.reaction import cartesian_path


def test_path_preserves_direction_order():
    coordinates = np.zeros((3, 1, 3))
    coordinates[:, 0, 0] = [0, 2, -1]
    np.testing.assert_array_equal(cartesian_path(coordinates), [0, 2, 5])
