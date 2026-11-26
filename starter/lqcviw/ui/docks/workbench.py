"""Document navigator and the lower scientific workspace."""

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QTabBar,
    QLineEdit,
    QPlainTextEdit,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)
from .properties import identity


class Explorer(QWidget):
    activate = Signal(object, str)

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        search = QLineEdit()
        search.setPlaceholderText("Buscar no projeto…")
        layout.addWidget(search)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(13)
        self.root = QTreeWidgetItem(self.tree, ["Projeto"])
        self.root.setExpanded(True)
        layout.addWidget(self.tree)
        self.files = {}
        self.groups = {}
        self.search = search
        search.textChanged.connect(self.filter)
        self.tree.itemDoubleClicked.connect(self.open_item)

    def register(self, calc, frame):
        if calc.metadata.get("edited"):
            return
        fmt, engine, _ = identity(calc, frame)
        group = engine if engine != "Indisponível" else fmt
        job = calc.metadata.get("source_job")
        masses = calc.metadata.get("hessian_masses")
        neb = calc.metadata.get("neb_images")
        key = (str(Path(calc.source).resolve()), job, neb, tuple(masses) if masses is not None else None)
        old = self.files.get(key)
        if old is not None:
            old.parent().removeChild(old)
        if group not in self.groups:
            self.groups[group] = QTreeWidgetItem(self.root, [group])
        parent = self.groups[group]
        item = QTreeWidgetItem(parent, [Path(calc.source).name + (f" · execução {job}" if job else "")])
        self.files[key] = item
        reader = (calc.source, job, masses, neb)
        item.setData(0, Qt.ItemDataRole.UserRole, (reader, "Estrutura"))
        item.setToolTip(0, str(calc.source))
        sections = [("Geometrias · " + str(len(calc.coords_angstrom)), "Estrutura")]
        for prop, title, tab in (
            ("vibfreqs", "Modos vibracionais", "Vibrações"),
            ("moenergies", "Orbitais moleculares", "Orbitais"),
            ("freeenergy", "Termoquímica", "Termodinâmica"),
            ("vibirs", "Transições IR", "Espectros"),
            ("scfenergies", "Energias SCF", "Estrutura"),
        ):
            if prop in calc.properties:
                sections.append((title, tab))
        for title, tab in sections:
            child = QTreeWidgetItem(item, [title])
            child.setData(0, Qt.ItemDataRole.UserRole, (reader, tab))
        parent.setExpanded(True)
        item.setExpanded(True)
        self.tree.setCurrentItem(item)
        self.filter(self.search.text())

    def open_item(self, item, _column):
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if data:
            self.activate.emit(*data)

    def filter(self, text):
        needle = text.casefold()
        for item in self.files.values():
            labels = [
                item.text(0),
                item.parent().text(0),
                *(item.child(i).text(0) for i in range(item.childCount())),
            ]
            item.setHidden(not any(needle in x.casefold() for x in labels))
        for group in self.groups.values():
            group.setHidden(all(group.child(i).isHidden() for i in range(group.childCount())))


class Results(QTabWidget):
    closing = Signal(object)

    def __init__(self):
        super().__init__()
        self.setDocumentMode(True)
        self.setMovable(True)
        self.setTabsClosable(True)
        self.tabCloseRequested.connect(self.remove_result)
        self.info = QPlainTextEdit()
        self.info.setReadOnly(True)
        self.info.setPlainText("Abra um arquivo para consultar a origem e os resultados do cálculo.")
        self.add_permanent(self.info, "Cálculo")

    def add_permanent(self, widget, title):
        widget.setProperty("permanent", True)
        index = self.addTab(widget, title)
        for side in QTabBar.ButtonPosition:
            self.tabBar().setTabButton(index, side, None)

    def remove_result(self, i):
        widget = self.widget(i)
        if widget is self.info or widget.property("permanent"):
            return
        self.closing.emit(widget)
        self.removeTab(i)
        widget.deleteLater()

    def clear_plots(self):
        for i in reversed(range(self.count())):
            self.remove_result(i)

    def put(self, name, widget):
        for i in range(self.count()):
            if self.tabText(i) == name:
                self.remove_result(i)
                break
        self.setCurrentIndex(self.addTab(widget, name))
