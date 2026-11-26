"""Plot calculated spectra using the native cclib wavenumber axis."""

import pyqtgraph as pg

from ...analysis.spectra import calculated_profile


def spectrum_plot(calculation, kind):
    grid, intensity, width, unit = calculated_profile(calculation, kind)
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
    plot.plot(grid, intensity, pen=pg.mkPen("#245eaa", width=2))
    plot.invertX(kind != "UV-vis")
    return plot
