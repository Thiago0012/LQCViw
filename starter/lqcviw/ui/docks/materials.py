"""Interactive unit cell, Miller planes and partial pair distributions."""
import csv
from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFileDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton,
    QSpinBox, QVBoxLayout, QWidget,
)

from ...analysis.crystals import frame_cell, miller_section, supercell_size
from ...io.xyz import ELEMENTS


class CrystalPanel(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.calc = window.calculation
        layout = QVBoxLayout(self)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        row = QHBoxLayout()
        row.addWidget(QLabel("Plano de Miller"))
        self.indices = []
        for name in ("h", "k", "l"):
            box = QSpinBox()
            box.setRange(-99, 99)
            box.setValue(1)
            box.setAccessibleName(name)
            box.setPrefix(name + "  ")
            row.addWidget(box)
            self.indices.append(box)
            box.valueChanged.connect(self.update_plane)
        self.distance = QLabel()
        row.addWidget(self.distance, 1)
        layout.addLayout(row)
        rdf = QHBoxLayout()
        rdf.addWidget(QLabel("Distribuição radial"))
        self.species = []
        symbols = [ELEMENTS[n] for n in sorted(set(self.calc.atomic_numbers))]
        for i in range(2):
            box = QComboBox()
            box.addItems(symbols)
            box.setCurrentIndex(min(i, len(symbols) - 1))
            box.setAccessibleName("Espécie " + ("A", "B")[i])
            self.species.append(box)
            rdf.addWidget(box)
        self.radius = QDoubleSpinBox()
        self.radius.setDecimals(4)
        self.radius.setRange(0.0001, 10000)
        from ...analysis.dynamics import rdf_radius_limit
        self.radius.setValue(rdf_radius_limit(frame_cell(self.calc, window.frame)) * 0.98)
        self.radius.setSuffix(" Å")
        self.radius.setToolTip("Raio de corte em todos os quadros")
        rdf.addWidget(self.radius)
        self.bins = QSpinBox()
        self.bins.setRange(1, 10000)
        self.bins.setValue(80)
        self.bins.setSuffix(" intervalos")
        rdf.addWidget(self.bins)
        button = QPushButton("Calcular g(r)")
        button.clicked.connect(self.calculate)
        rdf.addWidget(button)
        rdf.addStretch()
        layout.addLayout(rdf)
        self.requirements = QLabel("A distribuição usa todos os quadros e requer periodicidade tridimensional. O corte deve caber na esfera de imagem mínima de cada quadro.")
        self.requirements.setWordWrap(True)
        layout.addWidget(self.requirements)
        shell = QPushButton("Coordenação periódica do sítio selecionado…")
        shell.setToolTip("Examina os vizinhos e suas imagens periódicas pelo método geométrico de Hoppe.")
        shell.clicked.connect(self.shell)
        actions = QHBoxLayout()
        actions.addWidget(shell)
        self.supercell_button = QPushButton("Construir supercélula…")
        self.supercell_button.clicked.connect(self.supercell_dialog)
        actions.addWidget(self.supercell_button)
        actions.addStretch()
        layout.addLayout(actions)
        layout.addStretch()
        self.sync_frame(window.frame)

    def supercell_dialog(self):
        self.window.stop_play()
        dialog = QDialog(self)
        dialog.setWindowTitle("Construir supercélula")
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("Coeficientes dos novos vetores na base (a, b, c) do quadro atual"))
        grid = QGridLayout()
        boxes = []
        for row in range(3):
            grid.addWidget(QLabel(("a′", "b′", "c′")[row]), row, 0)
            for col in range(3):
                box = QSpinBox()
                box.setRange(-128, 128)
                box.setValue(2 if col == row else 0)
                box.setAccessibleName(f"Vetor {row+1}, coeficiente {col+1}")
                grid.addWidget(box, row, col+1)
                boxes.append(box)
        layout.addLayout(grid)
        summary = QLabel()
        layout.addWidget(summary)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Salvar e abrir…")
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        def matrix():
            return np.array([box.value() for box in boxes]).reshape(3,3)

        def update_size():
            try:
                count = supercell_size(matrix(), len(self.calc.atom_ids))
            except ValueError as error:
                summary.setText(str(error))
                buttons.button(QDialogButtonBox.StandardButton.Save).setEnabled(False)
            else:
                summary.setText(f"Quadro {self.window.frame+1} · {count} sítios · {count // len(self.calc.atom_ids)} células")
                buttons.button(QDialogButtonBox.StandardButton.Save).setEnabled(True)

        for box in boxes:
            box.valueChanged.connect(update_size)
        update_size()
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.save_supercell(matrix())

    def save_supercell(self, transform):
        path, _ = QFileDialog.getSaveFileName(self, "Supercélula do quadro atual", "supercelula.vasp",
                                                     "VASP (*.vasp);;CIF (*.cif)")
        if path:
            destination = Path(path)
            self.window.start_job(self.calc.source, self.calc, self.window.frame,
                                  supercell_export=(transform, destination))

    def shell(self):
        from PySide6.QtWidgets import QInputDialog

        if len(self.window.selected) != 1:
            self.requirements.setText("Selecione um átomo na célula para calcular a coordenação do sítio.")
            return
        radius, ok = QInputDialog.getDouble(self, "Coordenação periódica", "Raio de busca (Å)", 10.0, 0.01, 50, 2)
        if ok:
            self.window.stop_play()
            self.window.start_job(self.calc.source, self.calc, self.window.frame,
                                  periodic_site=(self.window.selected[0] - 1, radius))

    def calculate(self):
        args = tuple(ELEMENTS.index(box.currentText()) for box in self.species)
        self.window.stop_play()
        self.window.start_job(self.calc.source, self.calc, rdf=(*args, self.radius.value(), self.bins.value()))

    def sync_frame(self, frame):
        self.cell = frame_cell(self.calc, frame)
        lengths = np.linalg.norm(self.cell, axis=1)
        axes = self.cell / lengths[:, None]
        angles = np.degrees(np.arccos(np.clip([axes[1] @ axes[2], axes[0] @ axes[2], axes[0] @ axes[1]], -1, 1)))
        group = self.calc.metadata.get("space_group_symbol")
        self.summary.setText("   ·   ".join([
            f"Quadro {frame + 1}", *(f"{k} {v:.4f} Å" for k, v in zip("abc", lengths)),
            *(f"{k} {v:.2f}°" for k, v in zip("αβγ", angles)),
            f"V {abs(np.linalg.det(self.cell)):.4f} Å³", *([f"Grupo {group}"] if group else [])
        ]))
        self.update_plane()

    def update_plane(self):
        indices = [box.value() for box in self.indices]
        try:
            d, level, vertices = miller_section(self.cell, indices)
        except ValueError as error:
            self.distance.setText(str(error))
            vertices = None
        else:
            self.distance.setText(f"d = {d:.6f} Å")
            self.distance.setToolTip(f"Seção exibida em coordenadas fracionárias: hu + kv + lw = {level}.")
        scene = self.window.viewer.scene
        scene.set_plane(vertices + scene.cell_origin if vertices is not None else None)
        scene.window.Render()


