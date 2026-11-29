"""Plots with explicit point-to-frame mappings from the computational output."""

import csv
from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...analysis.thermo import relative_eh
from .plot_selection import clicked_point


def curves(calc, convergence=False):
    rows = calc.metadata.get("geometry_steps", [])
    props = calc.properties
    series = {}
    if convergence:
        for row in rows:
            for name, (value, limit, _) in row["criteria"].items():
                if limit > 0:
                    series.setdefault(name, []).append((row["frame"] + 1, abs(value) / limit, row["frame"]))
        return series, "|valor| / limite", "", "Quadro"
    if "orca_neb_profile" in calc.metadata:
        points = [
            (row["image"], row["relative_kcal_mol"], row["frame"])
            for row in calc.metadata["orca_neb_profile"]
        ]
        return (
            {"NEB · ORCA": points},
            "Energia relativa ao reagente",
            "kcal/mol",
            "Imagem NEB (ORCA)",
        )
    if "nebenergies" in props:
        values = props["nebenergies"]["value"]
        return (
            {"NEB · última banda": [(i + 1, e - values[0], i) for i, e in enumerate(values)]},
            "Energia relativa à imagem inicial",
            "eV",
            "Imagem NEB",
        )
    if "conformerenergies" in props:
        values = props["conformerenergies"]["value"]
        energies = relative_eh(values, int(np.argmin(values)))
        return (
            {"CREST": [(i + 1, e, i) for i, e in enumerate(energies)]},
            "Energia relativa ao mínimo",
            "kcal/mol",
            "Confôrmero",
        )
    if "scanenergies" in props:
        values = props["scanenergies"]["value"]
        indexes = calc.metadata.get("scan_frames", [None] * len(values))
        return (
            {"SCAN": [(i + 1, e, indexes[i]) for i, e in enumerate(values) if e is not None]},
            "Energia do SCAN",
            "eV",
            "Ponto do SCAN",
        )
    has_irc = any("irc" in row for row in rows)
    for row in rows:
        irc = row.get("irc")
        if irc:
            label = f"IRC {irc['direction']} · caminho {irc['path']}"
            x, energy = irc["point"], row.get("irc_energy_Eh")
        elif has_irc:
            continue
        else:
            label, x, energy = (
                row.get("energy_origin"),
                row["frame"] + 1,
                row.get("energy_Eh"),
            )
        if energy is not None:
            series.setdefault(label, []).append((x, energy, row["frame"]))
    if has_irc:
        for points in series.values():
            points.sort()
    if series:
        return (
            series,
            "Energia eletrônica",
            "Eh",
            "Ponto IRC" if any(s.startswith("IRC") for s in series) else "Quadro",
        )
    values = props.get("scfenergies", {}).get("value", [])
    if values:
        series["SCF · sem vínculo de geometria"] = [
            (i + 1, e, None) for i, e in enumerate(values) if e is not None
        ]
    return series, "Energia SCF", "eV", "Resultado SCF"


class FramePlot(QWidget):
    frame_requested = Signal(int)

    def __init__(self, calc, frame, convergence=False):
        super().__init__()
        self.series, self.ylabel, self.unit, self.xlabel = curves(calc, convergence)
        if not self.series:
            raise ValueError("A série solicitada está indisponível neste arquivo.")
        self.frame = frame
        self.convergence = convergence
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        bar = QHBoxLayout()
        self.choose = QComboBox()
        self.choose.addItems(self.series)
        bar.addWidget(self.choose)
        self.note = QLabel()
        bar.addWidget(self.note, 1)
        button = QPushButton("Exportar…")
        button.clicked.connect(self.export_dialog)
        bar.addWidget(button)
        layout.addLayout(bar)
        self.plot = pg.PlotWidget(background="w")
        for side in ("bottom", "left"):
            self.plot.getAxis(side).setTextPen("#233a54")
            self.plot.getAxis(side).enableAutoSIPrefix(False)
        self.plot.setLabel("bottom", self.xlabel)
        self.plot.setLabel("left", self.ylabel, units=self.unit or None)
        layout.addWidget(self.plot)
        self.choose.currentTextChanged.connect(self.draw)
        self.draw(self.choose.currentText())

    def draw(self, name):
        self.plot.clear()
        self.points = self.series[name]
        x, y, frames = zip(*self.points)
        self.line = self.plot.plot(x, y, pen=pg.mkPen("#3465a4", width=1.5))
        self.scatter = pg.ScatterPlotItem(x=x, y=y, data=frames, size=9, brush="#2463a6", pen=None)
        self.scatter.sigClicked.connect(self.point_clicked)
        self.plot.addItem(self.scatter)
        if self.convergence:
            self.plot.addItem(pg.InfiniteLine(pos=1, angle=0, pen=pg.mkPen("#9e4230")))
        self.marker = pg.ScatterPlotItem(size=14, brush=None, pen=pg.mkPen("#cf5f10", width=2))
        self.plot.addItem(self.marker)
        self.note.setText(
            "Clique em um ponto para abrir a geometria."
            if any(f is not None for f in frames)
            else "Correspondência entre pontos e geometrias indisponível."
        )
        self.sync_frame(self.frame)

    def select_sample(self, index):
        self.point_clicked(self.scatter, [self.scatter.points()[index]])

    def point_clicked(self, item, points, event=None):
        point = clicked_point(item, points, event)
        if point is None:
            return
        frame = point.data()
        if frame is None:
            pos = point.pos()
            self.note.setText(f"{self.xlabel} {pos.x():g} · {pos.y():g} {self.unit} · geometria indisponível")
            self.marker.setData([pos.x()], [pos.y()])
        else:
            self.note.setText("Geometria correspondente selecionada.")
            self.frame_requested.emit(int(frame))

    def sync_frame(self, frame):
        self.frame = frame
        if not any(f == frame for _, _, f in self.points):
            for name, points in self.series.items():
                if any(f == frame for _, _, f in points):
                    self.choose.setCurrentText(name)
                    break
        matches = [(x, y) for x, y, f in self.points if f == frame]
        self.marker.setData([p[0] for p in matches], [p[1] for p in matches])

    def export_to(self, target):
        suffix = Path(target).suffix.lower()
        if suffix == ".csv":
            with Path(target).open("w", newline="", encoding="utf8") as out:
                writer = csv.writer(out)
                writer.writerow(
                    [
                        "série",
                        self.xlabel,
                        self.ylabel,
                        self.unit or "adimensional",
                        "quadro (base 1)",
                    ]
                )
                for name, points in self.series.items():
                    for x, y, f in points:
                        writer.writerow([name, x, y, self.unit or "1", "" if f is None else f + 1])
        elif suffix in (".svg", ".png"):
            from pyqtgraph.exporters import ImageExporter, SVGExporter

            (SVGExporter if suffix == ".svg" else ImageExporter)(self.plot.plotItem).export(str(target))
        else:
            raise ValueError("use uma extensão CSV, SVG ou PNG")

    def export_dialog(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Exportar perfil", "", "Tabela (*.csv);;Vetor (*.svg);;Imagem (*.png)"
        )
        if path:
            try:
                self.export_to(path)
            except (OSError, ValueError) as err:
                self.note.setText(str(err))
