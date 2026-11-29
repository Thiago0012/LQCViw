"""Plot calculated spectra using the native cclib wavenumber axis."""

from pathlib import Path
import csv
import numpy as np
from PySide6.QtWidgets import QFileDialog, QInputDialog, QMessageBox
import pyqtgraph as pg
from PySide6.QtCore import Signal

from ...analysis.spectra import SPECTRUM_FIELDS, calculated_profile
from .plot_selection import clicked_point


class SpectrumPlot(pg.PlotWidget):
    def change_width(self):
        width, ok = QInputDialog.getDouble(self, "Largura das linhas", "FWHM (cm⁻¹)",
                                           self.width, .1, 20000., 1)
        if ok:
            try:
                x, y, _, _ = calculated_profile(self.calculation, self.kind, width)
            except ValueError as error:
                QMessageBox.warning(self, "Perfil", str(error))
                return
            self.width = width
            self.profile.setData(x, y)
            if isinstance(self, VibrationalSpectrum):
                self.set_peaks(width)
            self.setTitle(f"{self.kind} calculado · perfil gaussiano, FWHM {width:g} cm⁻¹", color="#233a54")

    def export_to(self, path):
        if Path(path).resolve() == Path(self.calculation.source).resolve():
            raise ValueError("Escolha um destino diferente do cálculo.")
        x, y = self.profile.getData()
        with Path(path).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["arquivo", "grandeza", "origem", "FWHM_cm^-1", "onda_cm^-1", self.unit])
            writer.writerows((Path(self.calculation.source).name, self.kind, self.origin, self.width, a, b)
                             for a, b in zip(x, y))

    def save_profile(self):
        path, _ = QFileDialog.getSaveFileName(self, "Exportar perfil", "", "CSV (*.csv)")
        if path:
            try:
                self.export_to(path)
            except (OSError, ValueError) as error:
                QMessageBox.warning(self, "Exportação", str(error))


class VibrationalSpectrum(SpectrumPlot):
    mode_selected = Signal(int)

    def __init__(self, positions, weights, width):
        super().__init__(background="w")
        self.positions = positions
        self.weights = weights
        self.ids = np.flatnonzero(np.isfinite(positions) & np.isfinite(weights) & (positions > 0) & (weights >= 0))
        self.peaks = pg.ScatterPlotItem(symbol="o", size=8, brush="#315882", pen=None)
        self.set_peaks(width)
        self.addItem(self.peaks)
        self.peaks.sigClicked.connect(self.pick_peak)
        self.cursor = self.addLine(x=0, pen=pg.mkPen("#bf580e", width=2))
        self.cursor.hide()

    def set_peaks(self, width):
        area = np.sqrt(2 * np.pi) * width / np.sqrt(8 * np.log(2))
        self.peaks.setData(x=self.positions[self.ids], y=self.weights[self.ids]/area, data=self.ids)

    def select_mode(self, row):
        valid = 0 <= row < len(self.positions) and self.positions[row] > 0
        self.cursor.setVisible(bool(valid))
        if valid:
            self.cursor.setValue(self.positions[row])

    def pick_peak(self, item, points, event):
        point = clicked_point(item, points, event)
        if point is not None:
            self.mode_selected.emit(int(point.data()))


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
        plot = SpectrumPlot(background="w")
    for name in ("bottom", "left"):
        axis = plot.getAxis(name)
        axis.enableAutoSIPrefix(False)
        axis.setPen("#53677f")
        axis.setTextPen("#263b53")
    label = {"IR": "Intensidade integrada", "Raman": "Atividade Raman", "UV-vis": "Força de oscilador", "ECD": "Força rotatória R(length)"}[kind]
    plot.setTitle(f"{kind} calculado · perfil gaussiano, FWHM {width:g} cm⁻¹", color="#233a54")
    plot.setLabel("bottom", "Número de onda", units="cm⁻¹")
    plot.setLabel("left", label, units=unit)
    plot.profile = plot.plot(grid, intensity, pen=pg.mkPen("#245eaa", width=2))
    plot.invertX(kind in {"IR", "Raman"})
    plot.calculation, plot.kind, plot.width, plot.unit = calculation, kind, width, unit
    plot.origin = calculation.properties[SPECTRUM_FIELDS[kind][1]]["origin"]
    plot.getViewBox().menu.addAction("Largura das linhas (FWHM)…", plot.change_width)
    plot.getViewBox().menu.addAction("Exportar perfil calculado em CSV…", plot.save_profile)
    return plot
