import os
from pathlib import Path
from time import monotonic

import numpy as np
import pytest
from PIL import Image


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="usar X11 ou xvfb-run para interação Qt/VTK")
def test_window_pick_render_and_export(tmp_path):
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
            event = QPoint(round(x/scale), round((scene.window.GetSize()[1]-1-y)/scale))
            QTest.mouseClick(window.viewer, Qt.MouseButton.LeftButton, pos=event)
        assert window.selected == [1, 2]
        assert "0.9572" in window.statusBar().currentMessage()
        scene.set_style("Esferas vdW")
        output = tmp_path / "view.png"
        write_png(output, scene.window)
        with Image.open(output) as image:
            assert np.ptp(np.asarray(image.convert("RGB")), axis=(0, 1)).max() > 20
    finally:
        window.close()
        app.processEvents()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="usar X11 ou xvfb-run para interação Qt/VTK")
def test_surface_and_raman_plot_in_desktop(corpus):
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
        curve, = window.analysis_dock.widget().listDataItems()
        grid, intensity = curve.getData()
        assert np.all(np.diff(grid) > 0) and intensity.max() > 0
    finally:
        window.close()
        app.processEvents()
