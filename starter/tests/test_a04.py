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


def test_supercell_dialog_exports_and_reopens_oblique_frame(tmp_path, desktop_settings, monkeypatch):
    import os
    from time import monotonic
    from PySide6.QtCore import QTimer
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QDialogButtonBox, QFileDialog, QSpinBox
    from lqcviw.gui import Window
    from lqcviw.analysis.crystals import export_supercell

    if not os.environ.get("DISPLAY"):
        pytest.skip("requer Qt/VTK")
    cell = np.array([[4.5, 0, 0], [1.2, 4.8, 0], [.4, .8, 5.4]])
    matrix = np.array([[2,1,0],[0,1,0],[0,0,1]])
    xyz = tmp_path / "traj.extxyz"
    xyz.write_text("".join(
        '2\nLattice="' + " ".join(str(x) for x in (cell * scale).ravel()) +
        '" Properties=species:S:1:pos:R:3 pbc="T T T"\nSi 0.00 0.00 0.00\nO 1.50 1.00 1.00\n'
        for scale in (1., 1.5)))
    original = xyz.read_bytes()
    app = QApplication.instance() or QApplication([])
    w = Window()
    def wait():
        end = monotonic() + 20
        while w.jobs and monotonic() < end:
            QTest.qWait(15)
        assert not w.jobs, w.statusBar().currentMessage()
    try:
        w.show()
        w.show_file(xyz)
        wait()
        w.go_frame(0)
        wait()
        for ext in ("vasp","cif"):
            out = tmp_path / ("supercell."+ext)
            w.show_crystal()
            panel = w.crystal_panel
            monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(out), ""))
            def accept():
                dlg = app.activeModalWidget()
                for spin, value in zip(dlg.findChildren(QSpinBox), matrix.ravel(), strict=True):
                    spin.setValue(int(value))
                buttons = dlg.findChild(QDialogButtonBox)
                buttons.button(QDialogButtonBox.StandardButton.Save).click()
            QTimer.singleShot(80, accept)
            panel.supercell_button.click()
            wait()
            assert w.calculation.source == str(out), w.statusBar().currentMessage()
            result = w.calculation
            assert len(result.atom_ids) == 4
            actual = np.asarray(result.metadata["cell_angstrom"])
            # CIF represents a,b,c and angles; its Cartesian basis may rotate.
            new_cell = matrix @ cell
            np.testing.assert_allclose(actual @ actual.T, new_cell @ new_cell.T, atol=1e-8)
            assert list(result.atomic_numbers) == [14,14,8,8]
            from ase import Atoms
            primitive = Atoms(numbers=[14,8], positions=[[0,0,0],[1.5,1.,1.]], cell=cell, pbc=True)
            assert Atoms(numbers=result.atomic_numbers, positions=result.coords_angstrom[0],
                         cell=actual,pbc=True).get_distance(0,2,mic=True) == pytest.approx(primitive.get_distance(0,1,mic=True))
            assert w.viewer.scene.molecule.GetNumberOfAtoms() == 4
            w.show_file(xyz)
            wait()
            w.go_frame(0)
            wait()
        with pytest.raises(ValueError, match="origem"):
            export_supercell(w.calculation, 0, matrix, xyz)
        with pytest.raises(ValueError, match="determinante"):
            export_supercell(w.calculation, 0, np.zeros((3,3),int), tmp_path/"empty.cif")
        assert xyz.read_bytes() == original and not (tmp_path/"empty.cif").exists()
    finally:
        w.close()
        app.processEvents()


def test_triclinic_rdf_with_boundary_crossing_and_skewed_equivalent_basis():
    from lqcviw.analysis.dynamics import pair_rdf, rdf_radius_limit
    from lqcviw.model.records import Calculation
    from itertools import product
    cell = np.array([[4.,0.,0.],[1.6,4.3,0.],[-1.2,.9,5.]])
    xyz = np.array([[.01,.01,.94],[.97,.04,.05],[.10,.18,.98],[.56,.33,.33]]) @ cell
    z = np.array([6,6,8,8])
    radius = 1.7
    images = np.array(list(product(range(-2,3),repeat=3))) @ cell
    ds = [np.linalg.norm(xyz[i]-xyz[j]+images, axis=1).min() for i in (0,1) for j in (2,3)]
    edges = np.linspace(0,radius,6)
    counts = np.histogram(ds,bins=edges)[0]
    assert counts.sum() == 2
    expected = counts * np.linalg.det(cell) / (4 * (4*np.pi/3) * np.diff(edges**3))
    for transform in (np.eye(3), np.array([[1,0,0],[3,1,0],[0,0,1]])):
        equivalent = transform @ cell
        c = Calculation("test", "EXTXYZ",z,[xyz],metadata={"pbc":[True]*3,"cell_angstrom":equivalent})
        _, values = pair_rdf(c,6,8,radius,bins=5)
        np.testing.assert_allclose(values,expected)
        assert rdf_radius_limit(equivalent) == pytest.approx(2.0)
        with pytest.raises(ValueError,match="translação"):
            pair_rdf(c,6,8,2.01,bins=5)
