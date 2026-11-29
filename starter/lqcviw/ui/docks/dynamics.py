"""Interactive displacement observables linked to a trajectory and its atom identifiers."""
import csv
from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
                               QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget)

from ...io.xyz import ELEMENTS
from .plot_selection import clicked_point


def choose_displacements(window):
    calc = window.calculation
    if calc is None or len(calc.coords_angstrom) < 2:
        return
    window.stop_play()
    dialog = QDialog(window)
    dialog.setWindowTitle("Deslocamentos e flutuações")
    layout = QFormLayout(dialog)
    atoms = QComboBox()
    atoms.addItem("Todos os átomos", calc.atom_ids)
    if window.selected:
        atoms.addItem("Seleção atual", np.array(window.selected))
    for z in np.unique(calc.atomic_numbers):
        atoms.addItem(ELEMENTS[z], calc.atom_ids[calc.atomic_numbers == z])
    layout.addRow("Sítios", atoms)
    mode = QComboBox()
    if calc.metadata.get("pbc") == [True]*3:
        mode.addItem("Reconstruir imagens em célula constante", "unwrap")
    mode.addItem("Usar as coordenadas cartesianas fornecidas", "raw")
    mode.addItem("Ajustar estrutura contínua ao primeiro quadro (Kabsch)", "align")
    layout.addRow("Coordenadas", mode)
    help_text = QLabel("A reconstrução periódica supõe que o passo real entre amostras é a imagem mais próxima. "
                       "Use coordenadas contínuas quando as imagens já foram removidas. O ajuste de Kabsch "
                       "atua no RMSD e no RMSF. O MSD inclui a translação física.")
    help_text.setWordWrap(True)
    layout.addRow(help_text)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout.addRow(buttons)
    if dialog.exec() == QDialog.DialogCode.Accepted:
        args = {"atom_ids": atoms.currentData(), "unwrap": mode.currentData() == "unwrap",
                "align": mode.currentData() == "align"}
        window.start_job(calc.source, calc, window.frame, displacements=args)


class Displacements(QWidget):
    series = {"MSD": ("msd", "Å²"), "RMSD": ("rmsd", "Å"), "RMSF por átomo": ("rmsf", "Å")}

    def __init__(self, window, data):
        super().__init__()
        self.window, self.data = window, data
        self.calc = window.calculation
        layout = QVBoxLayout(self)
        row = QHBoxLayout()
        self.choose = QComboBox()
        self.choose.addItems(self.series)
        row.addWidget(self.choose)
        treatment = "imagem mínima" if data["unwrap"] else "coordenadas fornecidas"
        self.note = QLabel(f"{len(data['ids'])} sítios · {treatment} · " +
                           ("RMSD/RMSF com ajuste de Kabsch" if data["align"] else "sem ajuste rígido"))
        row.addWidget(self.note, 1)
        save = QPushButton("Exportar CSV…")
        save.clicked.connect(self.save)
        row.addWidget(save)
        layout.addLayout(row)
        self.plot = pg.PlotWidget(background="w")
        self.plot.getAxis("left").enableAutoSIPrefix(False)
        layout.addWidget(self.plot)
        self.choose.currentTextChanged.connect(self.draw)
        self.draw(self.choose.currentText())

    def draw(self, label):
        self.key, unit = self.series[label]
        self.plot.clear()
        ys = self.data[self.key]
        xs = self.data["ids"] if self.key == "rmsf" else np.arange(1, len(ys)+1)
        self.plot.setLabel("left", label, units=unit)
        self.plot.setLabel("bottom", "Identificador do átomo" if self.key == "rmsf" else "Quadro")
        self.plot.plot(xs,ys,pen=pg.mkPen("#265f7e",width=1.6))
        self.points = pg.ScatterPlotItem(x=xs,y=ys,data=xs,brush="#236780",pen=None,size=7)
        self.points.sigClicked.connect(self.click)
        self.plot.addItem(self.points)
        self.marker = pg.ScatterPlotItem(size=13,brush=None,pen=pg.mkPen("#c97029",width=2))
        self.plot.addItem(self.marker)
        self.sync_frame(self.window.frame)

    def click(self, item, points, event=None):
        point = clicked_point(item, points, event)
        if point is None:
            return
        site_or_frame = int(point.data())
        if self.key == "rmsf":
            self.window.selected = [site_or_frame]
            self.window.describe()
            self.sync_frame(self.window.frame)
        else:
            self.window.go_frame(site_or_frame-1)

    def sync_frame(self, frame):
        if self.key == "rmsf":
            mask = np.isin(self.data["ids"], self.window.selected)
            self.marker.setData(self.data["ids"][mask], self.data["rmsf"][mask])
        else:
            self.marker.setData([frame+1], [self.data[self.key][frame]])

    def export_to(self, path):
        periodic = "imagem mínima" if self.data["unwrap"] else "coordenadas fornecidas"
        with Path(path).open("w",encoding="utf8",newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(("arquivo","coordenadas","ajuste RMSD/RMSF","observável","unidade","quadro","átomo","valor"))
            for label,(key,unit) in self.series.items():
                for i,value in enumerate(self.data[key]):
                    writer.writerow((Path(self.calc.source).name, periodic,
                                     "Kabsch" if self.data["align"] else "nenhum",label,unit,
                                     "" if key=="rmsf" else i+1, self.data["ids"][i] if key=="rmsf" else "", value))

    def save(self):
        path,_ = QFileDialog.getSaveFileName(self,"Exportar deslocamentos","","Tabela (*.csv)")
        if path:
            try:
                self.export_to(path)
            except OSError as error:
                self.note.setText(str(error))
