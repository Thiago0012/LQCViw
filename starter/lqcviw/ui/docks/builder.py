"""A transactional molecular editor with a live VTK preview."""

from pathlib import Path
from tempfile import TemporaryDirectory
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QFileDialog,
    QMenu,
)
import numpy as np

from ...editor.builder import Draft
from ...io.input_writer import write_input, write_mol, write_xyz
from ...io.xyz import ELEMENTS
from ..viewer import Viewer


def periodic_table(parent):
    dialog = QDialog(parent)
    dialog.setWindowTitle("Tabela periódica")
    grid = QGridLayout(dialog)
    rows = [
        [1] + [None] * 16 + [2],
        [3, 4] + [None] * 10 + list(range(5, 11)),
        [11, 12] + [None] * 10 + list(range(13, 19)),
        list(range(19, 37)),
        list(range(37, 55)),
        [55, 56, 57] + list(range(72, 87)),
        [87, 88, 89] + list(range(104, 119)),
        [None] * 3 + list(range(58, 72)),
        [None] * 3 + list(range(90, 104)),
    ]
    chosen = []

    def select(z):
        chosen.append(z)
        dialog.accept()

    for row, elements in enumerate(rows):
        for col, z in enumerate(elements):
            if z:
                button = QPushButton(ELEMENTS[z])
                button.setFixedWidth(37)
                button.setToolTip(f"Z = {z}")
                button.clicked.connect(lambda _, z=z: select(z))
                grid.addWidget(button, row, col)
    return chosen[0] if dialog.exec() and chosen else None


