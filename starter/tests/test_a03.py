import numpy as np
import pytest

from lqcviw.analysis.dynamics import mean_square_displacement


def test_displacement_in_square_angstrom():
    positions = np.array([[[0, 0, 0], [0, 0, 0]], [[1, 0, 0], [0, 2, 0]]])
    np.testing.assert_allclose(mean_square_displacement(positions), [0, 2.5])


def test_periodic_extended_xyz_partial_rdf(tmp_path):
    import pytest
    from lqcviw.analysis.dynamics import pair_rdf
    from lqcviw.io.registry import load

    file = tmp_path / "periodic.extxyz"
    frame = '3\nLattice="10 0 0 0 10 0 0 0 10" Properties=species:S:1:pos:R:3 pbc="T T T"\nC 0.2 0 0\nC 9.8 0 0\nO 0 0.4 0\n'
    file.write_text(frame * 2)
    calc = load(file)
    assert len(calc.coords_angstrom) == 2
    for a, b in ((6, 6), (6, 8)):
        radii, profile = pair_rdf(calc, a, b, 2, bins=2)
        np.testing.assert_allclose(radii, [.5, 1.5])
        np.testing.assert_allclose(profile, [1000 / (4*np.pi/3), 0])
    with pytest.raises(ValueError, match="menor aresta"):
        pair_rdf(calc, 6, 6, 6)


def test_triclinic_unwrap_graph_to_frame_atom_and_export(tmp_path, desktop_settings, monkeypatch):
    import csv
    import os
    import pytest
    from time import monotonic
    from PySide6.QtCore import QTimer
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QDialogButtonBox, QFileDialog, QPushButton
    from lqcviw.gui import Window
    from lqcviw.analysis.dynamics import trajectory_displacements

    if not os.environ.get("DISPLAY"):
        pytest.skip("requer a janela Qt/VTK")
    cell = np.array([[4.,0,0],[1.,4.,0],[.5,.3,5.]])
    source = tmp_path/"wrapped.extxyz"
    chunks = []
    for x in (.9,.05,.2):
        moving = np.array([x,.2,.2])@cell
        chunks.append('2\nLattice="'+' '.join(map(str,cell.ravel()))+
                      '" Properties=species:S:1:pos:R:3 pbc="T T T"\n'+
                      'Na '+' '.join(map(str,moving))+'\nCl 2 2 2\n')
    source.write_text(''.join(chunks))
    app = QApplication.instance() or QApplication([])
    w = Window()
    def wait():
        end = monotonic()+20
        while w.jobs and monotonic()<end:
            QTest.qWait(12)
        assert not w.jobs,w.statusBar().currentMessage()
    try:
        w.show()
        w.show_file(source)
        wait()
        w.populate_context_tools()
        action = next(a for a in w.context_tools.actions() if "flutuações" in a.text())
        def accept():
            dlg = app.activeModalWidget()
            dlg.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
        QTimer.singleShot(50, accept)
        action.trigger()
        wait()
        panel = w.results.currentWidget()
        np.testing.assert_allclose(panel.data['msd'],[0,.18,.72],atol=1e-12)
        np.testing.assert_allclose(panel.data['rmsf'],[np.sqrt(.24),0],atol=1e-12)
        panel.click(panel.points,[panel.points.points()[1]])
        wait()
        assert w.frame == 1 and panel.marker.points()[0].pos().x() == 2
        panel.choose.setCurrentText("RMSF por átomo")
        panel.click(panel.points,[panel.points.points()[1]])
        assert w.selected == [2]
        dest = tmp_path/"fluctuation.csv"
        monkeypatch.setattr(QFileDialog,"getSaveFileName",lambda *_:(str(dest),""))
        panel.findChild(QPushButton).click()
        with dest.open() as f:
            rows = list(csv.DictReader(f))
        assert len(rows)==8 and rows[-1]["átomo"]=="2" and rows[-1]["unidade"]=="Å"
        c = w.calculation
        c.metadata["frame_cells_angstrom"][1] = (cell*1.2).tolist()
        with pytest.raises(ValueError,match="célula constante"):
            trajectory_displacements(c,[1,2],unwrap=True)
    finally:
        w.close()
        app.processEvents()


def test_trajectory_kabsch_uses_aligned_mean_and_preserves_translational_msd():
    from lqcviw.model.records import Calculation
    from lqcviw.analysis.dynamics import trajectory_displacements
    reference = np.array([[0.,0,0],[1.1,0,0],[0,1.3,0],[0,0,2.]])
    rot = np.array([[0.,-1.,0],[1,0,0],[0,0,1]])
    source = Calculation("mol","XYZ",[8,1,1,6],[reference,reference@rot+5])
    data = trajectory_displacements(source,[1,2,3],align=True)
    np.testing.assert_allclose(data["rmsf"],0,atol=1e-12)
    np.testing.assert_allclose(data["rmsd"],0,atol=1e-12)
    assert data["msd"][1] > 60


