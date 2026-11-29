import os
from pathlib import Path
from time import monotonic

import numpy as np
import pytest
from PIL import Image


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="usar X11 ou xvfb-run para interação Qt/VTK")
def test_window_pick_render_and_export(tmp_path, desktop_settings):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from lqcviw.gui import Window
    from lqcviw.export.images import write_png

    app = QApplication.instance() or QApplication([])
    window = Window()
    window.show()
    try:
        window.show_file(Path(__file__).parents[1] / "examples/water.xyz")
        end = monotonic() + 15
        while window.calculation is None and monotonic() < end:
            QTest.qWait(20)
        assert window.calculation is not None, window.statusBar().currentMessage()
        scene = window.viewer.scene
        for point in window.calculation.coords_angstrom[0, :2]:
            scene.renderer.SetWorldPoint(*point, 1)
            scene.renderer.WorldToDisplay()
            x, y, _ = scene.renderer.GetDisplayPoint()
            scale = window.viewer.devicePixelRatioF()
            event = QPoint(round(x / scale), round((scene.window.GetSize()[1] - 1 - y) / scale))
            QTest.mouseClick(window.viewer, Qt.MouseButton.LeftButton, pos=event)
        assert window.selected == [1, 2]
        assert "0.9572" in window.statusBar().currentMessage()
        scene.set_style("Esferas vdW")
        output = tmp_path / "view.png"
        write_png(output, scene.window, scale=2, dpi=450, transparent=True)
        with Image.open(output) as image:
            assert image.size == tuple(v * 2 for v in scene.window.GetSize())
            assert image.info["dpi"][0] == pytest.approx(450, abs=0.1)
            assert image.getchannel("A").getextrema() == (0, 255)
            assert np.ptp(np.asarray(image.convert("RGB")), axis=(0, 1)).max() > 20
    finally:
        window.close()
        app.processEvents()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="usar X11 ou xvfb-run para interação Qt/VTK")
def test_surface_and_raman_plot_in_desktop(corpus, desktop_settings):
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from lqcviw.gui import Window

    def wait_for_jobs():
        end = monotonic() + 20
        while window.jobs and monotonic() < end:
            QTest.qWait(10)
        assert not window.jobs, window.statusBar().currentMessage()

    app = QApplication.instance() or QApplication([])
    window = Window()
    window.show()
    try:
        path = corpus.parent / "test/method/co.cube"
        window.show_file(path)
        wait_for_jobs()
        assert window.calculation.engine == "CUBE"
        window.start_job(path, window.calculation, 0, isovalue=0.03)
        wait_for_jobs()
        assert window.viewer.scene.surfaces
        mesh = window.viewer.scene.surfaces[0].GetMapper().GetInput()
        assert mesh.GetNumberOfPoints() == 10338
        window.show_file(corpus / "Gaussian/basicGaussian09/dvb_raman.out")
        wait_for_jobs()
        window.show_spectrum("Raman")
        curve = window.results.currentWidget().profile
        grid, intensity = curve.getData()
        assert np.all(np.diff(grid) > 0) and intensity.max() > 0
    finally:
        window.close()
        app.processEvents()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="requer uma janela Qt/VTK real")
