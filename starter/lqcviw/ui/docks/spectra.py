"""Plot calculated spectra using the native cclib wavenumber axis."""

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Signal

from ...analysis.spectra import SPECTRUM_FIELDS, calculated_profile


class VibrationalSpectrum(pg.PlotWidget):
    mode_selected = Signal(int)

    def __init__(self, positions, weights, width):
        super().__init__(background="w")
        self.positions = positions
        ids = np.flatnonzero(np.isfinite(positions) & np.isfinite(weights) & (positions > 0) & (weights >= 0))
        scale = np.sqrt(2 * np.pi) * width / (2 * np.sqrt(2 * np.log(2)))
        self.peaks = pg.ScatterPlotItem(
            x=positions[ids], y=weights[ids] / scale, data=ids, symbol="o", size=8, brush="#315882", pen=None
        )
        self.addItem(self.peaks)
        self.peaks.sigClicked.connect(self.pick_peak)
        self.cursor = self.addLine(x=0, pen=pg.mkPen("#bf580e", width=2))
        self.cursor.hide()

    def select_mode(self, row):
        valid = 0 <= row < len(self.positions) and self.positions[row] > 0
        self.cursor.setVisible(bool(valid))
        if valid:
            self.cursor.setValue(self.positions[row])

    def pick_peak(self, _item, points, _event):
        if points:
            self.mode_selected.emit(int(points[0].data()))


def spectrum_plot(calculation, kind):
    grid, intensity, width, unit = calculated_profile(calculation, kind)
    if kind in {"IR", "Raman"}:
        centers, weights, _, _ = SPECTRUM_FIELDS[kind]
        plot = VibrationalSpectrum(
            np.asarray(calculation.properties[centers]["value"], dtype=float),
            np.asarray(calculation.properties[weights]["value"], dtype=float),
            width,
        )
    else:
        plot = pg.PlotWidget(background="w")
    for name in ("bottom", "left"):
        axis = plot.getAxis(name)
        axis.enableAutoSIPrefix(False)
        axis.setPen("#53677f")
        axis.setTextPen("#263b53")
    label = {"IR": "Intensidade integrada", "Raman": "Atividade Raman", "UV-vis": "Força de oscilador"}[kind]
    plot.setTitle(f"{kind} calculado · perfil gaussiano, FWHM {width:g} cm⁻¹", color="#233a54")
    plot.setLabel("bottom", "Número de onda", units="cm⁻¹")
    plot.setLabel("left", label, units=unit)
    plot.profile = plot.plot(grid, intensity, pen=pg.mkPen("#245eaa", width=2))
    plot.invertX(kind != "UV-vis")
    return plot
