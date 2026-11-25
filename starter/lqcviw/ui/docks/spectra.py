"""Plot the reported IR sticks and a labelled Gaussian envelope."""
import numpy as np
import pyqtgraph as pg

from ...analysis.spectra import gaussian_spectrum


def ir_plot(calculation):
    positions = np.asarray(calculation.properties.get("vibfreqs", {}).get("value", []), dtype=float)
    intensities = np.asarray(calculation.properties.get("vibirs", {}).get("value", []), dtype=float)
    if positions.shape != intensities.shape or not positions.size:
        raise ValueError("frequências e intensidades de IR compatíveis estão indisponíveis")
    valid = np.isfinite(positions) & np.isfinite(intensities) & (positions > 0)
    positions, intensities = positions[valid], intensities[valid]
    if not positions.size:
        raise ValueError("nenhuma transição IR real disponível")
    width = 15.0
    grid = np.linspace(positions.min() - 3 * width, positions.max() + 3 * width, 1500)
    plot = pg.PlotWidget(background="w")
    plot.setTitle("IR calculado · Gaussiano, FWHM 15 cm⁻¹")
    plot.setLabel("bottom", "Número de onda", units="cm⁻¹")
    plot.setLabel("left", "Intensidade por número de onda", units="(km/mol)/(cm⁻¹)")
    plot.plot(grid, gaussian_spectrum(grid, positions, intensities, width), pen=pg.mkPen("#245eaa", width=2))
    plot.invertX(True)
    return plot
