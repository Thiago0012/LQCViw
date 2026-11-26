"""Inspect extracted thermochemistry and calculate the harmonic vibrational part."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QWidget,
)

from ...analysis.thermo import vibrational_thermo


class Thermochemistry(QWidget):
    def __init__(self, calc):
        super().__init__()
        self.calc = calc
        layout = QFormLayout(self)
        self.table = QTreeWidget()
        self.table.setHeaderLabels(["Propriedade", "Valor", "Unidade", "Origem"])
        self.table.setRootIsDecorated(False)
        layout.addRow(self.table)
        self.temperature = QDoubleSpinBox()
        self.temperature.setRange(0.01, 10000)
        self.temperature.setDecimals(2)
        self.temperature.setValue(calc.properties.get("temperature", {}).get("value") or 298.15)
        self.temperature.setSuffix(" K")
        layout.addRow("Temperatura para a componente vibracional", self.temperature)
        self.note = QLabel()
        self.note.setWordWrap(True)
        self.compute = QPushButton("Calcular contribuição vibracional")
        self.compute.setEnabled(bool(calc.properties.get("vibfreqs", {}).get("value")))
        layout.addRow(self.compute, self.note)
        self.compute.clicked.connect(self.calculate)
        self.show_extracted()

    def show_extracted(self):
        self.table.clear()
        properties = self.calc.properties
        neb = (
            ("neb_barrier", "Barreira direta da banda"),
            ("neb_reverse_barrier", "Barreira reversa da banda"),
            ("neb_ts_relative", "TS refinado · energia relativa ao reagente"),
            ("neb_ts_energy", "TS refinado · energia eletrônica"),
        )
        for key, name in (
            ("zpve", "ZPE"),
            ("enthalpy", "Entalpia"),
            ("entropy", "Entropia"),
            ("freeenergy", "Gibbs"),
            ("temperature", "Temperatura"),
            ("pressure", "Pressão"),
            ("totalenergy", "Energia total"),
        ) + tuple(entry for entry in neb if entry[0] in properties):
            record = properties.get(key)
            row = QTreeWidgetItem(
                [
                    name,
                    str(record["value"]) if record else "Indisponível",
                    (record.get("unit") or "") if record else "",
                    record["origin"] if record else "",
                ]
            )
            row.setData(0, Qt.ItemDataRole.UserRole, key)
            self.table.addTopLevelItem(row)

    def calculate(self):
        self.show_extracted()
        try:
            result = vibrational_thermo(self.calc.properties["vibfreqs"]["value"], self.temperature.value())
        except ValueError as error:
            self.note.setText(str(error))
            return
        for key, label, unit in (
            ("zpe_kJ_mol", "ZPE vibracional", "kJ/mol"),
            ("U_vib_kJ_mol", "U vibracional", "kJ/mol"),
            ("A_vib_kJ_mol", "Helmholtz vibracional", "kJ/mol"),
            ("S_vib_J_mol_K", "S vibracional", "J/(mol·K)"),
            ("Cv_vib_J_mol_K", "Cv vibracional", "J/(mol·K)"),
        ):
            self.table.addTopLevelItem(
                QTreeWidgetItem([label, f"{result[key]:.8g}", unit, "LQCViw · oscilador harmônico"])
            )
        self.note.setText(f"{result['modes']} modos positivos · {self.temperature.value():g} K")


class EnergyProfile(QWidget):
    def __init__(self, calculations, key):
        from pathlib import Path
        import pyqtgraph as pg
        from PySide6.QtWidgets import QComboBox
        from ...analysis.thermo import relative_profile

        super().__init__()
        self.calculations = calculations
        self.key = key
        self.names = [Path(c.source).name for c in calculations]
        self.values = relative_profile(calculations, key, 0, True)
        layout = QFormLayout(self)
        self.ref = QComboBox()
        self.ref.addItems(self.names)
        layout.addRow("Referência", self.ref)
        self.plot = pg.PlotWidget(background="w")
        layout.addRow(self.plot)
        self.plot.setLabel(
            "left", {"freeenergy": "ΔG", "enthalpy": "ΔH", "scfenergies": "ΔE SCF"}[key], units="kcal/mol"
        )
        self.plot.getAxis("bottom").setTicks([list(enumerate(self.names, 1))])
        self.note = QLabel()
        layout.addRow(self.note)
        export = QPushButton("Exportar perfil…")
        export.clicked.connect(self.export_dialog)
        layout.addRow(export)
        self.ref.currentIndexChanged.connect(self.draw)
        self.draw(0)

    def draw(self, reference):
        from ...analysis.thermo import relative_profile

        self.values = relative_profile(self.calculations, self.key, reference, True)
        self.plot.clear()
        self.plot.plot(range(1, len(self.values) + 1), self.values, pen="#3465a4", symbol="o")
        self.note.setText(
            "Diferenças molares em relação a "
            + self.names[reference]
            + " · condições conferidas pelo usuário."
        )

    def export_dialog(self):
        import csv
        from pathlib import Path
        from PySide6.QtWidgets import QFileDialog
        from pyqtgraph.exporters import SVGExporter, ImageExporter

        path, _ = QFileDialog.getSaveFileName(
            self, "Exportar perfil comparativo", "", "Tabela (*.csv);;Vetor (*.svg);;Imagem (*.png)"
        )
        if not path:
            return
        try:
            suffix = Path(path).suffix.lower()
            if suffix == ".csv":
                with Path(path).open("w", encoding="utf8", newline="") as fh:
                    writer = csv.writer(fh)
                    writer.writerow(["fonte", "propriedade", "referência", "diferença (kcal/mol)"])
                    for c, v in zip(self.calculations, self.values):
                        writer.writerow(
                            [c.source, self.key, self.calculations[self.ref.currentIndex()].source, v]
                        )
            elif suffix in (".svg", ".png"):
                (SVGExporter if suffix == ".svg" else ImageExporter)(self.plot.plotItem).export(path)
            else:
                raise ValueError("selecione CSV, PNG ou SVG")
        except (ValueError, OSError) as error:
            self.note.setText(str(error))
