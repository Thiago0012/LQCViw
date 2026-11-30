"""A transactional molecular editor with a live VTK preview."""

from pathlib import Path
from tempfile import TemporaryDirectory
import os

from PySide6.QtCore import Qt, QItemSelectionModel, Signal
from PySide6.QtGui import QActionGroup
from PySide6.QtWidgets import (
    QToolBar,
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
from .editor_canvas import EditorCanvas
from ..preferences import icon

FRAGMENTS = {"Água": "O", "Amônia": "N", "Metano": "C", "Etanol": "CCO", "Benzeno": "c1ccccc1"}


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


class Builder(QWidget):
    finished = Signal(bool)

    def __init__(self, window):
        super().__init__(window.workspace)
        self.element_number = 6
        self.first_bond_atom = None
        self.mirror_plane = None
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
        self.mode_bar = QToolBar("Ferramentas de desenho", self)
        self.mode_bar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.mode_group = QActionGroup(self)
        self.mode_actions = {}
        for key, title, symbol in (("select", "Selecionar", "view"), ("view", "Girar", "fit"),
                                   ("atom", "Átomo", "orbital"), ("move", "Mover", "distance"),
                                   ("bond", "Ligação", "angle"), ("fragment", "Fragmento", "crystal"),
                                   ("delete", "Apagar", "file")):
            action = self.mode_bar.addAction(icon(symbol), title)
            action.setCheckable(True)
            action.setData(key)
            self.mode_group.addAction(action)
            self.mode_actions[key] = action
        self.mode_actions["select"].setChecked(True)
        layout.addWidget(self.mode_bar)
        self.element = QPushButton("C · Carbono")
        self.element.clicked.connect(self.choose_element)
        bar.addWidget(self.element)
        self.order = QComboBox()
        for label, value in (("Simples", 1), ("Dupla", 2), ("Tripla", 3), ("Aromática", 4), ("Remover", None)):
            self.order.addItem(label, value)
        bar.addWidget(self.order)
        self.fragment_kind = QComboBox()
        for name, smiles in FRAGMENTS.items():
            self.fragment_kind.addItem(name, smiles)
        bar.addWidget(self.fragment_kind)
        fit = QPushButton(icon("fit"), "Enquadrar")
        fit.clicked.connect(self.fit_scene)
        bar.addWidget(fit)
        bar.addStretch()
        for title, slot in (("Desfazer", self.undo), ("Refazer", self.redo)):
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
        split = QSplitter(Qt.Orientation.Horizontal, self)
        self.preview = EditorCanvas(split, self)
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
        split.setSizes([650, 300])
        self.table.hide()
        layout.addWidget(split, 1)
        actions = QHBoxLayout()
        self.ids = QLineEdit(" ".join(map(str, window.selected)))
        self.ids.setPlaceholderText("IDs em ordem, ex. 2 1 3")
        self.ids.setMaximumWidth(190)
        actions.addWidget(self.ids)
        details = QPushButton("Coordenadas")
        details.setCheckable(True)
        details.toggled.connect(self.table.setVisible)
        actions.addWidget(details)
        symmetry = QPushButton("Simetria")
        operations = QMenu(symmetry)
        operations.addAction("Definir plano pelos 3 átomos selecionados", self.capture_plane)
        operations.addAction("Refletir seleção no plano", self.reflect_selection)
        operations.addAction("Selecionar todos do elemento escolhido na cena", self.select_element)
        symmetry.setMenu(operations)
        actions.addWidget(symmetry)
        precise = QPushButton("Ajustes…")
        precise_menu = QMenu(precise)
        for title, slot in (
            ("Inserir por coordenadas…", self.add_atom),
            ("Editar átomo…", self.edit_atom),
            ("Remover seleção", self.remove_atoms),
            ("Ligações…", self.edit_bond),
            ("Distância / ângulo / diedro…", self.internal),
            ("Carga e spin…", self.state),
        ):
            precise_menu.addAction(title, slot)
        precise.setMenu(precise_menu)
        actions.addWidget(precise)
        export = QPushButton("Exportar")
        menu = QMenu(export)
        for fmt in ("MOL", "XYZ", "Gaussian", "ORCA", "xTB"):
            menu.addAction(fmt, lambda checked=False, fmt=fmt: self.export(fmt))
        export.setMenu(menu)
        actions.addWidget(export)
        layout.addLayout(actions)
        actions.addStretch()
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        layout.addWidget(self.hint)
        self.mode_group.triggered.connect(self.tool_changed)
        self.tool_changed()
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
        buttons.button(QDialogButtonBox.StandardButton.Apply).setText("Aplicar como nova estrutura")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Sair sem aplicar")
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.preview.scene.renderer.GetActiveCamera().SetPosition(0, 0, 14)
        self.refresh()
        if self.calc is not None:
            self.preview.scene.renderer.GetActiveCamera().DeepCopy(window.viewer.scene.renderer.GetActiveCamera())
            self.preview.scene.fit()

    def capture_plane(self):
        try:
            ids = self.indices()
            if len(ids) != 3:
                raise ValueError("Selecione três átomos para definir o plano.")
            plane = np.asarray(self.draft.positions)[ids]
            self.draft.reflected(ids[:1], plane)
        except ValueError as error:
            self.message.setText(str(error))
            return
        self.mirror_plane = plane
        self.preview.scene.set_plane(plane)
        self.preview.scene.window.Render()
        self.message.setText("Plano fixado no espaço. Selecione os átomos ou o fragmento para refletir.")

    def reflect_selection(self):
        try:
            ids = self.indices()
            draft = self.draft.reflected(ids, self.mirror_plane)
        except ValueError as error:
            self.message.setText(str(error))
            return
        self.change(draft)
        self.select_rows(ids)

    def select_element(self):
        rows = self.selected()
        if not rows:
            self.message.setText("Selecione um átomo de referência na cena.")
            return
        elements = {self.draft.numbers[i] for i in rows}
        self.select_rows(i for i,z in enumerate(self.draft.numbers) if z in elements)

    def fit_scene(self):
        if self.draft.numbers:
            self.preview.scene.fit()
            self.preview.scene.window.Render()

    def choose_element(self):
        number = periodic_table(self)
        if number:
            self.element_number = number
            self.element.setText(ELEMENTS[number])

    def tool_changed(self):
        self.first_bond_atom = None
        mode = self.mode_group.checkedAction().data()
        self.element.setVisible(mode == "atom")
        self.order.setVisible(mode == "bond")
        self.fragment_kind.setVisible(mode == "fragment")
        self.hint.setText({
            "select": "Clique para selecionar. Ctrl alterna átomos; Shift seleciona o fragmento conectado.",
            "view": "Arraste para girar a cena. Use a roda para aproximar.",
            "atom": "Clique no espaço livre para inserir o elemento no plano paralelo à tela.",
            "move": "Arraste um átomo ou a seleção no plano da tela. Gire a vista para mover em outra direção.",
            "bond": "Clique nos dois átomos ou em uma ligação existente para aplicar a ordem escolhida.",
            "fragment": "Clique no espaço livre para posicionar o centro do fragmento com hidrogênios explícitos.",
            "delete": "Clique em um átomo ou ligação para remover. Desfazer recupera a edição.",
        }[mode])

    def set_pair(self, first, last):
        self.first_bond_atom = None
        self.change(self.draft.with_bond(first, last, self.order.currentData()))
        self.select_rows([first, last])

    def select_rows(self, rows):
        rows = list(rows)
        self.table.blockSignals(True)
        selection = self.table.selectionModel()
        selection.clearSelection()
        flag = QItemSelectionModel.SelectionFlag
        for row in rows:
            selection.select(self.table.model().index(row, 0), flag.Select | flag.Rows)
        self.table.blockSignals(False)
        self.ids.setText(" ".join(str(row + 1) for row in rows))
        self.highlight()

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
        self.first_bond_atom = None
        self.ids.clear()
        self.table.clearSelection()
        self.preview.mark_selection([], render=False)
        self.preview.scene.clear_mode_marks()
        self.preview.scene.last_annotation = ([], None)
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
                reset=self.calc is not None and self.preview.scene.molecule is None,
            )
            self.preview.scene.renderer.ResetCameraClippingRange()
        else:
            scene = self.preview.scene
            if scene.molecule is not None:
                scene.annotate([])
                scene.actor.VisibilityOff()
                scene.fast_actor.VisibilityOff()
                if scene.aromatic_actor is not None:
                    scene.renderer.RemoveActor(scene.aromatic_actor)
                    scene.aromatic_actor = None
                scene.molecule = scene.positions = None
                scene.atom_ids = ()
                scene.window.Render()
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
            self.preview.mark_selection(ids)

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
        self.finished.emit(True)

    def reject(self):
        self.finished.emit(False)
