"""Contextual analyses and a lazy inspector for properties supplied by the readers."""

from collections.abc import Mapping, Sequence
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)
from ..preferences import icon


def analyses(calc):
    from ...io.wavefunction import DENSITY_HEADER

    props = calc.properties
    meta = calc.metadata
    frames = len(calc.coords_angstrom)
    yield (
        "crystal",
        "Estrutura",
        f"{len(calc.atom_ids)} átomos · {frames} geometria(s)",
        ("trajectory", None),
    )
    yield "distance", "Ligações", "Conectividade e interações", ("bonds", None)
    if props.get("atomcharges", {}).get("value"):
        schemes = props["atomcharges"]["value"]
        yield "view", "Cargas", " · ".join(schemes), ("charges", next(iter(schemes)))
    if "vibfreqs" in props:
        freq = props["vibfreqs"]["value"]
        yield (
            "spectrum",
            "Vibrações",
            f"{len(freq)} modos · {sum(f is not None and f < 0 for f in freq)} imaginários",
            ("modes", None),
        )
    if "moenergies" in props:
        channels = props["moenergies"]["value"]
        yield (
            "orbital",
            "Orbitais",
            " / ".join(str(len(v)) for v in channels) + " níveis",
            ("orbitals", None),
        )
    if any(k in props for k in ("freeenergy", "enthalpy", "entropy", "zpve")):
        yield (
            "energy",
            "Termoquímica",
            "Grandezas extraídas e unidades",
            ("thermo", None),
        )
    if (
        any(
            k in meta
            for k in (
                "gaussian_irc",
                "orca_irc_profile",
                "orca_neb_profile",
                "scan_frames",
                "joined_irc_profile",
            )
        )
        or "nebenergies" in props
    ):
        yield "energy", "Caminho reacional", "Perfil e geometrias", ("reaction", None)
    if any(row.get("criteria") for row in meta.get("geometry_steps", ())):
        yield "energy", "Otimização", "Etapas e convergência", ("convergence", None)
    for name, key in (
        ("IR", "vibirs"),
        ("Raman", "vibramans"),
        ("UV-vis", "etoscs"),
        ("ECD", "etrotats"),
        ("RMN", "nmr_shielding"),
    ):
        if key in props:
            yield (
                "spectrum",
                name,
                "Abrir espectro" if name != "RMN" else "Blindagens por núcleo",
                ("spectrum", name),
            )
    if calc.volume is not None:
        yield (
            "surface",
            "Isosuperfície",
            " × ".join(map(str, calc.volume.values.shape)),
            ("surface", None),
        )
        if calc.volume.comments[0] == DENSITY_HEADER:
            yield (
                "surface",
                "Topologia",
                "Pontos críticos · Critic2 local",
                ("critical", None),
            )
            yield (
                "surface",
                "Potencial",
                "Mapear sobre a densidade",
                ("potential", None),
            )
    if meta.get("pbc") == [True] * 3:
        yield "crystal", "Célula", "Vizinhança e planos", ("crystal", None)
    if (
        calc.velocities_angstrom_per_ps is not None
        and len(meta.get("frame_times_ps", ())) >= 2
    ):
        yield "energy", "Dinâmica", "VACF e transporte", ("velocity", None)


