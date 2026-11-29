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
    if calc.metadata.get("unwrapped"):
        mode.setCurrentIndex(mode.findData("raw"))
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


class VelocityCorrelation(QWidget):
    def __init__(self, window, data):
        super().__init__()
        from PySide6.QtWidgets import QSpinBox

        self.window, self.data = window, data
        self.calc = window.calculation
        self.lag = 0
        layout = QVBoxLayout(self)
        self.plot = pg.PlotWidget(background="w")
        self.series = {"VACF": ("values", "Å²/ps²"),
                       "Integral de Green–Kubo (3D)": ("running_gk", "Å²/ps")}
        if "msd_multi" in data:
            self.series["MSD com múltiplas origens"] = ("msd_multi", "Å²")
        self.observable = QComboBox()
        self.observable.addItems(self.series)
        layout.addWidget(self.observable)
        self.plot.setLabel("bottom", "Defasagem", units="ps")
        for side in ("left", "bottom"):
            self.plot.getAxis(side).enableAutoSIPrefix(False)
        self.curve = self.plot.plot(pen=pg.mkPen("#255f80", width=2))
        self.cursor = self.plot.addLine(x=0, pen=pg.mkPen("#b56426"))
        self.plot.scene().sigMouseClicked.connect(self.clicked)
        layout.addWidget(self.plot, 1)
        row = QHBoxLayout()
        row.addWidget(QLabel("Quadro de origem para inspeção"))
        self.origin = QSpinBox()
        self.origin.setRange(1, len(data["values"]))
        self.origin.valueChanged.connect(self.inspect)
        row.addWidget(self.origin)
        self.note = QLabel()
        row.addWidget(self.note, 1)
        export = QPushButton("Exportar VACF…")
        export.clicked.connect(self.save)
        row.addWidget(export)
        layout.addLayout(row)
        self.observable.currentTextChanged.connect(self.draw)
        self.draw(self.observable.currentText())

    def draw(self, label):
        key, unit = self.series[label]
        self.plot.setLabel("left", label, units=unit)
        self.curve.setData(self.data["lag_ps"], self.data[key])
        self.plot.enableAutoRange()
        self.note.setText("Integral até a defasagem indicada · verifique equilíbrio, deriva e platô."
                          if key == "running_gk" else f"{len(self.data['ids'])} átomos · média sobre todas as origens")

    def clicked(self, event):
        from PySide6.QtCore import Qt

        view = self.plot.getViewBox()
        if event.button() == Qt.MouseButton.LeftButton and view.sceneBoundingRect().contains(event.scenePos()):
            x = view.mapSceneToView(event.scenePos()).x()
            self.select_lag(int(np.argmin(np.abs(self.data["lag_ps"] - x))))

    def select_lag(self, lag):
        self.lag = lag
        self.origin.blockSignals(True)
        self.origin.setMaximum(int(self.data["origins"][lag]))
        self.origin.blockSignals(False)
        self.cursor.setValue(self.data["lag_ps"][lag])
        self.inspect()

    def inspect(self):
        end = self.origin.value() + self.lag
        self.note.setText(f"Média de {self.data['origins'][self.lag]} origens · exemplo {self.origin.value()} → {end}")
        self.window.go_frame(end - 1)

    def save(self):
        path, _ = QFileDialog.getSaveFileName(self, "Exportar autocorrelação", "", "CSV (*.csv)")
        if path:
            try:
                if Path(path).resolve() == Path(self.calc.source).resolve():
                    raise ValueError("Escolha um destino diferente da trajetória.")
                with Path(path).open("w", encoding="utf-8", newline="") as stream:
                    out = csv.writer(stream)
                    has_msd = "msd_multi" in self.data
                    out.writerow(["arquivo", "ids_lammps", "lag_ps", "origens", "vacf_A2_ps2", "integral_GK_3D_A2_ps"]
                                 + (["msd_multiorigem_A2"] if has_msd else []))
                    original_ids = self.calc.metadata["lammps_atom_ids"]
                    selection = " ".join(str(original_ids[i-1]) for i in self.data["ids"])
                    for i, lag in enumerate(self.data["lag_ps"]):
                        out.writerow([Path(self.calc.source).name, selection, lag, self.data["origins"][i],
                                      self.data["values"][i], self.data["running_gk"][i]]
                                     + ([self.data["msd_multi"][i]] if has_msd else []))
            except (ValueError, OSError) as error:
                self.note.setText(str(error))
