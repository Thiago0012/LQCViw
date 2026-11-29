"""Atomic population analysis with linked plot, atom selection and CSV export."""

import csv
from pathlib import Path
import numpy as np
import pyqtgraph as pg
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from ...analysis.populations import atomic_charges
from ...io.xyz import ELEMENTS
from .plot_selection import clicked_point


class Charges(QWidget):
    def __init__(self, window, scheme):
        super().__init__()
        self.window = window
        self.calc = window.calculation
        layout = QVBoxLayout(self)
        toolbar = QHBoxLayout()
        self.schemes = QComboBox()
        self.schemes.addItems(list(self.calc.properties["atomcharges"]["value"]))
        self.schemes.setCurrentText(scheme)
        toolbar.addWidget(self.schemes)
        self.note = QLabel()
        toolbar.addWidget(self.note, 1)
        from PySide6.QtWidgets import QApplication
        copy = QPushButton("Copiar valores")
        copy.clicked.connect(lambda: QApplication.clipboard().setText(self.toPlainText()))
        toolbar.addWidget(copy)
        save = QPushButton("Exportar CSV…")
        save.clicked.connect(self.save)
        toolbar.addWidget(save)
        layout.addLayout(toolbar)
        self.plot = pg.PlotWidget(background="w")
        self.plot.setLabel("bottom", "Identificador atômico")
        self.plot.setLabel("left", "Carga parcial", units="e")
        self.plot.getAxis("left").enableAutoSIPrefix(False)
        layout.addWidget(self.plot)
        self.schemes.currentTextChanged.connect(self.draw)
        self.draw()

    def draw(self):
        self.values = atomic_charges(self.calc, self.schemes.currentText())
        valid = [
            (i, v) for i, v in self.values.items() if v is not None and np.isfinite(v)
        ]
        # A consolidated multi-step population is not assigned to every displayed frame.
        self.scene_notes = ({i: f"{v:+.4f} e" for i,v in valid}
                            if len(self.calc.coords_angstrom) == 1 else {})
        if self.window.results.currentWidget() is self:
            self.window.refresh_scene_notes(self.window.results.currentIndex())
        self.plot.clear()
        self.points = pg.ScatterPlotItem(
            x=[i for i, v in valid],
            y=[v for i, v in valid],
            data=[i for i, v in valid],
            brush=[pg.mkBrush("#306f96" if v < 0 else "#b65e32") for i, v in valid],
            pen=None,
            size=10,
        )
        self.points.sigClicked.connect(self.pick)
        self.plot.addItem(self.points)
        self.plot.addLine(y=0, pen=pg.mkPen("#94a3af"))
        self.marker = pg.ScatterPlotItem(
            pen=pg.mkPen("#222f40", width=2), brush=None, size=16
        )
        self.plot.addItem(self.marker)
        self.sync_selection(self.window.selected)

    def pick(self, item, points, event=None):
        point = clicked_point(item, points, event)
        if point is not None:
            self.window.selected = [int(point.data())]
            self.window.describe()

    def sync_selection(self, ids):
        scope = (
            "Resultado do cálculo"
            if len(self.calc.coords_angstrom) > 1
            else "Geometria única"
        )
        self.note.setText(
            scope + " · " + self.calc.properties["atomcharges"].get("origin", "arquivo")
        )
        valid = []
        for i in ids:
            v = self.values.get(i)
            if v is not None and np.isfinite(v):
                valid.append((i, v))
        self.marker.setData([i for i, v in valid], [v for i, v in valid])
        if valid:
            i, v = valid[-1]
            self.note.setText(
                f"{ELEMENTS[self.calc.atomic_numbers[i - 1]]}{i}   {v:+.6f} e   ·   {scope}"
            )

    def toPlainText(self):
        return "\n".join(f"{i}   {v}" for i, v in self.values.items())

    def save(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Exportar cargas atômicas", "", "CSV (*.csv)"
        )
        if path:
            try:
                self.export_to(path)
            except (OSError, ValueError) as error:
                self.note.setText(str(error))

    def export_to(self, path):
        if Path(path).resolve() == Path(self.calc.source).resolve():
            raise ValueError("Escolha um destino diferente do cálculo.")
        with Path(path).open("w", newline="", encoding="utf-8") as stream:
            out = csv.writer(stream)
            out.writerow(
                [
                    "arquivo",
                    "origem",
                    "escopo",
                    "esquema",
                    "atomo",
                    "elemento",
                    "carga_e",
                ]
            )
            for i, v in self.values.items():
                out.writerow(
                    [
                        Path(self.calc.source).name,
                        self.calc.properties["atomcharges"]["origin"],
                        "cálculo",
                        self.schemes.currentText(),
                        i,
                        ELEMENTS[self.calc.atomic_numbers[i - 1]],
                        v,
                    ]
                )