class Overview(QScrollArea):
    activate = Signal(object)

    def __init__(self):
        super().__init__()
        self.setWidgetResizable(True)
        self.marker = None
        self.energies = {}
        self.document = None
        self.setWidget(QLabel("Abra um cálculo para explorar os resultados."))

    def bind(self, calc):
        if self.document is calc:
            return
        self.document = calc
        self.marker = None
        self.energies = {}
        page = QWidget()
        page_layout = QVBoxLayout(page)
        columns = QHBoxLayout()
        page_layout.addLayout(columns)
        scope = calc.metadata.get("property_scope")
        if scope:
            note = QLabel(str(scope))
            note.setTextFormat(Qt.TextFormat.PlainText)
            note.setWordWrap(True)
            page_layout.addWidget(note)
        controls = QWidget()
        grid = QGridLayout(controls)
        columns.addWidget(controls, 1)
        grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        grid.setSpacing(5)
        for i, (symbol, title, detail, action) in enumerate(analyses(calc)):
            b = QToolButton()
            b.setObjectName("analysisCard")
            b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            b.setIcon(icon(symbol))
            b.setText(title)
            b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            b.setToolTip(detail)
            b.clicked.connect(lambda checked=False, a=action: self.activate.emit(a))
            grid.addWidget(b, i // 3, i % 3)
        self.preview = None
        self.profile(calc, columns)
        self.setWidget(page)

    def profile(self, calc, layout):
        import numpy as np
        import pyqtgraph as pg
        from .plot_selection import clicked_point

        props = calc.properties
        rows = calc.metadata.get("geometry_steps", ())
        samples = [
            (r["frame"] + 1, r["energy_Eh"], ("energy", r["frame"]))
            for r in rows
            if r.get("energy_Eh") is not None
        ]
        xname, yname, title = "Geometria", "Energia (Eh)", "Energia por geometria"
        if len(samples) <= 1 and "vibfreqs" in props:
            freq = props["vibfreqs"]["value"]
            ir = props.get("vibirs", {}).get("value", ())
            if len(ir) == len(freq):
                samples = [
                    (v, a, ("mode", i))
                    for i, (v, a) in enumerate(zip(freq, ir))
                    if v is not None and a is not None
                ]
                xname, yname, title = (
                    "Frequência (cm⁻¹)",
                    "IR ("
                    + str(props["vibirs"].get("unit") or "unidade não declarada")
                    + ")",
                    "Transições vibracionais",
                )
            else:
                samples = [
                    (i + 1, v, ("mode", i)) for i, v in enumerate(freq) if v is not None
                ]
                xname, yname, title = "Modo", "Frequência (cm⁻¹)", "Modos normais"
        if not samples and "moenergies" in props:
            samples = [
                (i + 1, e, ("orbital", (spin, i)))
                for spin, levels in enumerate(props["moenergies"]["value"])
                for i, e in enumerate(levels)
                if e is not None
            ]
            xname, yname, title = "Orbital", "Energia (eV)", "Níveis orbitais"
        if not samples:
            return
        if title == "Energia por geometria":
            self.energies = {action[1]: energy for _, energy, action in samples}
        if len(samples) > 2048:
            indices = np.linspace(0, len(samples)-1, 2048, dtype=int)
            samples = [samples[i] for i in indices]
            title += " · amostra de 2048 pontos"
        self.preview = pg.PlotWidget(background="w")
        self.preview.setMinimumWidth(160)
        self.preview.setTitle(title, color="#274653", size="10pt")
        self.preview.setLabel("bottom", xname)
        self.preview.setLabel("left", yname)
        self.preview.showGrid(y=True, alpha=0.12)
        x, y, actions = zip(*samples)
        if title == "Transições vibracionais":
            self.preview.plot(
                np.repeat(x, 2),
                np.column_stack((np.zeros(len(y)), y)).ravel(),
                connect="pairs",
                pen=pg.mkPen("#48888d"),
            )
        elif title == "Energia por geometria":
            self.preview.plot(x, y, pen=pg.mkPen("#55898d"))
        self.points = pg.ScatterPlotItem(
            x=x, y=y, data=list(range(len(x))), brush="#166f79", pen=None, size=7
        )
        self.preview.addItem(self.points)
        if self.energies:
            self.marker = pg.ScatterPlotItem(size=14, pen=pg.mkPen("#a0522d", width=2), brush=None)
            self.preview.addItem(self.marker)

        def activate(item, points, event=None):
            point = clicked_point(item, points, event)
            if point is not None:
                self.activate.emit(actions[int(point.data())])

        self.points.sigClicked.connect(activate)
        layout.addWidget(self.preview, 2)

    def sync_frame(self, frame):
        if self.marker is not None:
            if frame in self.energies:
                self.marker.setData([frame + 1], [self.energies[frame]])
            else:
                self.marker.setData([], [])


def structured(data):
    return isinstance(data, (Mapping, Sequence)) and not isinstance(data, (str, bytes))


class PropertyRecord(QWidget):
    """Expand at most 64 entries per level, even for a long SCF history."""

    def __init__(self, key, record):
        super().__init__()
        layout = QVBoxLayout(self)
        heading = QLabel(f"{key}   ·   {record.get('unit') or 'sem unidade declarada'}")
        heading.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(heading)
        origin = QLabel(str(record.get("origin") or "Origem indisponível"))
        origin.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(origin)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Índice ou campo", "Valor extraído"])
        self.pending = {}
        self.tree.itemExpanded.connect(self.expand)
        layout.addWidget(self.tree)
        node = self.entry(self.tree, key, record.get("value"))
        node.setExpanded(True)

    def entry(self, parent, key, value):
        container = structured(value)
        text = (
            f"{len(value)} entradas"
            if container
            else ("Indisponível" if value is None else str(value))
        )
        node = QTreeWidgetItem(parent, [str(key), text])
        if container and len(value):
            keys = tuple(value) if isinstance(value, Mapping) else range(len(value))
            self.defer(node, value, keys)
        return node

    def defer(self, node, value, keys):
        self.pending[id(node)] = (node, value, keys)
        node.setChildIndicatorPolicy(QTreeWidgetItem.ChildIndicatorPolicy.ShowIndicator)

    def expand(self, node):
        data = self.pending.pop(id(node), None)
        if data is None:
            return
        _, value, keys = data
        size = 1
        while (len(keys) + size - 1) // size > 64:
            size *= 64
        for i in range(0, len(keys), size):
            chunk = keys[i : i + size]
            if size > 1:
                group = QTreeWidgetItem(node, [f"{chunk[0]} … {chunk[-1]}"])
                self.defer(group, value, chunk)
            else:
                self.entry(node, chunk[0], value[chunk[0]])


from PySide6.QtCore import QAbstractTableModel, QModelIndex
from PySide6.QtWidgets import QAbstractItemView, QTableView


class FrameModel(QAbstractTableModel):
    def __init__(self, calc, parent):
        super().__init__(parent)
        self.calc = calc

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.calc.coords_angstrom)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else 3

    def headerData(self, col, orientation, role):
        if (
            orientation == Qt.Orientation.Horizontal
            and role == Qt.ItemDataRole.DisplayRole
        ):
            return ("Geometria", "Energia (Eh)", "Origem da energia")[col]

    def data(self, idx, role):
        if not idx.isValid() or role != Qt.ItemDataRole.DisplayRole:
            return None
        row, col = idx.row(), idx.column()
        if col == 0:
            return row + 1
        steps = self.calc.metadata.get("geometry_steps", ())
        step = steps[row] if row < len(steps) and steps[row].get("frame") == row else {}
        energy = step.get("energy_Eh")
        if energy is None:
            return "—" if col == 1 else "Sem energia atribuída a este quadro"
        return f"{energy:.10f}" if col == 1 else step.get("energy_origin")


class Frames(QTableView):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.verticalHeader().hide()
        self.horizontalHeader().setStretchLastSection(True)
        self.setAlternatingRowColors(True)

    def bind(self, calc):
        old = self.model()
        if old and old.calc is calc:
            return
        self.setModel(FrameModel(calc, self))
        if old:
            old.deleteLater()
        self.selectionModel().currentRowChanged.connect(self.navigate)

    def navigate(self, current, previous):
        if current.isValid() and self.window.frame != current.row():
            self.window.go_frame(current.row())

    def sync_frame(self, frame):
        if self.model() is not None and self.currentIndex().row() != frame:
            self.selectRow(frame)
