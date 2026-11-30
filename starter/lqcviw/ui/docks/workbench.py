"""Document navigator and the lower scientific workspace."""

from pathlib import Path
from dataclasses import dataclass

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QTabBar,
    QLineEdit,
    QMenu,
    QApplication,
    QHeaderView,
    QPlainTextEdit,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)
from .properties import identity
from ..preferences import icon


@dataclass
class Branch:
    reader: tuple
    kind: str
    ids: object
    values: object
    start: int
    end: int
    spin: int = 0


class Explorer(QWidget):
    activate = Signal(object, object)

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        search = QLineEdit()
        search.setPlaceholderText("Buscar no projeto…")
        layout.addWidget(search)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(15)
        self.tree.setUniformRowHeights(True)
        self.tree.header().setStretchLastSection(False)
        self.tree.header().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.tree.header().setResizeContentsPrecision(100)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.context_menu)
        self.root = QTreeWidgetItem(self.tree, ["Projeto"])
        self.root.setExpanded(True)
        layout.addWidget(self.tree)
        self.icons = {k: icon(k) for k in ("project", "file", "crystal", "energy", "orbital", "spectrum", "play", "view")}
        self.root.setIcon(0, self.icons["project"])
        self.files = {}
        self.groups = {}
        self.search = search
        search.textChanged.connect(self.filter)
        self.tree.itemClicked.connect(self.open_item)
        self.tree.itemActivated.connect(self.open_item)
        self.tree.itemExpanded.connect(self.expand_items)

    def context_menu(self, pos):
        node = self.tree.itemAt(pos)
        if node is None:
            return
        menu = QMenu(self)
        data = node.data(0, Qt.ItemDataRole.UserRole)
        if data:
            menu.addAction("Abrir resultado", lambda: self.open_item(node, 0))
            menu.addAction("Copiar caminho do cálculo", lambda: QApplication.clipboard().setText(str(data[0][0])))
        if node.childCount() or node.data(0, Qt.ItemDataRole.UserRole + 1):
            menu.addAction("Recolher" if node.isExpanded() else "Expandir",
                           lambda: node.setExpanded(not node.isExpanded()))
        if menu.actions():
            menu.exec(self.tree.viewport().mapToGlobal(pos))

    def load_references(self, documents):
        # Rebuild only navigation. Parsing each inactive result waits for its first click.
        self.root.takeChildren()
        self.files.clear()
        self.groups.clear()
        for path, frame, reader in documents:
            group = "Cálculos do projeto"
            if group not in self.groups:
                self.groups[group] = QTreeWidgetItem(self.root, [group])
            job, masses, neb = (reader.get(k) for k in ("source_job", "hessian_masses", "neb_images"))
            key = (str(path), job, neb, tuple(masses) if masses is not None else None)
            if key in self.files:
                continue
            node = QTreeWidgetItem(self.groups[group], [path.name])
            node.setIcon(0, self.icons["file"])
            node.setToolTip(0, str(path))
            node.setData(0, Qt.ItemDataRole.UserRole, ((str(path), job, masses, neb), ("summary", None)))
            self.files[key] = node
            self.groups[group].setExpanded(True)

    def register(self, calc, frame):
        if calc.metadata.get("edited") or calc.metadata.get("derived_reaction"):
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
            self.groups[group].setIcon(0, self.icons["project"])
        parent = self.groups[group]
        item = QTreeWidgetItem(parent, [Path(calc.source).name + (f" · execução {job}" if job else "")])
        item.setIcon(0, self.icons["file"])
        self.files[key] = item
        reader = (calc.source, job, masses, neb)
        item.setData(0, Qt.ItemDataRole.UserRole, (reader, ("summary", None)))
        item.setToolTip(0, str(calc.source))

        def tool(title, kind, argument=None, parent=item):
            node = QTreeWidgetItem(parent, [title])
            symbol = {"trajectory": "play", "reaction": "energy", "convergence": "energy", "energies": "energy",
                      "modes": "spectrum", "spectrum": "spectrum", "orbitals": "orbital",
                      "thermo": "energy", "crystal": "crystal"}.get(kind, "view")
            node.setIcon(0, self.icons[symbol])
            node.setData(0, Qt.ItemDataRole.UserRole, (reader, (kind, argument)))
            return node

        def branch(title, kind, ids, values=None, spin=0, action=None):
            node = tool(title, *(action or ("summary", None)))
            self.lazy(node, Branch(reader, kind, ids, values, 0, len(ids), spin))
            return node

        if calc.metadata.get("pbc") == [True] * 3:
            tool("Cristalografia · célula e planos", "crystal")
        n = len(calc.coords_angstrom)
        branch(f"Geometrias · {n}", "frame", range(n), action=("trajectory", None))
        tool("Ligações · índices de Mayer" if calc.metadata.get("mayer_frames") else "Ligações e ordens", "bonds")
        rows = calc.metadata.get("geometry_steps", [])
        if any(row["criteria"] for row in rows):
            ids = [row["frame"] for row in rows if row["criteria"]]
            branch("Etapas de otimização", "opt", ids, action=("convergence", None))
        props = calc.properties
        if "vibfreqs" in props:
            values = props["vibfreqs"]["value"]
            branch(f"Frequências · {len(values)}", "mode", range(len(values)), values, action=("modes", None))
        if "moenergies" in props:
            channels = props["moenergies"]["value"]
            for spin, values in enumerate(channels):
                label = (" α" if spin == 0 else " β") if len(channels) > 1 else ""
                branch("Orbitais" + label, "orbital", range(len(values)), values, spin, ("orbitals", None))
        if any(k in props for k in ("freeenergy", "enthalpy", "zpve", "temperature")):
            thermo = tool("Termoquímica", "thermo")
            for key, title in (
                ("freeenergy", "Gibbs"),
                ("enthalpy", "Entalpia"),
                ("zpve", "ZPE"),
                ("entropy", "Entropia"),
            ):
                if key in props:
                    tool(title, "thermo", key, thermo)
        if "nmr_shielding" in props:
            tool("RMN por núcleo", "spectrum", "RMN")
        for kind, key in (("IR", "vibirs"), ("Raman", "vibramans"), ("UV-vis", "etoscs"), ("ECD", "etrotats")):
            if key in props:
                tool("Espectro " + kind, "spectrum", kind)
        if rows and any(row.get("energy_Eh") is not None for row in rows):
            ids = [row["frame"] for row in rows if row.get("energy_Eh") is not None]
            branch(
                "Energias por geometria",
                "energy",
                ids,
                [rows[i]["energy_Eh"] for i in ids],
                action=("energies", None),
            )
        elif "scfenergies" in props:
            tool("Resultados SCF", "energies")
        orca_irc = calc.metadata.get("orca_irc_profile")
        if orca_irc is not None:
            points = orca_irc["points"]
            labels = [
                f"Ponto {row['step']}" + (f" · {row['role']}" if row.get("role") else "")
                + (" · sem geometria" if row["frame"] is None else "")
                for row in points
            ]
            if points:
                branch("Mecanismos · IRC ORCA", "reaction_point", range(len(points)), labels,
                       action=("reaction", None))
            else:
                tool("Diagnóstico do IRC ORCA", "reaction")
        elif "gaussian_irc" in calc.metadata:
            tool("Mecanismos · IRC Gaussian", "reaction")
        elif any(key in props for key in ("scanenergies", "nebenergies")) or "orca_neb_profile" in calc.metadata:
            tool("Mecanismos · perfil", "reaction")
        if calc.metadata.get("scan_frames"):
            branch(
                "Caminho SCAN",
                "scan",
                calc.metadata["scan_frames"],
                action=("energies", None),
            )
        if "orca_neb_profile" in calc.metadata:
            node = tool("Perfil NEB · ORCA", "energies")
            for row in calc.metadata["orca_neb_profile"]:
                suffix = f"quadro {row['frame'] + 1}" if row["frame"] is not None else "sem geometria"
                tool(
                    f"Imagem {row['image']} · {row['relative_kcal_mol']:g} kcal/mol · {suffix}",
                    "neb_point",
                    row["image"],
                    node,
                )
            if "neb_ts_relative" in props:
                tool("TS refinado · energia", "thermo", "neb_ts_relative", node)
        paths = {}
        for row in rows:
            if "irc" in row:
                irc = row["irc"]
                paths.setdefault((irc["direction"], irc["path"]), []).append((row["frame"], irc["point"]))
        for (direction, path), points in paths.items():
            ids, labels = zip(*sorted(points, key=lambda pair: pair[1]))
            branch(
                f"IRC {direction} · caminho {path}",
                "irc",
                ids,
                labels,
                action=("energies", None),
            )
        if "nebenergies" in props or "conformerenergies" in props:
            branch(
                "Banda NEB" if "nebenergies" in props else "Confôrmeros CREST",
                "ensemble",
                range(n),
                action=("energies", None),
            )
        schemes = props.get("atomcharges", {}).get("value", {})
        if schemes:
            charges = tool("Cargas atômicas", "charges", next(iter(schemes)))
            for scheme in schemes:
                tool(str(scheme), "charges", scheme, charges)
        from .catalog import analyses
        for _, title, detail, action in analyses(calc):
            if action[0] in ("surface", "critical", "potential", "velocity"):
                tool(title + " · " + detail, *action)
        if props:
            records = QTreeWidgetItem(item, [f"Propriedades extraídas · {len(props)}"])
            for key, record in sorted(props.items()):
                leaf = tool(key + (" · " + record["unit"] if record.get("unit") else ""), "record", key, records)
                leaf.setToolTip(0, str(record.get("origin", "")))
        parent.setExpanded(True)
        item.setExpanded(True)
        self.tree.setCurrentItem(item)
        self.filter(self.search.text())

    def lazy(self, node, branch):
        node.setData(0, Qt.ItemDataRole.UserRole + 1, branch)
        node.setChildIndicatorPolicy(QTreeWidgetItem.ChildIndicatorPolicy.ShowIndicator)

    def expand_items(self, node):
        data = node.data(0, Qt.ItemDataRole.UserRole + 1)
        if not isinstance(data, Branch) or node.childCount():
            return
        count = data.end - data.start
        page = 1
        while (count + page - 1) // page > 64:
            page *= 64
        for pos in range(data.start, data.end, page):
            end = min(pos + page, data.end)
            if page > 1:
                group = QTreeWidgetItem(node, [f"{pos + 1}–{end}"])
                self.lazy(group, Branch(data.reader, data.kind, data.ids, data.values, pos, end, data.spin))
                continue
            index = int(data.ids[pos])
            value = data.values[pos] if data.values is not None else None
            argument = (data.spin, index) if data.kind == "orbital" else index
            if data.kind == "mode":
                text = f"Modo {index + 1} · " + (
                    f"{abs(value):.2f}" + (" i" if value < 0 else "") + " cm⁻¹"
                    if value is not None
                    else "indisponível"
                )
            elif data.kind == "orbital":
                text = f"MO {index + 1} · " + (f"{value:.4f} eV" if value is not None else "indisponível")
            elif data.kind == "reaction_point":
                text = value
            elif data.kind == "energy":
                text = f"Quadro {index + 1} · {value:.8f} Eh"
            elif data.kind in ("scan", "irc", "ensemble"):
                text = f"Ponto {value if data.kind == 'irc' else pos + 1} · quadro {index + 1}"
            else:
                text = f"Quadro {index + 1}"
            leaf = QTreeWidgetItem(node, [text])
            leaf.setData(0, Qt.ItemDataRole.UserRole, (data.reader, (data.kind, argument)))

    def open_item(self, item, _column):
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if data:
            self.activate.emit(*data)

    def filter(self, text):
        needle = text.strip().casefold()

        def match(node, inherited=False):
            own = inherited or not needle or needle in node.text(0).casefold()
            descendants = [match(node.child(i), own) for i in range(node.childCount())]
            visible = own or any(descendants)
            node.setHidden(not visible)
            if needle and not own and any(descendants):
                node.setExpanded(True)
            return visible

        for group in self.groups.values():
            match(group)


class Results(QTabWidget):
    closing = Signal(object)

    def __init__(self):
        super().__init__()
        self.setDocumentMode(True)
        self.setMovable(True)
        self.setTabsClosable(True)
        self.tabCloseRequested.connect(self.remove_result)
        from .catalog import Overview
        self.info = Overview()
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
