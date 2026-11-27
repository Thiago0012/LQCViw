import pytest

from lqcviw.core import load
from lqcviw.analysis.populations import atomic_charges


def test_mulliken_sum_matches_molecular_charge(corpus):
    calc = load(corpus / "ORCA/basicORCA5.0/water_mp2.out")
    assert sum(atomic_charges(calc, "mulliken").values()) == pytest.approx(
        calc.properties["charge"]["value"], abs=2e-5)


def test_mayer_uses_matching_geometry_and_full_table(tmp_path, corpus):
    from lqcviw.io.orca_bonds import read_mayer
    src = corpus / "ORCA/basicORCA5.0/water_mp2.out"
    calc = load(src)
    assert calc.metadata["mayer_frames"][0] == {"threshold": 0.1, "pairs": [(0, 1, .9549), (0, 2, .9549)]}
    coords = calc.coords_angstrom
    assert not read_mayer(src, calc.atomic_numbers, [coords[0], coords[0]])
    assert not read_mayer(src, calc.atomic_numbers, coords + 0.001)
    truncated = tmp_path / "partial.out"
    truncated.write_text(src.read_text().split("B(  0-O ,  2-H )")[0])
    assert not read_mayer(truncated, calc.atomic_numbers, coords)


def test_bond_inspector_sources_and_scene(tmp_path, corpus, desktop_settings, monkeypatch):
    import os
    if not os.environ.get("DISPLAY"):
        pytest.skip("requer uma janela Qt/VTK")
    from time import monotonic
    from PySide6.QtWidgets import QApplication, QInputDialog
    from PySide6.QtTest import QTest
    from PySide6.QtCore import Qt
    from lqcviw.gui import Window

    app = QApplication.instance() or QApplication([])
    w = Window()
    def wait():
        deadline = monotonic() + 15
        while w.jobs and monotonic() < deadline:
            QTest.qWait(15)
        assert not w.jobs, w.statusBar().currentMessage()

    w.show()
    try:
        w.show_file(corpus / "ORCA/basicORCA5.0/water_mp2.out")
        wait()
        w.populate_context_tools()
        next(a for a in w.context_tools.actions() if "Ligações" in a.text()).trigger()
        panel = w.bond_panel
        assert panel.model.rowCount() == 2 and panel.model.values(0)[3] == .9549
        panel.preview.click()
        assert panel.preview_actor.GetMapper().GetInput().GetNumberOfLines() > 0
        assert w.viewer.scene.molecule.GetNumberOfBonds() == 0
        idx = panel.model.index(1, 0)
        QTest.mouseClick(panel.table.viewport(), Qt.MouseButton.LeftButton, pos=panel.table.visualRect(idx).center())
        assert w.selected == [1, 3]
        panel.export_to(tmp_path / "pares.csv")
        assert "0.9549" in (tmp_path / "pares.csv").read_text()
        panel.preview.click()
        assert w.viewer.scene.molecule.GetNumberOfBonds() == 2
        xyz = tmp_path / "CO2.xyz"
        xyz.write_text("3\nCO2\nO -1.16 0 0\nC 0 0 0\nO 1.16 0 0\n")
        w.show_file(xyz)
        wait()
        w.show_bonds()
        panel = w.bond_panel
        monkeypatch.setattr(QInputDialog, "getInt", lambda *_: (0, True))
        panel.request_valence()
        wait()
        assert panel.preview.isChecked() and panel.model.values(0)[3] == 2.0
        assert w.viewer.scene.molecule.GetBondOrder(0) == 2
        panel.apply_limits({(6, 8): (0.3, 1.0)})
        wait()
        panel.sources.setCurrentIndex(panel.sources.findData("distância"))
        assert panel.model.rowCount() == 0 and w.viewer.scene.molecule.GetNumberOfBonds() == 0
        panel.clear_limits.click()
        wait()
        assert panel.model.rowCount() == 2
    finally:
        w.close()
        app.processEvents()


def test_fchk_explicit_fractional_metal_and_untrusted_tables(corpus, tmp_path):
    from lqcviw.io.fchk_bonds import attach_fchk_connectivity
    from lqcviw.model.records import Calculation

    base = corpus / "FChk/basicGaussian09"
    ring = load(base / "dvb_gopt.fchk")
    assert sum(row[2] == 1.5 for row in ring.bonds) == 4
    metal = load(base / "Mo4OCl4-sp.fchk")
    assert len(metal.bonds) == 5 and sum(v == 2 for _, _, v in metal.bonds) == 1
    assert all(metal.atomic_numbers[a] == 42 for a, _, _ in metal.bonds)
    source = (base / "water_ccsd.fchk").read_text()
    cut = source.index("RBond ")
    malformed = tmp_path / "table.fchk"
    malformed.write_text(source[:cut] + source[cut:].replace("1.00000000E+00", "2.00000000E+00", 1))
    calc = Calculation("water", "FChk", [8, 1, 1], [[[0, 0, 0], [1, 0, 0], [0, 1, 0]]])
    attach_fchk_connectivity(calc, malformed)
    assert calc.bonds is None and "recíprocas" in calc.metadata["bond_table_issue"]
