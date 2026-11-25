import numpy as np
import pytest

from lqcviw.analysis.spectra import gaussian_spectrum


def test_two_transition_integral_and_fwhm():
    grid = np.linspace(-50, 50, 10001)
    profile = gaussian_spectrum(grid, [0], [1], 4)
    assert profile[5200] == pytest.approx(profile[5000] / 2)
    mixture = gaussian_spectrum(grid, [-10, 10], [1, 2], 4)
    assert np.sum((mixture[1:] + mixture[:-1]) * np.diff(grid) / 2) == pytest.approx(3)
