import numpy as np
import pytest

from lqcviw.analysis.spectra import gaussian_spectrum


def test_two_transition_integral_and_fwhm():
    grid = np.linspace(-50, 50, 10001)
    profile = gaussian_spectrum(grid, [0], [1], 4)
    assert profile[5200] == pytest.approx(profile[5000] / 2)
    mixture = gaussian_spectrum(grid, [-10, 10], [1, 2], 4)
    assert np.sum((mixture[1:] + mixture[:-1]) * np.diff(grid) / 2) == pytest.approx(3)


@pytest.mark.parametrize(("kind", "file", "property_name"), [
    ("UV-vis", "dvb_td.out", "etoscs"), ("Raman", "dvb_raman.out", "vibramans")])
def test_profile_matches_program_printed_weights(corpus, kind, file, property_name):
    import re
    from lqcviw.io.registry import load
    from lqcviw.analysis.spectra import calculated_profile

    path = corpus / "Gaussian/basicGaussian09" / file
    raw = path.read_text()
    if kind == "UV-vis":
        expected = [float(x) for x in re.findall(r"Excited State\s+\d+:.*?\bf=([\d.]+)", raw)]
    else:
        expected = [float(x) for line in re.findall(r"Raman Activ\s+--([^\n]+)", raw) for x in line.split()]
    calc = load(path)
    assert expected
    np.testing.assert_allclose(calc.properties[property_name]["value"], expected, rtol=0, atol=1e-5)
    x, y, _, _ = calculated_profile(calc, kind)
    assert np.sum(np.diff(x) * (y[1:] + y[:-1]) / 2) == pytest.approx(sum(expected), rel=1e-4)
