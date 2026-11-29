"""Inspect the local Critic2 report and locate a critical point on the molecular scene."""
import csv
from pathlib import Path

from PySide6.QtWidgets import (QAbstractItemView, QFileDialog, QHBoxLayout, QLabel, QPushButton,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)
from vtkmodules.vtkFiltersSources import vtkSphereSource
from vtkmodules.vtkRenderingCore import vtkActor, vtkPolyDataMapper
from ...render.annotations import label


class CriticalPoints(QWidget):
    def __init__(self, window, result):
        super().__init__()
        self.scene = window.viewer.scene
        self.calc = window.calculation
        self.result = result
        self.markers = []
        layout = QVBoxLayout(self)
        bar = QHBoxLayout()
        self.note = QLabel(f"Critic2 {result['version']} · {result['file']} · densidade em grade. "
                           "A discretização pode gerar pontos espúrios; confira a convergência da grade.")
        self.note.setWordWrap(True)
        bar.addWidget(self.note, 1)
        save = QPushButton("Exportar pontos…")
        save.clicked.connect(self.save)
        bar.addWidget(save)
        layout.addLayout(bar)
        self.table = QTableWidget(len(result["rows"]), 9)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setHorizontalHeaderLabels(["CP", "Posto", "Assinatura", "x (Å)", "y (Å)", "z (Å)",
                                            "ρ (e/bohr³)", "∇²ρ (e/bohr⁵)", "|∇ρ| (e/bohr⁴)"])
        for i, row in enumerate(result["rows"]):
            for j, value in enumerate(row):
                self.table.setItem(i, j, QTableWidgetItem(f"{value:.6g}"))
        self.table.resizeColumnsToContents()
        layout.addWidget(self.table)
        self.table.currentCellChanged.connect(self.locate)

    def detach(self):
        for actor in self.markers:
            self.scene.renderer.RemoveViewProp(actor)
        self.markers.clear()
        self.scene.window.Render()

    def locate(self, row, *_):
        self.detach()
        if row < 0:
            return
        cp = self.result["rows"][row]
        point = cp[3:6]
        sphere = vtkSphereSource()
        sphere.SetCenter(*point)
        sphere.SetRadius(.105)
        sphere.SetThetaResolution(20)
        sphere.SetPhiResolution(16)
        mapper = vtkPolyDataMapper()
        mapper.SetInputConnection(sphere.GetOutputPort())
        actor = vtkActor()
        actor.SetMapper(mapper)
        actor.GetProperty().SetColor(.61, .19, .7)
        actor.PickableOff()
        caption = label(point, f"CP {cp[0]} ({cp[1]}, {cp[2]:+d})", True)
        self.markers = [actor, caption]
        for item in self.markers:
            self.scene.renderer.AddViewProp(item)
        self.scene.window.Render()

    def save(self):
        path, _ = QFileDialog.getSaveFileName(self, "Exportar pontos críticos", "", "CSV (*.csv)")
        if path:
            try:
                if Path(path).resolve() == Path(self.calc.source).resolve():
                    raise ValueError("Escolha um destino diferente da densidade.")
                with Path(path).open("w", newline="", encoding="utf-8") as stream:
                    out = csv.writer(stream)
                    out.writerow(["arquivo", "sha256_CUBE", "critic2", "cp", "posto", "assinatura", "x_A", "y_A",
                                  "z_A", "rho_e_bohr3", "laplaciano_e_bohr5", "gradiente_e_bohr4"])
                    for row in self.result["rows"]:
                        out.writerow([self.result["file"], self.result["sha256"], self.result["version"], *row])
            except (OSError, ValueError) as error:
                self.note.setText(str(error))
