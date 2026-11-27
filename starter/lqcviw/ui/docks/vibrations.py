"""Normal-mode inspection, animation controls and links to calculated spectra."""

from PySide6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFileDialog,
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
        self.play.clicked.connect(self.toggle)
        controls.addWidget(self.play)
        self.stop = QPushButton("Encerrar")
        self.stop.setToolTip("Retorna à geometria de equilíbrio")
        self.stop.clicked.connect(window.stop_mode)
        controls.addWidget(self.stop)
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
        self.arrows.setToolTip("Direções e amplitudes relativas, com setas deslocadas para fora das esferas")
        self.arrows.setEnabled("vibdisps" in props)
        controls.addWidget(self.arrows)
        for kind, key in (("IR", "vibirs"), ("Raman", "vibramans")):
            if key in props:
                button = QPushButton(kind)
                button.clicked.connect(lambda _, k=kind: self.open_spectrum(k))
                controls.addWidget(button)
        if calc.engine == "ORCA" and window.mode_issue(0):
            hessian = QPushButton("Abrir Hessiana…")
            hessian.setToolTip("Abre o resultado vibracional do arquivo ORCA .hess")
            hessian.clicked.connect(self.open_hessian)
            controls.addWidget(hessian)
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
        self.summary = QLabel(
            f"{imaginary} frequência(s) imaginária(s) · {classification}. Confira estacionariedade e direção do modo."
        )
        self.summary.setToolTip(props["vibfreqs"]["origin"])
        if calc.metadata.get("hessian_spectral_issue"):
            self.summary.setText(self.summary.text() + " " + calc.metadata["hessian_spectral_issue"])
            self.summary.setWordWrap(True)
        self.note = QLabel()
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        layout.addWidget(self.summary)
        self.table.selectRow(0)
        self.table.currentCellChanged.connect(self.selection_changed)
        self.amplitude.valueChanged.connect(self.window.adjust_mode)
        self.arrows.toggled.connect(self.refresh_vectors)
        self.update_state()

    def selection_changed(self, row, *_):
        if row >= 0:
            self.window.change_mode(row)

    def update_state(self, issue=None):
        window = self.window
        issue = issue or window.mode_issue(self.table.currentRow())
        animating = window.mode_direction is not None
        running = window.mode_timer.isActive()
        self.play.setText("Pausar" if running else "Retomar" if animating else "Animar")
        self.play.setEnabled(not issue)
        self.stop.setEnabled(animating or self.arrows.isChecked())
        self.arrows.setEnabled(not issue)
        if issue:
            self.note.setText(issue)
            return
        reference = window.calculation.metadata["vibration_frame"] + 1
        state = "Em reprodução" if running else "Pausado" if animating else "Geometria de equilíbrio"
        self.note.setText(f"{state} · quadro {reference} · amplitude visual · medidas no equilíbrio")

    def refresh_vectors(self, *_):
        self.window.mode_vectors(self)
        self.update_state()

    def open_hessian(self):
        filename, _ = QFileDialog.getOpenFileName(self, "Abrir Hessiana ORCA", "", "Hessiana ORCA (*.hess)")
        if filename:
            self.window.start_job(filename, tree_action=("modes", None))

    def open_spectrum(self, kind):
        self.window.show_spectrum(kind)

    def toggle(self):
        if self.window.mode_timer.isActive():
            self.window.pause_mode()
        else:
            self.window.start_mode(self.table.currentRow())