def test_lammps_atom_identity_images_and_velocity_conventions(tmp_path):
    from pathlib import Path
    from lqcviw.io.registry import load
    from lqcviw.analysis.dynamics import velocity_autocorrelation

    source = Path(__file__).parent / "fixtures/lammps/argon.lammpstrj"
    calc = load(source)
    assert calc.metadata["lammps_steps"] == list(range(10))
    assert calc.metadata["lammps_atom_ids"] == [1, 2]
    assert calc.metadata["unwrapped"] and calc.metadata["frame_times_ps"][-1] == pytest.approx(.045)
    np.testing.assert_allclose(calc.coords_angstrom[0], [[12, 2, 3], [7, 6, 6]], atol=1e-8)
    np.testing.assert_allclose(calc.coords_angstrom[-1], [[12.9, 2, 3], [7, 6.45, 6]], atol=1e-8)
    result = velocity_autocorrelation(calc, calc.atom_ids)
    np.testing.assert_allclose(result["values"], 250.)
    np.testing.assert_allclose(result["running_gk"], 250 * result["lag_ps"] / 3)
    np.testing.assert_allclose(result["msd_multi"], 250 * result["lag_ps"]**2, atol=1e-10)
    coords = np.random.default_rng(112).normal(size=calc.coords_angstrom.shape)
    from dataclasses import replace
    mixed = velocity_autocorrelation(replace(calc, coords_angstrom=coords), [1, 2])
    expected_msd = [np.mean(np.sum((coords[k:]-coords[:len(coords)-k])**2, axis=2)) for k in range(len(coords))]
    np.testing.assert_allclose(mixed["msd_multi"], expected_msd, atol=1e-12)
    assert list(result["origins"]) == list(range(10, 0, -1))

    # Reorder same-element rows, use noncontiguous output IDs and real (fs) units.
    lines = source.read_text().replace("\nmetal\n", "\nreal\n").splitlines()
    for i, line in enumerate(lines):
        if line == "ITEM: TIME":
            lines[i+1] = str(float(lines[i+1]) * 1000)
        if line.startswith("ITEM: ATOMS"):
            converted = []
            for row in lines[i+1:i+3]:
                fields = row.split()
                fields[0] = str(int(fields[0]) * 17)
                fields[-3:] = [str(float(v)/1000) for v in fields[-3:]]
                converted.append(" ".join(fields))
            lines[i+1:i+3] = converted[::-1]
    path = tmp_path / "reordenado.dump"
    path.write_text("\n".join(lines))
    reordered = load(path)
    assert reordered.metadata["lammps_atom_ids"] == [17, 34]
    np.testing.assert_allclose(reordered.coords_angstrom, calc.coords_angstrom)
    np.testing.assert_allclose(reordered.velocities_angstrom_per_ps, calc.velocities_angstrom_per_ps)
    np.testing.assert_allclose(reordered.metadata["frame_times_ps"], calc.metadata["frame_times_ps"])
    nonuniform = replace(calc, metadata={**calc.metadata, "frame_times_ps": [0.] + [1.] * 9})
    with pytest.raises(ValueError, match="uniformemente"):
        velocity_autocorrelation(nonuniform, [1])
    path.write_text(source.read_text().replace("ITEM: UNITS\nmetal\n", ""))
    with pytest.raises(ValueError, match="UNITS"):
        load(path)
    path.write_text(source.read_text().replace("ITEM: ATOMS id element", "ITEM: ATOMS id type"))
    with pytest.raises(ValueError, match="element"):
        load(path)
    path.write_text(source.read_text().replace("\n2 Ar", "\n1 Ar", 1))
    with pytest.raises(ValueError, match="IDs"):
        load(path)
    # Verify every lag against a direct sum for nonconstant signed velocities.
    v = np.random.default_rng(15).normal(size=(10, 2, 3))
    varying = replace(calc, velocities_angstrom_per_ps=v)
    expected = [np.sum(v[:len(v)-k]*v[k:], axis=2).mean() for k in range(len(v))]
    np.testing.assert_allclose(velocity_autocorrelation(varying, [1, 2])["values"], expected, atol=1e-12)


def test_lammps_desktop_lag_to_frame_and_export(tmp_path, desktop_settings, monkeypatch):
    from pathlib import Path
    from time import monotonic
    import csv
    from PySide6.QtCore import Qt, QPointF
    from PySide6.QtWidgets import QApplication, QFileDialog
    from PySide6.QtTest import QTest
    from lqcviw.gui import Window

    app = QApplication.instance() or QApplication([])
    w = Window()
    w.show()
    def wait():
        deadline = monotonic() + 15
        while w.jobs and monotonic() < deadline:
            QTest.qWait(15)
        assert not w.jobs
    try:
        w.show_file(Path(__file__).parent / "fixtures/lammps/argon.lammpstrj")
        wait()
        assert w.vacf_action.isEnabled(), w.statusBar().currentMessage()
        np.testing.assert_allclose(w.viewer.scene.cell_origin, [2, -1, 0])
        w.pick_atom(2)
        w.vacf_action.trigger()
        wait()
        panel = w.results.currentWidget()
        QTest.qWait(100)
        view = panel.plot
        pos = view.mapFromScene(view.getViewBox().mapViewToScene(QPointF(.02, 100)))
        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=pos)
        wait()
        assert panel.lag == w.frame == 4
        panel.origin.setValue(3)
        wait()
        assert w.frame == 6 and "3 → 7" in panel.note.text()
        panel.observable.setCurrentText("Integral de Green–Kubo (3D)")
        np.testing.assert_allclose(panel.curve.getData()[1], 100 * panel.data["lag_ps"] / 3)
        panel.observable.setCurrentText("MSD com múltiplas origens")
        output = tmp_path / "vacf.csv"
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(output), ""))
        panel.save()
        with output.open() as stream:
            rows = list(csv.DictReader(stream))
        assert rows[4]["ids_lammps"] == "2" and int(rows[4]["origens"]) == 6
        assert float(rows[4]["vacf_A2_ps2"]) == pytest.approx(100.)
        assert float(rows[4]["integral_GK_3D_A2_ps"]) == pytest.approx(100 * .02 / 3)
        assert float(rows[4]["msd_multiorigem_A2"]) == pytest.approx(.04)
    finally:
        w.close()
        app.processEvents()