def test_aluminium_trajectory_desktop(tmp_path, desktop_settings):
    """Independent synthetic regression for the dimensions and IDs reported on Ubuntu."""
    from PySide6.QtGui import QPalette
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from lqcviw.gui import Window
    from lqcviw.ui.docks.properties import summaries

    path = tmp_path / "trajetoria.xyz"
    elements = ["Al" if i in (1, 9, 18) else "O" if i == 20 else "H" for i in range(1, 25)]
    with path.open("w") as out:
        for frame in range(52):
            print(24, f"Coordinates from ORCA-job fixture E {-1 - frame * 0.01:.2f}", sep="\n", file=out)
            for i, symbol in enumerate(elements):
                print(symbol, 2 * (i % 6), 2 * (i // 6), 0.01 * frame * (i % 2), file=out)

    app = QApplication.instance() or QApplication([])
    w = Window()

    def wait_jobs():
        limit = monotonic() + 15
        while w.jobs and monotonic() < limit:
            QTest.qWait(15)
        assert not w.jobs, w.statusBar().currentMessage()

    w.show()
    try:
        w.show_file(path)
        wait_jobs()
        assert w.frame_info.text() == "Quadro 52/52"
        assert sum(w.calculation.atomic_numbers == 13) == 3
        assert len(w.calculation.atom_ids) == 24
        assert app.palette().color(QPalette.ColorRole.Window).lightness() > 210
        assert w.viewer.axes.GetEnabled() and w.viewer.scene.renderer.GetUseFXAA()
        current = w.results.currentWidget()
        assert current.profile["kind"] == "Trajetória" and current.index == 51
        assert "Energia reportada no XYZ" in current.series and len(w.props.trees) == 6
        assert w.explorer.groups["ORCA"].child(0).child(0).text(0) == "Geometrias · 52"
        w.pick_atom(20)
        w.pick_atom(18)
        scene = w.viewer.scene
        assert sum(x.IsA("vtkFollower") for x in scene.extras) == 2
        rows = {
            key: (value, source)
            for _, key, value, source in summaries(w.calculation, w.frame, w.selected)["Estrutura"]
        }
        assert rows["Formato"][0] == "XYZ" and rows["Programa"][0] == "ORCA"
        assert rows["Método"][0] == "Indisponível" and "comentário" in rows["Programa"][1]
        assert rows["Energia do quadro"][0] == "-1.51 (unidade não indicada)"
        assert rows["Seleção"][0] == "O20 → Al18"
        w.track_controls[0].click()
        wait_jobs()
        assert w.frame == 0
        w.track_controls[3].click()
        wait_jobs()
        assert w.frame == 1
        w.rate.setValue(20)
        w.track_controls[2].click()
        limit = monotonic() + 5
        while w.frame == 1 and monotonic() < limit:
            QTest.qWait(20)
        w.track_controls[2].click()
        wait_jobs()
        assert w.frame > 1 and not w.play_timer.isActive()
        w.track_controls[4].click()
        wait_jobs()
        assert w.frame == 51 and w.selected == [20, 18]
        w.show_file(Path(__file__).parents[1] / "examples/water.xyz")
        wait_jobs()
        assert len(w.explorer.files) == 2
        item = w.explorer.groups["ORCA"].child(0)
        w.explorer.open_item(item, 0)
        wait_jobs()
        assert w.calculation.source == str(path) and w.selected == []
    finally:
        w.close()
        app.processEvents()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="requer uma janela Qt/VTK real")
def test_graph_to_geometry_and_vibration_controls(corpus, tmp_path, desktop_settings):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from lqcviw.gui import Window

    app = QApplication.instance() or QApplication([])
    window = Window()

    def wait_jobs():
        end = monotonic() + 20
        while window.jobs and monotonic() < end:
            QTest.qWait(20)
        assert not window.jobs and window.calculation is not None, window.statusBar().currentMessage()

    window.show()
    try:
        window.show_file(corpus / "Gaussian/basicGaussian09/dvb_scan.log")
        wait_jobs()
        window.show_energies()
        graph = window.results.currentWidget()
        app.processEvents()
        graph.plot.autoRange()
        spot = graph.scatter.points()[1]
        pos = graph.plot.mapFromScene(graph.scatter.mapToScene(spot.pos()))
        QTest.mouseClick(graph.plot.viewport(), Qt.MouseButton.LeftButton, pos=pos)
        wait_jobs()
        assert window.frame == 5 and graph.marker.points()[0].pos().x() == 2
        graph.export_to(tmp_path / "scan.csv")
        assert len((tmp_path / "scan.csv").read_text().splitlines()) == 14
        graph.export_to(tmp_path / "scan.svg")
        assert "<svg" in (tmp_path / "scan.svg").read_text()
        window.show_energies(True)
        assert window.results.currentWidget().convergence
        window.show_file(corpus / "ORCA/basicORCA5.0/dvb_ir.out")
        wait_jobs()
        window.select_mode()
        panel = window.mode_panel
        assert panel.table.rowCount() == len(window.calculation.properties["vibfreqs"]["value"])
        panel.table.selectRow(2)
        panel.amplitude.setValue(0.6)
        panel.arrows.setChecked(True)
        assert window.vector_actor is not None
        assert np.max(np.linalg.norm(window.visual_displacement(panel), axis=1)) == pytest.approx(0.6)
        window.pick_atom(1)
        scene = window.viewer.scene
        molecule = scene.molecule
        camera = scene.renderer.GetActiveCamera()
        eye = camera.GetPosition()
        panel.play.click()
        QTest.qWait(130)
        assert window.mode_timer.isActive()
        assert scene.molecule is molecule and camera.GetPosition() == eye
        assert window.selected == [1] and 1 in scene.mode_marks
        np.testing.assert_allclose(scene.molecule.GetAtomPosition(0), scene.positions[0], atol=1e-6)
        assert (
            np.max(np.abs(window.viewer.scene.positions - window.calculation.coords_angstrom[window.frame]))
            > 0
        )
        panel.play.click()
        assert not window.mode_timer.isActive() and panel.play.text() == "Retomar"
        paused = window.viewer.scene.positions.copy()
        phase = window.mode_phase
        QTest.qWait(55)
        np.testing.assert_array_equal(window.viewer.scene.positions, paused)
        panel.play.click()
        assert window.mode_timer.isActive() and window.mode_phase == phase
        panel.stop.click()
        assert not window.mode_timer.isActive() and panel.play.text() == "Animar"
        np.testing.assert_allclose(
            window.viewer.scene.positions, window.calculation.coords_angstrom[window.frame]
        )
        panel.open_spectrum("IR")
        spectrum = window.results.currentWidget()
        assert spectrum.listDataItems()
        assert spectrum.cursor.value() == pytest.approx(window.calculation.properties["vibfreqs"]["value"][2])
        spot = spectrum.peaks.points()[4]
        spectrum.pick_peak(spectrum.peaks, [spot], None)
        assert window.mode_timer.isActive() and panel.table.currentRow() == int(spot.data())
        assert spectrum.cursor.value() == pytest.approx(spot.pos().x())
    finally:
        window.close()
        app.processEvents()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="requer uma janela Qt/VTK real")