class Builder(QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.calc = window.calculation
        self.frame = window.frame if self.calc is not None else 0
        self.draft = Draft.from_frame(
            self.calc, self.frame, window.current_bonds if self.calc else ()
        )
        self.undo_stack = []
        self.redo_stack = []
        self.setWindowTitle("Construção molecular")
        self.resize(980, 620)
        layout = QVBoxLayout(self)
        bar = QHBoxLayout()
        for title, slot in (
            ("Inserir átomo…", self.add_atom),
            ("Editar átomo…", self.edit_atom),
            ("Remover seleção", self.remove_atoms),
            ("Fragmentos…", self.fragment),
            ("Desfazer", self.undo),
            ("Refazer", self.redo),
        ):
            button = QPushButton(title)
            button.clicked.connect(slot)
            bar.addWidget(button)
        organic = QPushButton("Química orgânica")
        organic_menu = QMenu(organic)
        organic_menu.addAction(
            "Completar H de valência", lambda: self.run_organic(False)
        )
        organic_menu.addAction(
            "Otimização preliminar MMFF94", lambda: self.run_organic(True)
        )
        organic.setMenu(organic_menu)
        bar.addWidget(organic)
        layout.addLayout(bar)
        split = QSplitter(Qt.Orientation.Horizontal)
        self.preview = Viewer(split)
        self.preview.picked.connect(self.pick)
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Elemento", "x (Å)", "y (Å)", "z (Å)", "Carga formal"]
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        self.table.verticalHeader().hide()
        self.table.itemSelectionChanged.connect(self.highlight)
        self.table.cellDoubleClicked.connect(lambda *_: self.edit_atom())
        split.addWidget(self.preview)
        split.addWidget(self.table)
        split.setSizes([570, 385])
        layout.addWidget(split, 1)
        actions = QHBoxLayout()
        self.ids = QLineEdit(" ".join(map(str, window.selected)))
        self.ids.setPlaceholderText("IDs em ordem, ex. 2 1 3")
        self.ids.setMaximumWidth(190)
        actions.addWidget(self.ids)
        for title, slot in (
            ("Ligações…", self.edit_bond),
            ("Distância / ângulo / diedro…", self.internal),
            ("Carga e spin…", self.state),
        ):
            b = QPushButton(title)
            b.clicked.connect(slot)
            actions.addWidget(b)
        export = QPushButton("Exportar")
        menu = QMenu(export)
        for fmt in ("MOL", "XYZ", "Gaussian", "ORCA", "xTB"):
            menu.addAction(fmt, lambda checked=False, fmt=fmt: self.export(fmt))
        export.setMenu(menu)
        actions.addWidget(export)
        layout.addLayout(actions)
        self.message = QLabel()
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Apply
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(
            self.apply
        )
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.refresh()
        if self.calc is not None:
            self.preview.scene.renderer.GetActiveCamera().DeepCopy(window.viewer.scene.renderer.GetActiveCamera())
            self.preview.scene.fit()

    def change(self, new):
        self.undo_stack.append(self.draft)
        self.redo_stack.clear()
        self.draft = new
        self.refresh()

    def undo(self):
        if self.undo_stack:
            self.redo_stack.append(self.draft)
            self.draft = self.undo_stack.pop()
            self.refresh()

    def redo(self):
        if self.redo_stack:
            self.undo_stack.append(self.draft)
            self.draft = self.redo_stack.pop()
            self.refresh()

    def refresh(self):
        d = self.draft
        self.table.setRowCount(len(d.numbers))
        for i, (z, pt, q) in enumerate(zip(d.numbers, d.positions, d.charges)):
            for j, v in enumerate((i + 1, ELEMENTS[z], *(f"{x:.5f}" for x in pt), q)):
                self.table.setItem(i, j, QTableWidgetItem(str(v)))
        self.preview.scene.mdl_aromatic = True
        if d.numbers:
            self.preview.scene.show(
                np.asarray(d.numbers),
                np.asarray(d.positions),
                d.bonds,
                range(1, len(d.numbers) + 1),
            )
        self.preview.setVisible(bool(d.numbers))
        self.message.setText(
            f"{len(d.numbers)} átomos · {len(d.bonds)} pares · carga {d.charge if d.charge is not None else 'indefinida'} · multiplicidade {d.multiplicity if d.multiplicity is not None else 'indefinida'}"
        )

    def selected(self):
        return [i.row() for i in self.table.selectionModel().selectedRows()]

    def pick(self, atom):
        self.table.selectRow(atom - 1)
        ids = self.ids.text().split()
        self.ids.setText(" ".join((ids + [str(atom)])[-4:]))

    def highlight(self):
        if self.draft.numbers and self.preview.scene.positions is not None:
            ids = [
                i + 1 for i in self.selected() if i < len(self.preview.scene.positions)
            ]
            self.preview.scene.annotate(ids[-4:])

    def indices(self):
        ids = (
            [int(s) - 1 for s in self.ids.text().split()]
            if self.ids.text().strip()
            else self.selected()
        )
        if not ids or min(ids) < 0 or max(ids) >= len(self.draft.numbers):
            raise ValueError("Informe os IDs na ordem da operação.")
        return ids

    def run_organic(self, optimize):
        try:
            self.change(self.draft.organic_geometry(optimize))
        except (ValueError, RuntimeError) as exc:
            self.message.setText(str(exc))

    def add_atom(self):
        z = periodic_table(self)
        if z:
            point, ok = QInputDialog.getText(
                self, "Inserir átomo", "Coordenadas x y z (Å)", text="0 0 0"
            )
            if ok:
                try:
                    self.change(self.draft.with_atom(z, point.split()))
                except ValueError as exc:
                    self.message.setText(str(exc))

    def edit_atom(self):
        rows = self.selected()
        if len(rows) != 1:
            self.message.setText("Selecione uma linha da tabela.")
            return
        i = rows[0]
        text, ok = QInputDialog.getText(
            self,
            "Editar átomo",
            "Símbolo, x y z (Å) e carga formal inteira",
            text=" ".join(
                map(
                    str,
                    (
                        ELEMENTS[self.draft.numbers[i]],
                        *self.draft.positions[i],
                        self.draft.charges[i],
                    ),
                )
            ),
        )
        if ok:
            try:
                el, x, y, z, q = text.split()
                self.change(
                    self.draft.with_atom(
                        ELEMENTS.index(el.capitalize()), (x, y, z), i, int(q)
                    )
                )
            except ValueError as exc:
                self.message.setText(str(exc))

    def remove_atoms(self):
        if self.selected():
            self.change(self.draft.without_atoms(self.selected()))
            self.ids.clear()

    def fragment(self):
        fragments = {
            "Água": "O",
            "Amônia": "N",
            "Metano": "C",
            "Etanol": "CCO",
            "Benzeno": "c1ccccc1",
        }
        name, ok = QInputDialog.getItem(
            self,
            "Adicionar fragmento separado",
            "Fragmento com H explícitos",
            list(fragments),
            0,
            False,
        )
        if ok:
            self.change(self.draft.with_fragment(fragments[name]))

    def edit_bond(self):
        options = {
            "Simples": 1,
            "Dupla": 2,
            "Tripla": 3,
            "Aromática": 4,
            "Remover": None,
        }
        try:
            i, j = self.indices()
            label, ok = QInputDialog.getItem(
                self,
                "Ligação explícita",
                f"Par {i + 1}–{j + 1}",
                list(options),
                0,
                False,
            )
            if ok:
                self.change(self.draft.with_bond(i, j, options[label]))
        except ValueError as exc:
            self.message.setText(str(exc))

    def internal(self):
        try:
            indices = self.indices()
            if len(indices) not in (2, 3, 4):
                raise ValueError("Informe dois, três ou quatro IDs em ordem.")
            unit = "Å" if len(indices) == 2 else "graus"
            val, ok = QInputDialog.getDouble(
                self,
                "Coordenada interna",
                f"Novo valor ({unit}); mover apenas o último átomo",
                1,
                -360,
                360,
                5,
            )
            if ok:
                self.change(self.draft.with_internal(indices, val))
        except (ValueError, ZeroDivisionError) as exc:
            self.message.setText(str(exc))

    def state(self):
        q, ok = QInputDialog.getInt(
            self,
            "Estado eletrônico",
            "Carga total (e)",
            self.draft.charge or 0,
            -999,
            999,
        )
        if not ok:
            return
        m, ok = QInputDialog.getInt(
            self,
            "Estado eletrônico",
            "Multiplicidade 2S+1",
            self.draft.multiplicity or 1,
            1,
            999,
        )
        if ok:
            try:
                self.change(self.draft.with_state(q, m))
            except ValueError as exc:
                self.message.setText(str(exc))

    def export(self, fmt):
        ext = {
            "Gaussian": "gjf",
            "ORCA": "inp",
            "xTB": "coord",
            "MOL": "mol",
            "XYZ": "xyz",
        }[fmt]
        dest, _ = QFileDialog.getSaveFileName(
            self, "Exportar " + fmt, "estrutura." + ext, f"{fmt} (*.{ext})"
        )
        if not dest:
            return
        target = Path(dest)
        try:
            if self.calc and target.resolve() == Path(self.calc.source).resolve():
                raise ValueError("Escolha um destino diferente do cálculo original.")
            method = ""
            if fmt in ("Gaussian", "ORCA"):
                method, ok = QInputDialog.getText(
                    self, fmt, "Método, base e opções de cálculo"
                )
                if not ok:
                    return
            with TemporaryDirectory(dir=target.parent) as folder:
                path = Path(folder) / target.name
                if fmt == "XYZ":
                    write_xyz(path, self.draft.record(), 0)
                elif fmt == "MOL":
                    write_mol(path, self.draft)
                else:
                    write_input(path, self.draft, fmt, method)
                os.replace(path, target)
            note = f"Salvo em {target.name}"
            if fmt == "xTB":
                import shlex

                note += f" · xtb {shlex.quote(target.name)} --chrg {self.draft.charge} --uhf {self.draft.multiplicity - 1}"
            self.message.setText(note)
        except (ValueError, OSError) as exc:
            self.message.setText(str(exc))

    def apply(self):
        try:
            self.edited = self.draft.record(self.calc, self.frame)
        except ValueError as exc:
            self.message.setText(str(exc))
            return
        self.accept()

    def done(self, result):
        self.preview.Finalize()
        super().done(result)
