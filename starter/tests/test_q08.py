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


def test_gaussian_ecd_signed_strengths_to_graph_and_csv(corpus, tmp_path, desktop_settings, monkeypatch):
    import csv
    import re
    from time import monotonic, sleep
    from PySide6.QtWidgets import QApplication, QFileDialog, QInputDialog
    from lqcviw.gui import Window

    source = corpus / "Gaussian/basicGaussian09/dvb_td.out"
    raw = source.read_text()
    lines = raw.split("R(length)\n",1)[1].splitlines()
    reference = []
    for line in lines:
        if not re.fullmatch(r"\s*\d+\s+(?:[-\d.]+\s+){3}[-\d.]+\s*", line):
            break
        reference.append(float(line.split()[-1]))
    assert min(reference) < 0 < max(reference)
    app = QApplication.instance() or QApplication([])
    w = Window()
    w.show()
    try:
        w.show_file(source)
        end = monotonic() + 40
        while w.jobs and monotonic() < end:
            app.processEvents()
            sleep(.01)
        assert w.calculation and not w.jobs, w.statusBar().currentMessage()
        np.testing.assert_allclose(w.calculation.properties["etrotats"]["value"], reference)
        w.populate_context_tools()
        action = next(a for a in w.context_tools.actions() if a.text() == "Espectro ECD")
        action.trigger()
        plot = w.results.currentWidget()
        monkeypatch.setattr(QInputDialog, "getDouble", lambda *_: (900., True))
        next(a for a in plot.getViewBox().menu.actions() if "FWHM" in a.text()).trigger()
        x,y = plot.profile.getData()
        assert y.min() < 0 < y.max()
        assert np.sum((y[1:] + y[:-1]) * np.diff(x)/2) == pytest.approx(sum(reference), rel=1e-6)
        file = tmp_path/"ecd.csv"
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(file),""))
        next(a for a in plot.getViewBox().menu.actions() if "perfil calculado" in a.text()).trigger()
        with file.open() as stream:
            rows = list(csv.DictReader(stream))
        np.testing.assert_allclose([float(r[plot.unit]) for r in rows], y)
        assert "R(length)" in rows[0]["origem"] and float(rows[0]["FWHM_cm^-1"]) == 900
    finally:
        w.close()
        app.processEvents()
