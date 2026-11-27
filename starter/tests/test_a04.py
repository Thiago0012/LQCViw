import numpy as np
import pytest

from lqcviw.core import load
from lqcviw.analysis.crystals import plane_spacing


def test_poscar_direct_and_spacing(tmp_path):
    path = tmp_path / "POSCAR"
    path.write_text("skew\n2\n1 0 0\n0.5 1 0\n0 0 2\nSi\n1\nDirect\n0 0.5 0.5\n")
    calc = load(path)
    np.testing.assert_allclose(calc.coords_angstrom[0, 0], [0.5, 1, 2])
    assert plane_spacing(calc.metadata["cell_angstrom"], [0, 0, 1]) == pytest.approx(4)


def test_cif_symmetry_expansion(tmp_path):
    path = tmp_path / "cell.cif"
    path.write_text("""data_test
_cell_length_a 4
_cell_length_b 4
_cell_length_c 4
_cell_angle_alpha 90
_cell_angle_beta 90
_cell_angle_gamma 90
_space_group_IT_number 2
loop_
_space_group_symop_operation_xyz
'x,y,z'
'-x,-y,-z'
loop_
_atom_site_label
_atom_site_type_symbol
_atom_site_fract_x
_atom_site_fract_y
_atom_site_fract_z
Si1 Si 0.25 0.25 0.25
""")
    calc = load(path)
    assert calc.metadata["space_group_number"] == 2
    np.testing.assert_allclose(calc.coords_angstrom[0], [[1, 1, 1], [3, 3, 3]])


def test_sections_in_triclinic_cell_and_friedel_pair():
    from lqcviw.analysis.crystals import miller_section

    cell = np.array([[2., 0, 0], [.5, 3., 0], [.3, .4, 4.]])
    for hkl in ([1, 0, 0], [-1, 0, 0], [2, -1, 3]):
        d, level, xyz = miller_section(cell, hkl)
        fractional = np.linalg.solve(cell.T, xyz.T).T
        assert len(xyz) >= 3
        np.testing.assert_allclose(fractional @ hkl, level, atol=1e-12)
        assert np.all(fractional >= -1e-12) and np.all(fractional <= 1 + 1e-12)
        assert d == pytest.approx(plane_spacing(cell, -np.array(hkl)))
    with pytest.raises(ValueError):
        miller_section(cell, [0, 0, 0])


def test_periodic_analysis_from_document_to_export(tmp_path, desktop_settings, monkeypatch):
    import csv
    import os
    from time import monotonic
    if not os.environ.get("DISPLAY"):
        pytest.skip("requer uma janela Qt/VTK")
    from PySide6.QtWidgets import QApplication, QPushButton, QFileDialog
    from PySide6.QtTest import QTest
    from lqcviw.gui import Window
    from lqcviw.ui.appearance import apply_preset

    source = tmp_path / "cristal.extxyz"
    source.write_text("".join(f'3\nLattice="{a} 0 0 0 {a} 0 0 0 {a}" Properties=species:S:1:pos:R:3 pbc="T T T"\nC 0.2 0 0\nC 1 0 0\nO 0 0.4 0\n' for a in (8, 10)))
    app = QApplication.instance() or QApplication([])
    window = Window()
    def wait():
        end = monotonic() + 15
        while window.jobs and monotonic() < end:
            QTest.qWait(15)
        assert not window.jobs, window.statusBar().currentMessage()

    window.show()
    try:
        window.show_file(source)
        wait()
        window.populate_context_tools()
        next(a for a in window.context_tools.actions() if "Cristalografia" in a.text()).trigger()
        panel = window.crystal_panel
        assert "5.773503" in panel.distance.text()
        apply_preset(window, "Estrutura analítica")
        assert window.viewer.scene.lighting == "Estúdio"
        window.go_frame(0)
        wait()
        assert "4.618802" in panel.distance.text()
        assert window.viewer.scene.cell_actor.GetMapper().GetInput().GetNumberOfLines() == 12
        assert window.viewer.scene.plane_actor.GetMapper().GetInput().GetNumberOfPolys() == 1
        panel.radius.setValue(2)
        panel.bins.setValue(2)
        panel.findChild(QPushButton).click()
        wait()
        rdf = window.results.currentWidget()
        assert rdf.frames == 2
        assert rdf.values[0] == pytest.approx((512 + 1000) / 2 / (4*np.pi/3) / 2)
        dest = tmp_path / "rdf.csv"
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(dest), ""))
        rdf.findChild(QPushButton).click()
        with dest.open() as stream:
            rows = list(csv.DictReader(stream))
        assert rows[0]["elemento_B"] == "O" and float(rows[0]["g_AB"]) == rdf.values[0]
        for box in panel.indices:
            box.setValue(0)
        assert window.viewer.scene.plane_actor is None
        window.show_file(__import__("pathlib").Path(__file__).parents[1] / "examples/water.xyz")
        wait()
        window.populate_context_tools()
        assert not any("Cristalografia" in a.text() for a in window.context_tools.actions())
        assert window.crystal_panel is None and window.viewer.scene.cell_actor is None
    finally:
        window.close()
        app.processEvents()
