"""Nuclear magnetic shieldings and user-referenced chemical shifts in ppm."""
import csv
from pathlib import Path

import pyqtgraph as pg
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QFileDialog, QHBoxLayout, QInputDialog,
                               QLabel, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from ...io.xyz import ELEMENTS
from .plot_selection import clicked_point


class NMRPanel(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.calc = window.calculation
        self.property = self.calc.properties["nmr_shielding"]
        self.references = {}
        self.nuclei = {int(key): value for key, value in self.property["value"].items()}
        layout = QVBoxLayout(self)
        controls = QHBoxLayout()
        self.elements = QComboBox()
        self.elements.addItems(sorted({self.element(atom) for atom in self.nuclei}))
        controls.addWidget(self.elements)
        reference = QPushButton("Definir referência…")
        reference.clicked.connect(self.choose_reference)
        controls.addWidget(reference)
        native = QPushButton("Usar blindagem")
        native.clicked.connect(self.reset_reference)
        controls.addWidget(native)
        save = QPushButton("Exportar CSV…")
        save.clicked.connect(self.save)
        controls.addStretch()
        controls.addWidget(save)
        layout.addLayout(controls)
        self.note = QLabel()
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.plot = pg.PlotWidget(background="w")
        self.plot.getAxis("bottom").enableAutoSIPrefix(False)
        self.plot.setLabel("left", "Identificador do átomo")
        layout.addWidget(self.plot, 2)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Átomo", "Blindagem σ (ppm)", "Deslocamento δ (ppm)"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        layout.addWidget(self.table, 1)
        self.elements.currentTextChanged.connect(self.draw)
        self.table.currentCellChanged.connect(self.select_row)
        self.draw()

    def element(self, atom):
        return ELEMENTS[self.calc.atomic_numbers[atom-1]]

    def choose_reference(self):
        element = self.elements.currentText()
        sigma, ok = QInputDialog.getDouble(self, "Referência de RMN", f"Blindagem do padrão de {element} (ppm)",
                                           self.references.get(element, (0., ""))[0], -999999., 999999., 6)
        if ok:
            label, ok = QInputDialog.getText(self, "Identificação do padrão", "Padrão e protocolo de cálculo")
            if ok and label.strip():
                self.references[element] = (sigma, label.strip())
                self.draw()

    def reset_reference(self):
        self.references.pop(self.elements.currentText(), None)
        self.draw()

    def shift(self, atom):
        ref = self.references.get(self.element(atom))
        if ref:
            # δ = (ν_sample − ν_ref)/ν_ref; σ is supplied in ppm.
            return (ref[0] - self.nuclei[atom]["isotropic"]) / (1 - ref[0] * 1e-6)
        return None

    def draw(self):
        element = self.elements.currentText()
        self.ids = sorted(atom for atom in self.nuclei if self.element(atom) == element)
        ref = self.references.get(element)
        self.note.setText("ORCA · blindagem isotrópica reportada, quadro 1. " +
                          (f"Padrão {ref[1]} · σ = {ref[0]:g} ppm." if ref else "Referência química indisponível."))
        xs = []
        self.table.blockSignals(True)
        self.table.clearContents()
        self.table.setRowCount(len(self.ids))
        for row, atom in enumerate(self.ids):
            sigma = self.nuclei[atom]["isotropic"]
            delta = self.shift(atom)
            xs.append(sigma if delta is None else delta)
            for col, value in enumerate((f"{element}{atom}", f"{sigma:.4f}", "—" if delta is None else f"{delta:.4f}")):
                self.table.setItem(row, col, QTableWidgetItem(value))
        self.table.blockSignals(False)
        self.table.resizeColumnsToContents()
        self.plot.clear()
        self.plot.setLabel("bottom", "Deslocamento δ" if ref else "Blindagem σ", units="ppm")
        self.plot.invertX(bool(ref))
        self.points = pg.ScatterPlotItem(x=xs, y=self.ids, data=self.ids, brush="#286e80", pen=None, size=9)
        self.points.sigClicked.connect(self.pick)
        self.plot.addItem(self.points)
        self.marker = pg.ScatterPlotItem(size=14, brush=None, pen=pg.mkPen("#bc571e", width=2))
        self.plot.addItem(self.marker)
        visible = [atom for atom in self.window.selected if atom in self.ids]
        self.sync_selection(visible)

    def sync_selection(self, selected):
        if not selected or selected[-1] not in self.nuclei:
            self.marker.setData([], [])
            self.table.blockSignals(True)
            self.table.setCurrentCell(-1, -1)
            self.table.blockSignals(False)
            return
        atom = selected[-1]
        if self.element(atom) != self.elements.currentText():
            self.elements.setCurrentText(self.element(atom))
            return
        self.table.blockSignals(True)
        self.table.selectRow(self.ids.index(atom))
        self.table.blockSignals(False)
        x = self.shift(atom)
        self.marker.setData([self.nuclei[atom]["isotropic"] if x is None else x], [atom])

    def pick(self, item, points, event=None):
        point = clicked_point(item, points, event)
        if point is not None:
            self.table.selectRow(self.ids.index(int(point.data())))

    def select_row(self, row, *_):
        if row >= 0 and self.window.calculation is self.calc:
            self.window.selected = [self.ids[row]]
            self.window.describe()

    def save(self):
        path, _ = QFileDialog.getSaveFileName(self, "Exportar blindagens e tensores", "", "CSV (*.csv)")
        if path:
            try:
                self.export_to(Path(path))
            except (ValueError, OSError) as error:
                self.note.setText(str(error))

    def export_to(self, path):
        if Path(path).resolve() == Path(self.calc.source).resolve():
            raise ValueError("Escolha um destino diferente do cálculo.")
        with Path(path).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["arquivo", "origem", "quadro", "atomo", "elemento", "sigma_iso_ppm", "delta_ppm",
                             "sigma_ref_ppm", "padrao"] + [f"sigma_{i}{j}_ppm" for i in "xyz" for j in "xyz"])
            for atom, values in sorted(self.nuclei.items()):
                element = self.element(atom)
                reference, label = self.references.get(element, (None, ""))
                writer.writerow([Path(self.calc.source).name, self.property["origin"], 1, atom, element,
                                 values["isotropic"], self.shift(atom), reference, label] +
                                [v for row in values["total"] for v in row])
