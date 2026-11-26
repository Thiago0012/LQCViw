"""Normal-mode inspection, animation controls and links to calculated spectra."""

from PySide6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class Vibrations(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        calc = window.calculation
        props = calc.properties
        frequencies = props["vibfreqs"]["value"]
        self.table = QTableWidget(len(frequencies), 5)
        self.table.setHorizontalHeaderLabels(["Modo", "ν (cm⁻¹)", "Simetria", "IR (km/mol)", "Raman (Å⁴/Da)"])
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().hide()
        for i, f in enumerate(frequencies):
            cells = [i + 1, None if f is None else (f"{abs(f):.3f} i" if f < 0 else f"{f:.3f}")]
            for key in ("vibsyms", "vibirs", "vibramans"):
                values = props.get(key, {}).get("value", [])
                cells.append(values[i] if i < len(values) else None)
            for j, value in enumerate(cells):
                self.table.setItem(i, j, QTableWidgetItem("—" if value is None else str(value)))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(3, 2, 3, 2)
        layout.addWidget(self.table)
        controls = QHBoxLayout()
        layout.addLayout(controls)
        self.play = QPushButton("Animar")
        self.play.setEnabled("vibdisps" in props)
        self.play.clicked.connect(self.toggle)
        controls.addWidget(self.play)
        controls.addWidget(QLabel("Amplitude (Å)"))
        self.amplitude = QDoubleSpinBox()
        self.amplitude.setRange(0.01, 3)
        self.amplitude.setValue(0.45)
        self.amplitude.setSingleStep(0.05)
        controls.addWidget(self.amplitude)
        controls.addWidget(QLabel("Ciclos/s"))
        self.rate = QDoubleSpinBox()
        self.rate.setRange(0.1, 4)
        self.rate.setValue(1)
        self.rate.setSingleStep(0.1)
        controls.addWidget(self.rate)
        self.arrows = QCheckBox("Vetores")
        self.arrows.setEnabled("vibdisps" in props)
        controls.addWidget(self.arrows)
        for kind, key in (("IR", "vibirs"), ("Raman", "vibramans")):
            if key in props:
                button = QPushButton(kind)
                button.clicked.connect(lambda _, k=kind: self.open_spectrum(k))
                controls.addWidget(button)
        controls.addStretch()
        imaginary = sum(f is not None and f < 0 for f in frequencies)
        classification = (
            "compatível com mínimo"
            if imaginary == 0
            else "candidata a sela de primeira ordem"
            if imaginary == 1
            else "possível sela de ordem superior"
        )
        if any(f is None for f in frequencies):
            classification = "lista incompleta"
        self.note = QLabel(
            f"{imaginary} frequência(s) imaginária(s) · {classification}. Confira estacionariedade e direção do modo."
        )
        self.note.setToolTip(props["vibfreqs"]["origin"])
        layout.addWidget(self.note)
        self.table.selectRow(0)
        self.table.currentCellChanged.connect(self.selection_changed)
        self.amplitude.valueChanged.connect(self.refresh_vectors)
        self.arrows.toggled.connect(self.refresh_vectors)

    def selection_changed(self, row, *_):
        if row >= 0:
            self.window.mode_index = row
            self.refresh_vectors()

    def refresh_vectors(self, *_):
        self.window.mode_vectors(self)

    def open_spectrum(self, kind):
        self.window.show_spectrum(kind)
        plot = self.window.results.currentWidget()
        f = self.window.calculation.properties["vibfreqs"]["value"][self.table.currentRow()]
        if hasattr(plot, "addLine") and f is not None and f > 0:
            plot.addLine(x=f, pen="#bf580e")

    def toggle(self):
        if self.window.mode_timer.isActive():
            self.window.stop_mode()
        else:
            self.window.start_mode(self.table.currentRow())
