import numpy as np

from lqcviw.analysis.thermo import relative_eh


def test_reference_offset_invariant():
    np.testing.assert_allclose(relative_eh([-3., -2.99], 1), [-6.27509474063, 0])
