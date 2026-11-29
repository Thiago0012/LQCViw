"""Second, independently navigable view pinned to a molecular geometry."""

import csv
from pathlib import Path

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QPushButton, QHBoxLayout, QVBoxLayout, QWidget

from ..viewer import Viewer
from ...analysis.geometry import kabsch_alignment
from ...io.xyz import ELEMENTS


class ReferenceView(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.calc = window.calculation
        self.frame = window.frame
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        bar = QHBoxLayout()
        self.title = QLabel(
            f"Referência · {Path(self.calc.source).name} · {self.frame + 1}"
        )
        self.title.setTextFormat(Qt.TextFormat.PlainText)
        self.title.setWordWrap(True)
        bar.addWidget(self.title, 1)
        dismiss = QPushButton("Fechar")
        dismiss.clicked.connect(window.close_reference)
        bar.addWidget(dismiss)
        layout.addLayout(bar)
        self.viewer = Viewer(self)
        layout.addWidget(self.viewer, 1)
        scene = self.viewer.scene
        scene.mdl_aromatic = self.calc.engine == "MDL V2000" or self.calc.metadata.get(
            "mdl_aromatic", False
        )
        scene.show(
            self.calc.atomic_numbers,
            self.calc.coords_angstrom[self.frame],
            window.current_bonds,
            self.calc.atom_ids,
        )
        self.viewer.picked.connect(self.select_reference)
        self.info = QLabel()
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.export = QPushButton("Exportar deslocamentos alinhados…")
        self.export.clicked.connect(
            lambda: window._save(
                "Deslocamentos entre geometrias", "CSV (*.csv)", self.save
            )
        )
        layout.addWidget(self.export)
        self.mobile_key = None
        self.update_mobile()

    def update_mobile(self):
        mobile = self.window.calculation
        if mobile is None:
            return
        key = (mobile.id, self.window.frame)
        if key == self.mobile_key:
            return
        self.mobile_key = key
        self.displacements = None
        if any(mobile.metadata.get("pbc", ())) or not np.array_equal(
            self.calc.atomic_numbers, mobile.atomic_numbers
        ):
            self.info.setText(
                "Comparação visual. O RMSD requer moléculas com elementos na mesma ordem."
            )
        else:
            ref = self.calc.coords_angstrom[self.frame]
            aligned, rmsd = kabsch_alignment(
                ref, mobile.coords_angstrom[self.window.frame]
            )
            self.displacements = aligned - ref
            self.info.setText(
                f"RMSD {rmsd:.5f} Å · Kabsch, mesma ordem de átomos · quadro ativo {self.window.frame + 1}"
            )
        self.export.setEnabled(self.displacements is not None)

    def select_reference(self, atom):
        self.viewer.scene.annotate([atom])
        if self.displacements is not None:
            self.window.selected = [atom]
            self.window.describe()
            self.info.setText(
                f"{ELEMENTS[self.calc.atomic_numbers[atom - 1]]}{atom} · deslocamento após alinhamento "
                f"{np.linalg.norm(self.displacements[atom - 1]):.5f} Å · quadro ativo {self.window.frame + 1}"
            )

    def save(self, path):
        if self.displacements is None:
            raise ValueError("As geometrias não têm correspondência por índice.")
        if Path(path).resolve() == Path(self.calc.source).resolve():
            raise ValueError("Escolha um destino diferente do arquivo de referência.")
        with Path(path).open("w", newline="", encoding="utf8") as out:
            writer = csv.writer(out)
            writer.writerow(
                (
                    "referência",
                    "quadro_referência",
                    "arquivo_ativo",
                    "quadro_ativo",
                    "ID",
                    "elemento",
                    "dx_Å",
                    "dy_Å",
                    "dz_Å",
                    "deslocamento_Å",
                )
            )
            for i, (z, delta) in enumerate(
                zip(self.calc.atomic_numbers, self.displacements), 1
            ):
                writer.writerow(
                    (
                        Path(self.calc.source).name,
                        self.frame + 1,
                        Path(self.window.calculation.source).name,
                        self.window.frame + 1,
                        i,
                        ELEMENTS[z],
                        *delta,
                        np.linalg.norm(delta),
                    )
                )