def test_desktop_comparison_charges_and_thermo(corpus, desktop_settings, monkeypatch):
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QInputDialog
    from lqcviw.gui import Window

    app = QApplication.instance() or QApplication([])
    w = Window()

    def wait_jobs():
        end = monotonic() + 20
        while w.jobs and monotonic() < end:
            QTest.qWait(10)
        assert not w.jobs

    w.show()
    try:
        w.show_file(corpus / "ORCA/basicORCA5.0/dvb_gopt.out")
        wait_jobs()
        w.start_job(w.calculation.source, w.calculation, 0, compare=True)
        wait_jobs()
        assert w.overlay_actor and "RMSD" in w.overlay_panel.toPlainText()
        assert w.frame == 3 and w.calculation.engine == "ORCA"
        w.go_frame(0)
        wait_jobs()
        assert w.overlay_actor is None
        w.show_file(corpus / "Gaussian/basicGaussian09/dvb_raman.out")
        wait_jobs()
        w.show_thermo()
        panel = w.results.currentWidget()
        panel.compute.click()
        assert "modos positivos" in panel.note.text()
        schemes = w.calculation.properties["atomcharges"]["value"]
        scheme = next(iter(schemes))
        monkeypatch.setattr(QInputDialog, "getItem", lambda *a, **kw: (scheme, True))
        w.show_charges()
        assert str(schemes[scheme][0]) in w.results.currentWidget().toPlainText()
    finally:
        w.close()
        app.processEvents()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="requer uma janela Qt/VTK real")
def test_desktop_molden_field_and_energy_profile(corpus, tmp_path, desktop_settings):
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from lqcviw.gui import Window

    app = QApplication.instance() or QApplication([])
    w = Window()
    w.show()
    try:
        files = [str(corpus / f"Gaussian/basicGaussian09/dvb_{suffix}.out") for suffix in ("ir", "raman")]
        w.start_job(files[0], profile=(files, "freeenergy"))
        end = monotonic() + 25
        while w.jobs and monotonic() < end:
            QTest.qWait(20)
        profile = w.results.currentWidget()
        assert len(profile.values) == 2
        profile.ref.setCurrentIndex(1)
        assert profile.values[1] == 0
        molden = corpus.parent / "test/io/data/molden5.7_water_mp2.molden"
        out = tmp_path / "orbital.cube"
        w.start_field(molden, out, ["--molden-orbital", "1", "--grid-points", "12"], True)
        end = monotonic() + 40
        while (w.calculation is None or w.calculation.source != str(out)) and monotonic() < end:
            QTest.qWait(20)
        assert w.calculation and w.calculation.volume.values.shape == (12, 12, 12), (
            w.statusBar().currentMessage()
        )
    finally:
        w.close()
        app.processEvents()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="requer uma janela Qt/VTK real")
