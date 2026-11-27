"""Interactive mechanism and trajectory analysis tied to the molecular scene."""

import csv
from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QInputDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ...analysis.reaction import bond_crossings, measure_path, reaction_profile, relative_path_energies
from ...io.input_writer import write_xyz


class ReactionPanel(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window, self.calc = window, window.calculation
        self.profile = reaction_profile(self.calc)
        self.points = self.profile["points"]
        self.index = None
        self.frame_indices = {
            row["frame"]: i for i, row in enumerate(self.points) if row["frame"] is not None
        }
        self.order = list(self.frame_indices.values())
        self.series = {}
        self.crossings = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        converged = self.profile["convergence"]
        states = " · ".join(f"{name.capitalize()}: {state}" for name, state in converged.items())
        self.summary.setText(" · ".join(filter(None, [self.profile["kind"], states, *self.profile["notes"]])))
        layout.addWidget(self.summary)

        controls = QHBoxLayout()
        self.observable = QComboBox()
        self.reference = QComboBox()
        self.reference.setToolTip("Ponto usado como referência da energia eletrônica relativa")
        controls.addWidget(self.observable, 2)
        controls.addWidget(self.reference, 1)
        for label, action in (
            ("Medir seleção", self.add_measure),
            ("Acompanhar ligação…", self.add_bond),
            ("Exportar…", self.export_dialog),
        ):
            button = QPushButton(label)
            button.clicked.connect(action)
            controls.addWidget(button)
        layout.addLayout(controls)

        playback = QHBoxLayout()
        for label, delta in (("Anterior", -1), ("Próximo", 1)):
            button = QPushButton(label)
            button.clicked.connect(lambda checked=False, d=delta: self.step(d))
            button.setEnabled(bool(self.order))
            playback.addWidget(button)
        self.play = QPushButton("Reproduzir")
        self.play.clicked.connect(self.toggle_play)
        self.play.setEnabled(len(self.order) > 1)
        playback.addWidget(self.play)
        self.rate = QSpinBox()
        self.rate.setRange(1, 15)
        self.rate.setValue(5)
        self.rate.setSuffix(" quadros/s")
        playback.addWidget(self.rate)
        self.structure = QPushButton("Salvar estrutura…")
        self.structure.clicked.connect(self.save_dialog)
        playback.addWidget(self.structure)
        self.note = QLabel()
        self.note.setWordWrap(True)
        playback.addWidget(self.note, 1)
        layout.addLayout(playback)

        self.timer = QTimer(self)
        self.timer.timeout.connect(lambda: self.step(1, playback=True))
        self.rate.valueChanged.connect(lambda fps: self.timer.setInterval(round(1000 / fps)))
        self.timer.setInterval(200)
        self.plot = pg.PlotWidget(background="w")
        for side in ("bottom", "left"):
            axis = self.plot.getAxis(side)
            axis.enableAutoSIPrefix(False)
            axis.setTextPen("#233a54")
        self.plot.setLabel("bottom", "Ponto no caminho")
        layout.addWidget(self.plot, 1)
        if self.points:
            self.register_curves()
        self.observable.currentTextChanged.connect(self.draw)
        self.reference.currentIndexChanged.connect(self.ref_changed)
        self.index = self.frame_indices.get(window.frame, self.profile.get("ts"))
        if self.index is None and self.points:
            self.index = 0
        self.draw(self.observable.currentText())
        self.update_note()

    def register_curves(self):
        energies = [r.get("energy_Eh") for r in self.points]
        available = [i for i, e in enumerate(energies) if e is not None]
        if available:
            for i in available:
                row = self.points[i]
                annotation = " · TS" if self.profile.get("ts") == i else ""
                self.reference.addItem(f"Referência: ponto {row['step']}{annotation}", i)
            if self.profile.get("ts") in available:
                self.reference.setCurrentIndex(available.index(self.profile["ts"]))
            self.register(
                "Energia eletrônica relativa",
                "kcal/mol",
                relative_path_energies(self.points, self.reference.currentData()),
            )
            self.register("Energia eletrônica absoluta", "Eh", energies)
        else:
            self.reference.setEnabled(False)
        for title, field, unit in (
            ("Energia reportada no XYZ", "reported_energy", "unidade não indicada"),
            ("Gradiente máximo", "max_gradient", "Eh/bohr"),
            ("Gradiente RMS", "rms_gradient", "Eh/bohr"),
            ("Comprimento cartesiano acumulado", "cartesian_path", "Å"),
        ):
            values = [r.get(field) for r in self.points]
            if any(x is not None for x in values):
                self.register(title, unit, values)
        for i, monitor in enumerate(self.profile["monitors"]):
            self.register(monitor["label"], monitor["unit"], [r["monitored"][i] for r in self.points])

    def register(self, label, unit, values):
        if label not in self.series:
            self.series[label] = unit, values
            self.observable.addItem(label)

    def ref_changed(self, _index):
        if self.reference.currentData() is not None:
            self.series["Energia eletrônica relativa"] = (
                "kcal/mol",
                relative_path_energies(self.points, self.reference.currentData()),
            )
            self.observable.setCurrentText("Energia eletrônica relativa")
            self.draw(self.observable.currentText())

    def draw(self, name):
        self.plot.clear()
        if name not in self.series:
            return
        unit, values = self.series[name]
        self.plot.setLabel("left", name, units=unit)
        x = [row["step"] for row in self.points]
        curve = [v if v is not None else np.nan for v in values]
        self.plot.plot(x, curve, connect="finite", pen=pg.mkPen("#285e95", width=1.4))
        self.scatter = pg.ScatterPlotItem(
            [
                {
                    "pos": (row["step"], val),
                    "data": i,
                    "symbol": "d" if row.get("role") == "TS" else "o",
                    "size": 13 if row.get("role") == "TS" else 8,
                    "brush": "#8f501b"
                    if row.get("role") == "TS"
                    else "#2273ae"
                    if row["frame"] is not None
                    else "#7f858d",
                }
                for i, (row, val) in enumerate(zip(self.points, values))
                if val is not None
            ],
            pen=None,
        )
        self.scatter.sigClicked.connect(self.points_clicked)
        self.plot.addItem(self.scatter)
        if name in self.crossings:
            cutoff, events = self.crossings[name]
            self.plot.addLine(y=cutoff, pen=pg.mkPen("#79502d", width=1.3))
            for index in events:
                self.plot.addLine(x=self.points[index]["step"], pen=pg.mkPen("#cfbf99", width=1))
        self.marker = pg.ScatterPlotItem(size=16, brush=None, pen=pg.mkPen("#d17a19", width=2))
        self.plot.addItem(self.marker)
        self.mark()
        self.update_note()

    def mark(self):
        name = self.observable.currentText()
        if self.index is None or name not in self.series:
            return
        value = self.series[name][1][self.index]
        self.marker.setData(
            [] if value is None else [self.points[self.index]["step"]], [] if value is None else [value]
        )

    def points_clicked(self, _item, spots, _event=None):
        if spots:
            self.pause()
            self.select(int(spots[0].data()))

    def select(self, index):
        if not 0 <= index < len(self.points):
            return
        self.index = index
        self.mark()
        self.update_note()
        frame = self.points[index]["frame"]
        if frame is not None:
            self.window.go_frame(frame)

    def sync_frame(self, frame):
        idx = self.frame_indices.get(frame)
        if idx is not None:
            self.index = idx
            self.mark()
            self.update_note()

    def update_note(self):
        if self.index is None:
            self.structure.setEnabled(False)
            self.note.setText("Nenhum ponto aceito com perfil disponível.")
            return
        row = self.points[self.index]
        details = [f"Ponto {row['step']}", row.get("role"), row.get("direction")]
        frame = row["frame"]
        details.append("Geometria indisponível" if frame is None else f"Quadro {frame + 1}")
        unit, values = self.series.get(self.observable.currentText(), ("", []))
        if values and values[self.index] is not None:
            details.append(f"{values[self.index]:.9g} {unit}")
        if self.observable.currentText() in self.crossings:
            cutoff, events = self.crossings[self.observable.currentText()]
            details.append(events.get(self.index, f"Limiar geométrico {cutoff:g} Å"))
        self.note.setText(" · ".join(part for part in details if part))
        self.structure.setEnabled(frame is not None)

    def step(self, delta, *, playback=False):
        if self.window.closed or self.window.jobs or not self.order:
            return
        if self.index in self.order:
            i = self.order.index(self.index) + delta
        else:
            i = 0 if delta > 0 else len(self.order) - 1
        if playback and i == len(self.order):
            self.pause()
            return
        self.select(self.order[max(0, min(i, len(self.order) - 1))])

    def toggle_play(self):
        if self.timer.isActive():
            self.pause()
            return
        if self.index not in self.order or self.index == self.order[-1]:
            self.select(self.order[0])
        self.timer.start()
        self.play.setText("Pausar")

    def hideEvent(self, event):
        self.pause()
        super().hideEvent(event)

    def pause(self):
        self.timer.stop()
        self.play.setText("Reproduzir")

    def add_measure(self):
        try:
            name, unit, values = measure_path(self.calc, self.points, self.window.selected)
        except ValueError as error:
            self.note.setText(str(error))
            return
        if not any(v is not None for v in values):
            self.note.setText("Nenhuma geometria permite calcular esta medida.")
            return
        self.register(name, unit, values)
        if len(self.window.selected) == 2:
            from ...model.abp import PAIR_EVIDENCE, geometric_score

            key = tuple(sorted(int(self.calc.atomic_numbers[i - 1]) for i in self.window.selected))
            if key in PAIR_EVIDENCE:
                lo, hi, _, _ = PAIR_EVIDENCE[key]
                scores = [None if v is None else float(geometric_score(v, lo, hi)) for v in values]
                self.register("C geom. ABP · " + name.removeprefix("Distância "), "1", scores)
        self.observable.setCurrentText(name)

    def add_bond(self):
        if len(self.window.selected) != 2:
            self.note.setText("Selecione dois átomos para acompanhar a distância da ligação.")
            return
        name, unit, values = measure_path(self.calc, self.points, self.window.selected)
        if not any(v is not None for v in values):
            self.note.setText("Nenhuma geometria permite acompanhar esta ligação.")
            return
        label = "Ligação " + name.removeprefix("Distância ")
        initial = next(v for v in values if v is not None)
        cutoff, ok = QInputDialog.getDouble(self, label, "Limiar geométrico (Å)", initial, 0.01, 100.0, 3)
        if ok:
            self.crossings[label] = cutoff, dict(bond_crossings(values, cutoff))
            self.register(label, unit, values)
            self.observable.setCurrentText(label)
            self.draw(label)

    def export_to(self, path):
        suffix = Path(path).suffix.lower()
        if suffix == ".csv":
            with Path(path).open("w", newline="", encoding="utf8") as out:
                writer = csv.writer(out)
                headers = [f"{name} ({unit})" for name, (unit, _) in self.series.items()]
                writer.writerow(
                    [
                        "ponto",
                        "papel",
                        "ramo",
                        "quadro",
                        "origem",
                        "arquivo",
                        "quadro de origem",
                        "referência relativa",
                        *headers,
                    ]
                )
                for i, row in enumerate(self.points):
                    writer.writerow(
                        [
                            row["step"],
                            row.get("role"),
                            row.get("direction"),
                            row["frame"] + 1 if row["frame"] is not None else None,
                            row.get("origin") or self.profile["source"],
                            Path(row.get("source", self.calc.source)).name,
                            row.get("native_frame"),
                            self.points[self.reference.currentData()]["step"]
                            if self.reference.currentData() is not None
                            else None,
                            *(values[i] for _, values in self.series.values()),
                        ]
                    )
        elif suffix in {".svg", ".png"}:
            from pyqtgraph.exporters import ImageExporter, SVGExporter

            (SVGExporter if suffix == ".svg" else ImageExporter)(self.plot.plotItem).export(str(path))
        else:
            raise ValueError("Escolha CSV, SVG ou PNG.")

    def export_dialog(self):
        name, _ = QFileDialog.getSaveFileName(
            self, "Exportar caminho", "", "CSV (*.csv);;SVG (*.svg);;PNG (*.png)"
        )
        if name:
            try:
                self.export_to(name)
            except (OSError, ValueError) as error:
                self.note.setText(str(error))

    def save_dialog(self):
        if self.index is None:
            return
        frame = self.points[self.index]["frame"]
        if frame is not None:
            name, _ = QFileDialog.getSaveFileName(self, "Salvar geometria do ponto", "", "XYZ (*.xyz)")
            if name:
                try:
                    write_xyz(name, self.calc, frame)
                except (OSError, ValueError) as error:
                    self.note.setText(str(error))


class MechanismComparison(QWidget):
    """Overlay electronic profiles relative to each path's own first energy."""

    def __init__(self, window, calculations):
        super().__init__()
        self.window = window
        self.calculations = calculations
        layout = QVBoxLayout(self)
        self.note = QLabel("Cada caminho usa sua primeira energia como zero e passos normalizados de 0 a 1.")
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        graph = pg.PlotWidget(background="w")
        graph.addLegend()
        graph.setLabel("bottom", "Posição ordinal normalizada no caminho")
        graph.setLabel("left", "Energia eletrônica relativa do próprio caminho", units="kcal/mol")
        for side in ("bottom", "left"):
            graph.getAxis(side).setTextPen("#233a54")
        for calc, color in zip(calculations, ("#3068a8", "#ad5024")):
            profile = reaction_profile(calc)
            points = profile["points"]
            available = [i for i, p in enumerate(points) if p["energy_Eh"] is not None]
            if len(available) < 2:
                raise ValueError("Cada mecanismo deve conter ao menos duas energias eletrônicas com unidade.")
            x = np.linspace(0, 1, len(points))
            y = relative_path_energies(points, available[0])
            graph.plot(
                x,
                [value if value is not None else np.nan for value in y],
                connect="finite",
                name=Path(calc.source).name,
                pen=pg.mkPen(color, width=1.5),
            )
            marks = pg.ScatterPlotItem(
                x=x[available], y=[y[i] for i in available], data=available, brush=color, size=9, pen=None
            )
            marks.sigClicked.connect(lambda _item, spots, _event, c=calc, p=points: self.pick(c, p, spots))
            graph.addItem(marks)
        layout.addWidget(graph)

    def pick(self, calc, points, spots):
        if not spots:
            return
        index = int(spots[0].data())
        frame = points[index]["frame"]
        if frame is None:
            self.note.setText(
                f"{Path(calc.source).name} · ponto {points[index]['step']} · geometria indisponível."
            )
        else:
            self.window.start_job(calc.source, calc, frame, tree_action=("reaction_point", index))
