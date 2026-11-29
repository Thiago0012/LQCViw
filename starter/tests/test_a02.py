import numpy as np
import pytest

from lqcviw.analysis.topology import nci_samples
from lqcviw.io.wavefunction import ScalarGrid, BOHR_ANGSTROM


def test_oblique_quadratic_density():
    axes = np.array([[1., 0.2, 0], [0, 1, 0.1], [0, 0, 1.]])
    coords = np.moveaxis(np.indices((7, 7, 7)), 0, -1) @ axes
    rho = 1 + (coords ** 2).sum(axis=-1)
    grid = ScalarGrid(np.zeros(3), axes * BOHR_ANGSTROM, rho, ("", ""))
    signed, gradient = nci_samples(grid)
    inner = coords[2:-2, 2:-2, 2:-2].reshape(-1, 3)
    np.testing.assert_allclose(signed, 1 + (inner ** 2).sum(axis=1))
    np.testing.assert_allclose(gradient, np.linalg.norm(inner, axis=1) / ((3*np.pi**2)**(1/3)*signed**(4/3)))


def test_critic2_public_water_report_in_molecular_coordinates(corpus):
    from pathlib import Path
    import json
    from lqcviw.io.wavefunction import read_molden_calculation
    from lqcviw.integrations.critic2 import critical_points

    source = corpus.parent / "test/io/data/molden5.7_water_mp2.molden"
    calc = read_molden_calculation(source)
    raw = json.loads((Path(__file__).parent / "fixtures/critic2/agua-cpreport.json").read_text())
    rows = critical_points(raw, calc)
    nuclear = [row for row in rows if row[2] == -3]
    np.testing.assert_allclose([row[3:6] for row in nuclear], calc.coords_angstrom[0], atol=2e-5)
    assert sum(row[2] == -1 for row in rows) == 2
    assert any(row[6] < 0 for row in rows)  # Preserve the interpolation artifact for inspection.
    raw["structure"]["molecule_centering_vector"][0] += 2
    with pytest.raises(ValueError, match="coordenadas"):
        critical_points(raw, calc)


def test_local_critic2_to_scene_and_csv(corpus, tmp_path, desktop_settings, monkeypatch):
    from pathlib import Path
    import csv
    import os
    import shutil
    from time import monotonic
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
    from lqcviw.analysis.electronic import molden_density
    from lqcviw.gui import Window

    binary = os.environ.get("LQCVIW_TEST_CRITIC2") or shutil.which("critic2")
    if not binary:
        pytest.skip("Requer o executável opcional Critic2.")
    rho = tmp_path / "density.cube"
    molden_density(corpus.parent / "test/io/data/molden5.7_water_mp2.molden", rho, 72)
    app = QApplication.instance() or QApplication([])
    window = Window()
    window.show()

    def wait():
        deadline = monotonic() + 45
        while window.jobs and monotonic() < deadline:
            QTest.qWait(15)
        assert not window.jobs

    try:
        window.show_file(rho)
        wait()
        assert window.critic2_action.isEnabled()
        monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_: (str(binary), ""))
        monkeypatch.setattr(QMessageBox, "question", lambda *_: QMessageBox.StandardButton.Yes)
        window.critic2_action.trigger()
        wait()
        panel = window.critical_points_panel
        assert panel is not None, window.statusBar().currentMessage()
        idx = next(i for i, row in enumerate(panel.result["rows"]) if row[2] == -1)
        panel.table.selectRow(idx)
        assert len(panel.markers) == 2
        dest = tmp_path / "points.csv"
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(dest), ""))
        panel.save()
        with dest.open() as stream:
            rows = list(csv.DictReader(stream))
        assert sum(r["assinatura"] == "-1" for r in rows) == 2
        assert float(rows[idx]["rho_e_bohr3"]) == pytest.approx(panel.result["rows"][idx][6])
        window.results.remove_result(window.results.indexOf(panel))
        assert not panel.markers
    finally:
        window.close()
        app.processEvents()