def test_spin_density_menu_runs_cli_and_reopens_cube(corpus, tmp_path, desktop_settings, monkeypatch):
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QFileDialog, QInputDialog

    from lqcviw.gui import Window
    from lqcviw.ui.docks.orbitals import choose_field

    app = QApplication.instance() or QApplication([])
    window = Window()
    window.show()
    molden = corpus.parent / "test/io/data/molden5.7_dvb_un_sp.molden"
    output = tmp_path / "spin.cube"
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_: (str(molden), ""))
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(output), ""))
    monkeypatch.setattr(QInputDialog, "getInt", lambda *_: (24, True))
    try:
        choose_field(window, "Spin")
        field_job = window.field_job
        assert field_job is not None
        end = monotonic() + 20
        while field_job.cancel_button.isEnabled() and monotonic() < end:
            QTest.qWait(20)
        assert "Nα−Nβ = 1" in field_job.message.text()
        while (window.calculation is None or window.calculation.source != str(output)) and monotonic() < end:
            QTest.qWait(20)
        assert window.calculation is not None, window.statusBar().currentMessage()
        calc = window.calculation
        assert calc.source == str(output) and calc.volume.values.shape == (24, 24, 24)
        assert calc.properties["scalar_quantity"]["value"] == "Densidade de spin α−β"
        assert calc.volume.values.min() < 0 < calc.volume.values.max()
        choose_field(window, "NCI")
        assert "NCI requer densidade eletrônica total" in window.statusBar().currentMessage()
    finally:
        window.close()
        app.processEvents()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="requer uma janela Qt/VTK real")
def test_explorer_routes_individual_results_across_documents(corpus, desktop_settings):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from lqcviw.gui import Window

    app = QApplication.instance() or QApplication([])
    w = Window()
    w.show()

    def wait_jobs():
        limit = monotonic() + 20
        while w.jobs and monotonic() < limit:
            QTest.qWait(15)
        assert not w.jobs

    def branch(file, title):
        return next(
            file.child(i) for i in range(file.childCount()) if file.child(i).text(0).startswith(title)
        )

    def click(item):
        tree = w.explorer.tree
        tree.scrollToItem(item)
        app.processEvents()
        QTest.mouseClick(tree.viewport(), Qt.MouseButton.LeftButton, pos=tree.visualItemRect(item).center())
        wait_jobs()

    try:
        w.show_file(corpus / "Gaussian/basicGaussian09/dvb_raman.out")
        wait_jobs()
        file = w.explorer.groups["Gaussian"].child(0)
        modes = branch(file, "Frequências")
        assert modes.childCount() == 0
        modes.setExpanded(True)
        assert modes.childCount() == 54
        click(modes.child(3))
        assert w.mode_panel.table.currentRow() == 3
        assert w.mode_timer.isActive()
        assert w.mode_index == 3
        w.mode_panel.stop.click()
        orbitals = branch(file, "Orbitais")
        orbitals.setExpanded(True)
        if orbitals.child(0).childIndicatorPolicy() == orbitals.ChildIndicatorPolicy.ShowIndicator:
            orbitals = orbitals.child(0)
            orbitals.setExpanded(True)
        click(orbitals.child(2))
        assert "MO 3" in w.results.currentWidget().note.text()
        thermo = branch(file, "Termoquímica")
        thermo.setExpanded(True)
        click(thermo.child(0))
        assert w.results.currentWidget().table.currentItem().text(0) == "Gibbs"
        w.show_file(corpus / "Gaussian/basicGaussian09/dvb_scan.log")
        wait_jobs()
        scanfile = w.explorer.groups["Gaussian"].child(1)
        scan = branch(scanfile, "Caminho SCAN")
        scan.setExpanded(True)
        click(scan.child(2))
        assert w.frame == 10 and w.results.currentWidget().frame == 10
        click(modes.child(1))
        assert w.mode_panel.table.currentRow() == 1 and w.calculation.source.endswith("dvb_raman.out")
    finally:
        w.close()
        app.processEvents()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="requer uma janela Qt/VTK real")