class PairDistribution(QWidget):
    def __init__(self, calc, args, result):
        super().__init__()
        a, b, self.radius, self.bins = args
        self.radii, self.values = result
        self.elements = (ELEMENTS[a], ELEMENTS[b])
        self.frames = len(calc.coords_angstrom)
        self.source = Path(calc.source).name
        layout = QVBoxLayout(self)
        bar = QHBoxLayout()
        self.note = QLabel(f"{self.source} · média de {self.frames} quadro(s) · corte {self.radius:g} Å")
        bar.addWidget(self.note, 1)
        button = QPushButton("Exportar CSV…")
        button.clicked.connect(self.save)
        bar.addWidget(button)
        layout.addLayout(bar)
        self.plot = pg.PlotWidget(background="w")
        self.plot.setLabel("bottom", "Distância entre átomos", units="Å")
        self.plot.setLabel("left", "g(r) · " + "–".join(self.elements))
        self.plot.plot(self.radii, self.values, pen=pg.mkPen("#235c89", width=2))
        layout.addWidget(self.plot)

    def export_to(self, path):
        with Path(path).open("w", encoding="utf8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["arquivo", "quadros", "elemento_A", "elemento_B", "r_corte_A", "intervalos", "centro_A", "g_AB"])
            for r, value in zip(self.radii, self.values):
                writer.writerow([self.source, self.frames, *self.elements, self.radius, self.bins, r, value])

    def save(self):
        path, _ = QFileDialog.getSaveFileName(self, "Exportar distribuição radial", "", "Tabela (*.csv)")
        if path:
            try:
                self.export_to(path)
            except OSError as error:
                self.note.setText(str(error))


class CoordinationPanel(QWidget):
    def __init__(self, window, record):
        from ...render.annotations import segments
        from PySide6.QtWidgets import QHeaderView, QTableWidget, QTableWidgetItem

        super().__init__()
        self.window, self.record = window, record
        self.calc = window.calculation
        calc = self.calc
        frame, center = record["frame"], record["center"]
        cell = frame_cell(calc, frame)
        coords = calc.coords_angstrom[frame]
        pairs = [(coords[center], coords[j] + np.asarray(shift) @ cell)
                 for j, shift, _, _ in record["neighbors"]]
        self.actor = segments(pairs, (0.16, 0.55, 0.62), dashed=True)
        self.scene = window.viewer.scene
        self.scene.renderer.AddActor(self.actor)
        self.scene.window.Render()
        layout = QVBoxLayout(self)
        row = QHBoxLayout()
        self.summary = QLabel(
            f"{ELEMENTS[calc.atomic_numbers[center]]}{center + 1} · quadro {frame + 1} · "
            f"ECoN {record['econ']:.4f} · {len(pairs)} imagens com peso > 0,2 · corte {record['cutoff']:g} Å"
        )
        self.summary.setWordWrap(True)
        row.addWidget(self.summary, 1)
        button = QPushButton("Exportar CSV…")
        button.clicked.connect(self.save)
        row.addWidget(button)
        layout.addLayout(row)
        table = QTableWidget(len(pairs), 4)
        table.setHorizontalHeaderLabels(["Sítio vizinho", "Imagem (i, j, k)", "Distância (Å)", "Peso de Hoppe"])
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        for i, (j, shift, d, weight) in enumerate(record["neighbors"]):
            for col, value in enumerate((f"{ELEMENTS[calc.atomic_numbers[j]]}{j+1}", str(shift), f"{d:.6f}", f"{weight:.6f}")):
                table.setItem(i, col, QTableWidgetItem(value))
        layout.addWidget(table)

    def sync_frame(self, frame):
        self.actor.SetVisibility(frame == self.record["frame"])

    def detach(self):
        self.scene.renderer.RemoveActor(self.actor)
        self.scene.window.Render()

    def export_to(self, path):
        r = self.record
        with Path(path).open("w", encoding="utf8", newline="") as stream:
            out = csv.writer(stream)
            out.writerow(("arquivo", "quadro", "centro", "vizinho", "i", "j", "k", "distância_A",
                          "peso_Hoppe", "ECoN", "corte_A"))
            for j, shift, d, weight in r["neighbors"]:
                out.writerow((Path(self.calc.source).name, r["frame"]+1, r["center"]+1, j+1,
                              *shift, d, weight, r["econ"], r["cutoff"]))

    def save(self):
        path, _ = QFileDialog.getSaveFileName(self, "Exportar vizinhança periódica", "", "Tabela (*.csv)")
        if path:
            try:
                self.export_to(path)
            except OSError as error:
                self.summary.setText(str(error))
