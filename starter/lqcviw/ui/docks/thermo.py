"""Inspect extracted thermochemistry and calculate the harmonic vibrational part."""
from PySide6.QtWidgets import (QDoubleSpinBox, QFormLayout, QLabel, QPushButton, QTreeWidget, QTreeWidgetItem, QWidget)

from ...analysis.thermo import vibrational_thermo


class Thermochemistry(QWidget):
    def __init__(self, calc):
        super().__init__()
        self.calc=calc
        layout=QFormLayout(self)
        self.table=QTreeWidget()
        self.table.setHeaderLabels(["Propriedade","Valor","Unidade","Origem"])
        self.table.setRootIsDecorated(False)
        layout.addRow(self.table)
        self.temperature=QDoubleSpinBox()
        self.temperature.setRange(.01,10000)
        self.temperature.setDecimals(2)
        self.temperature.setValue(calc.properties.get("temperature",{}).get("value") or 298.15)
        self.temperature.setSuffix(" K")
        layout.addRow("Temperatura para a componente vibracional",self.temperature)
        self.note=QLabel()
        self.note.setWordWrap(True)
        self.compute=QPushButton("Calcular contribuição vibracional")
        self.compute.setEnabled(bool(calc.properties.get("vibfreqs",{}).get("value")))
        layout.addRow(self.compute,self.note)
        self.compute.clicked.connect(self.calculate)
        self.show_extracted()

    def show_extracted(self):
        self.table.clear()
        for key,name in (("zpve","ZPE"),("enthalpy","Entalpia"),("entropy","Entropia"),("freeenergy","Gibbs"),
                         ("temperature","Temperatura"),("pressure","Pressão"),("totalenergy","Energia total")):
            record=self.calc.properties.get(key)
            self.table.addTopLevelItem(QTreeWidgetItem([name,str(record["value"]) if record else "Indisponível",
                                                         (record.get("unit") or "") if record else "",
                                                         record["origin"] if record else ""]))

    def calculate(self):
        self.show_extracted()
        try:
            result=vibrational_thermo(self.calc.properties["vibfreqs"]["value"],self.temperature.value())
        except ValueError as error:
            self.note.setText(str(error))
            return
        for key,label,unit in (("zpe_kJ_mol","ZPE vibracional","kJ/mol"),("U_vib_kJ_mol","U vibracional","kJ/mol"),
                            ("A_vib_kJ_mol","Helmholtz vibracional","kJ/mol"),("S_vib_J_mol_K","S vibracional","J/(mol·K)"),
                            ("Cv_vib_J_mol_K","Cv vibracional","J/(mol·K)")):
            self.table.addTopLevelItem(QTreeWidgetItem([label,f"{result[key]:.8g}",unit,"LQCViw · oscilador harmônico"]))
        self.note.setText(f'{result["modes"]} modos positivos · {self.temperature.value():g} K')