def test_mep_from_molden_menu_to_rendered_isosurfaces(corpus, tmp_path, desktop_settings, monkeypatch):
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QFileDialog, QInputDialog

    from lqcviw.gui import Window
    from lqcviw.ui.docks.orbitals import choose_field

    app = QApplication.instance() or QApplication([])
    window = Window()
    window.show()
    molden = corpus.parent / "test/io/data/molden5.7_water_mp2.molden"
    output = tmp_path / "water-mep.cube"
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_: (str(molden), ""))
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(output), ""))
    choices = iter([(0, True), (24, True)])
    monkeypatch.setattr(QInputDialog, "getInt", lambda *_: next(choices))
    monkeypatch.setattr(QInputDialog, "getDouble", lambda *_: (0.03, True))
    try:
        choose_field(window, "MEP")
        end = monotonic() + 25
        while (window.calculation is None or not output.exists()) and monotonic() < end:
            QTest.qWait(20)
        assert window.calculation is not None, window.statusBar().currentMessage()
        assert window.calculation.properties["scalar_quantity"]["unit"] == "Eh/e"
        window.show_cube()
        end = monotonic() + 10
        while window.jobs and monotonic() < end:
            QTest.qWait(20)
        assert not window.jobs and len(window.viewer.scene.surfaces) == 2
    finally:
        window.close()
        app.processEvents()


def test_two_viewers_keep_reference_and_export_aligned_displacements(tmp_path, desktop_settings):
    import csv
    import numpy as np
    from time import monotonic
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from lqcviw.gui import Window
    app=QApplication.instance() or QApplication([])
    w=Window();w.show()
    def wait():
        end=monotonic()+15
        while w.jobs and monotonic()<end:QTest.qWait(15)
        assert not w.jobs
    try:
        path=tmp_path/"traj.xyz"
        path.write_text("2\nquadro A\nH 0 0 0\nH .74 0 0\n2\nquadro B\nH 1 0 0\nH 2 0 0\n")
        w.show_file(path);wait()
        w.pin_reference();ref=w.reference_view
        w.go_frame(0);wait()
        assert ref.frame==1 and ref.viewer.scene.molecule.GetNumberOfAtoms()==2
        ref.select_reference(2)
        assert w.selected==[2]
        ref.save(tmp_path/"delta.csv")
        with (tmp_path/"delta.csv").open() as stream:rows=list(csv.DictReader(stream))
        assert [r["quadro_referência"] for r in rows]==["2","2"]
        np.testing.assert_allclose([float(r["deslocamento_Å"]) for r in rows],[.13,.13])
        w.close_reference()
        assert w.reference_view is None
    finally:
        w.close();app.processEvents()


def test_scientific_explorer_charge_selection_and_record_export(corpus, tmp_path, desktop_settings):
    from time import monotonic, sleep
    import csv
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QToolButton
    from lqcviw.gui import Window
    app = QApplication.instance() or QApplication([])
    w = Window()
    try:
        w.show()
        w.show_file(corpus / "Gaussian/basicGaussian09/dvb_raman.out")
        deadline = monotonic() + 30
        while w.jobs and monotonic() < deadline:
            app.processEvents()
            sleep(0.01)
        assert w.calculation and w.results.currentWidget() is w.results.info
        charges = next(b for b in w.results.info.findChildren(QToolButton) if b.text()=="Cargas")
        QTest.mouseClick(charges, Qt.MouseButton.LeftButton)
        panel = w.results.currentWidget()
        point = panel.points.points()[2]
        panel.pick(panel.points,[point])
        assert 3 in w.viewer.scene.atom_notes
        assert any(a.IsA("vtkTextActor") and " e" in a.GetInput() for a in w.viewer.scene.extras)
        assert w.selected == [3] and panel.marker.points()[0].pos().x() == 3
        w.pick_atom(4)
        assert panel.marker.points()[-1].pos().x() == 4
        panel.export_to(tmp_path / "cargas.csv")
        with (tmp_path / "cargas.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        assert float(rows[2]["carga_e"]) == w.calculation.properties["atomcharges"]["value"][panel.schemes.currentText()][2]
        w.explorer.search.setText("homos")
        hits = w.explorer.tree.findItems("homos", Qt.MatchFlag.MatchStartsWith | Qt.MatchFlag.MatchRecursive)
        assert hits and hits[0].parent().isExpanded()
        w.explorer.open_item(hits[0],0)
        root = w.results.currentWidget().tree.topLevelItem(0)
        assert root.child(0).text(1) == str(w.calculation.properties["homos"]["value"][0])
        w.open_analysis(("summary",None))
        assert not w.viewer.scene.atom_notes
        diagram = w.results.info
        diagram.points.sigClicked.emit(diagram.points, [diagram.points.points()[1]], None)
        assert w.mode_panel is not None and w.mode_index == 1
    finally:
        w.close()
        app.processEvents()
