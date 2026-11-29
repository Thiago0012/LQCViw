"""Local Molden-to-CUBE evaluation with an isolated, cancellable Python worker."""

import csv
import os
import numpy as np
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, QProcess, QProcessEnvironment
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QSizePolicy,
    QSplitter,
    QTabWidget,
    QTableView,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class FieldJob(QWidget):
    def __init__(self, window, source, destination, arguments, reopen):
        super().__init__()
        self.window, self.reopen = window, reopen
        self.destination = Path(destination)
        if self.destination.exists():
            raise ValueError("escolha um arquivo de saída novo")
        self.tmp = TemporaryDirectory(prefix=".lqcviw-", dir=self.destination.parent)
        self.result = Path(self.tmp.name) / "field"
        self.stopped = False
        self.ticket = window.ticket
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        layout = QVBoxLayout(self)
        self.message = QLabel(f"{Path(source).name} → {self.destination.name}")
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        bar = QHBoxLayout()
        bar.addWidget(self.progress)
        self.cancel_button = QPushButton("Cancelar")
        self.cancel_button.clicked.connect(self.cancel)
        bar.addWidget(self.cancel_button)
        layout.addLayout(bar)
        self.job = QProcess(self)
        env = QProcessEnvironment.systemEnvironment()
        if not env.contains("OMP_NUM_THREADS"):
            env.insert("OMP_NUM_THREADS", "1")
        self.job.setProcessEnvironment(env)
        self.job.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.job.readyReadStandardOutput.connect(self.read_output)
        self.job.finished.connect(self.finished)
        self.job.errorOccurred.connect(self.failed)
        self.log = ""
        self.job.start(
            sys.executable, ["-m", "lqcviw", str(source), *arguments, "--output", str(self.result)]
        )

    def read_output(self):
        self.log = (self.log + bytes(self.job.readAllStandardOutput()).decode(errors="replace"))[-4000:]

    def failed(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.finished(1, None)

    def finished(self, code, _status):
        self.read_output()
        self.progress.hide()
        self.cancel_button.setEnabled(False)
        success = False
        if self.stopped:
            message = "Operação cancelada."
        elif code:
            message = self.log.strip() or self.job.errorString()
        else:
            try:
                os.link(self.result, self.destination)
                success = True
                message = self.destination.name + " · " + self.log.strip()
            except OSError as error:
                message = str(error)
        self.message.setText(message)
        self.tmp.cleanup()
        self.window.statusBar().showMessage(message)
        if success and self.reopen and self.ticket == self.window.ticket and not self.window.closed:
            self.window.show_file(self.destination)

    def cancel(self):
        if self.job.state() != QProcess.ProcessState.NotRunning:
            self.stopped = True
            self.job.kill()
            self.job.waitForFinished(1500)


def choose_field(window, kind):
    if kind == "NCI":
        if window.calculation is None or window.calculation.volume is None:
            window.statusBar().showMessage("Abra um CUBE de densidade em e/bohr³.")
            return
        from ...io.wavefunction import DENSITY_HEADER

        quantity = window.calculation.properties.get("scalar_quantity")
        if quantity and window.calculation.volume.comments[0] != DENSITY_HEADER:
            window.statusBar().showMessage(
                f"NCI requer densidade eletrônica total. Campo aberto: {quantity['value']}."
            )
            return
        choice, ok = QInputDialog.getItem(
            window,
            "Densidade para NCI",
            "Grandeza do CUBE",
            ["Selecionar unidade", "Densidade eletrônica em e/bohr³"],
            editable=False,
        )
        if not ok or not choice.startswith("Densidade"):
            return
        source = window.calculation.source
        args = ["--nci-density"]
        extension = "CSV (*.csv)"
    else:
        source, _ = QFileDialog.getOpenFileName(
            window, "Função de onda Molden", "", "Molden (*.molden *.mold *.input);;Todos (*)"
        )
        if not source:
            return
        if kind == "Orbital":
            n, ok = QInputDialog.getInt(window, "Orbital molecular", "Índice no canal de spin", 1, 1, 100000)
            if not ok:
                return
            spin, ok = QInputDialog.getItem(
                window, "Orbital molecular", "Canal", ["alpha", "beta"], editable=False
            )
            if not ok:
                return
            args = ["--molden-orbital", str(n), "--spin", spin]
        elif kind == "MEP":
            charge, ok = QInputDialog.getInt(
                window, "Potencial eletrostático", "Carga do cálculo com todos os elétrons (e)", 0, -100, 100
            )
            if not ok:
                return
            args = ["--molden-mep", str(charge)]
        else:
            args = ["--molden-spin-density" if kind == "Spin" else "--molden-density"]
        n, ok = QInputDialog.getInt(window, "Grade do campo", "Pontos por eixo", 64, 8, 128)
        if not ok:
            return
        args.extend(["--grid-points", str(n)])
        extension = "CUBE (*.cube)"
    target, _ = QFileDialog.getSaveFileName(window, "Gravar novo arquivo", "", extension)
    if target:
        window.start_field(source, target, args, kind != "NCI")



class OrbitalTable(QAbstractTableModel):
    headings = ("Canal", "MO", "Energia (eV)", "Fronteira")

    def __init__(self, energies, homos, parent):
        super().__init__(parent)
        self.energies, self.homos = energies, homos
        self.offsets = np.cumsum([0] + [len(c) for c in energies])
        self.names = ("Espacial",) if len(energies) == 1 else ("α", "β")

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else int(self.offsets[-1])

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.headings)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return self.headings[section]
        return super().headerData(section, orientation, role)

    def indices(self, row):
        spin = int(np.searchsorted(self.offsets[1:], row, side="right"))
        return spin, int(row - self.offsets[spin])

    def frontier(self, spin, index):
        homo = self.homos[spin] if spin < len(self.homos) else None
        if homo is None:
            return ""
        if index == homo:
            return "HOMO"
        if index == homo + 1:
            return "LUMO"
        return ""

    def data(self, item, role=Qt.ItemDataRole.DisplayRole):
        if role != Qt.ItemDataRole.DisplayRole or not item.isValid():
            return None
        spin, index = self.indices(item.row())
        energy = self.energies[spin][index]
        return (self.names[spin], str(index + 1),
                f"{energy:.6f}" if np.isfinite(energy) else "Indisponível",
                self.frontier(spin,index))[item.column()]


class OrbitalLevels(QWidget):
    def __init__(self, calc):
        import pyqtgraph as pg

        super().__init__()
        self.calc = calc
        self.projection = self.projected_density = None
        self.partial_curves = []
        self.source = Path(calc.source)
        prop = calc.properties["moenergies"]
        self.energies = [np.asarray(c,dtype=float) for c in prop["value"]]
        self.origin = prop.get("origin", "moenergies")
        self.homos = calc.properties.get("homos", {}).get("value", [])
        self.selection = None
        self.grid = self.density = None
        layout = QVBoxLayout(self)
        split = QSplitter(Qt.Orientation.Horizontal)
        split.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
        split.setMinimumHeight(70)
        layout.addWidget(split, 1)
        self.tabs = QTabWidget()
        self.tabs.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
        split.addWidget(self.tabs)
        self.plot = pg.PlotWidget(background="w")
        self.tabs.addTab(self.plot, "Níveis")
        self.plot.setLabel("left", "Energia orbital", units="eV")
        self.plot.setLabel("bottom", "Índice do orbital (base 1)")
        self.model = OrbitalTable(self.energies, self.homos, self)
        self.table = QTableView()
        self.table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.selectionModel().currentRowChanged.connect(self.table_selected)
        split.addWidget(self.table)
        split.setStretchFactor(0, 2)
        split.setStretchFactor(1, 1)
        split.setSizes([700, 330])
        self.note = QLabel("Selecione um orbital na tabela ou no diagrama.")
        layout.addWidget(self.note)
        self.channels = []
        self.colors = ("#285785", "#ac5a25")
        for spin, energies in enumerate(self.energies):
            ids = np.flatnonzero(np.isfinite(energies))
            spots = pg.ScatterPlotItem(x=ids + 1, y=energies[ids], symbol="_", data=ids,
                                       size=13, pen=pg.mkPen(self.colors[spin], width=2))
            spots.sigClicked.connect(lambda _, points, ev, spin=spin: self.select(spin, points[0].data()))
            self.plot.addItem(spots)
            self.channels.append(spots)
        self.marker = pg.ScatterPlotItem(size=15, brush=None, pen=pg.mkPen("#9b5421", width=2))
        self.plot.addItem(self.marker)

        dos = QWidget()
        self.tabs.addTab(dos, "Densidade de estados")
        dos_layout = QVBoxLayout(dos)
        self.dos_plot = pg.PlotWidget(background="w")
        self.dos_plot.setLabel("bottom", "Energia orbital", units="eV")
        self.dos_plot.setLabel("left", "Densidade", units="orbitais/eV")
        self.dos_plot.getAxis("left").enableAutoSIPrefix(False)
        self.dos_plot.addLegend()
        self.curves = [self.dos_plot.plot(pen=pg.mkPen(self.colors[i], width=2), name=name)
                       for i,name in enumerate(self.model.names)]
        if calc.engine == "Molden":
            self.partial_curves = [self.dos_plot.plot(pen=pg.mkPen(self.colors[i], width=2,
                                   style=Qt.PenStyle.DashLine), name=f"PDOS {name}")
                                   for i, name in enumerate(self.model.names)]
        self.cursor = self.dos_plot.addLine(x=0, pen=pg.mkPen("#777777"))
        self.cursor.hide()
        dos_layout.addWidget(self.dos_plot)
        tools = QHBoxLayout()
        dos_layout.addLayout(tools)
        tools.addWidget(QLabel("FWHM (eV)"))
        self.width = QDoubleSpinBox()
        self.width.setRange(.01, 20)
        self.width.setDecimals(2)
        self.width.setSingleStep(.1)
        self.width.setValue(.5)
        self.width.setKeyboardTracking(False)
        tools.addWidget(self.width)
        self.spin = QComboBox()
        self.spin.addItems(self.model.names)
        self.spin.setToolTip("Canal usado para selecionar o orbital mais próximo ao clicar na curva")
        tools.addWidget(self.spin)
        if self.partial_curves:
            project = QPushButton("Projetar seleção")
            project.setToolTip("Projeção Löwdin sobre os átomos selecionados na cena")
            project.clicked.connect(self.request_projection)
            tools.addWidget(project)
        tools.addStretch()
        self.export = QPushButton("Exportar DOS…")
        tools.addWidget(self.export)
        self.export.clicked.connect(self.choose_export)
        self.width.valueChanged.connect(self.update_dos)
        self.tabs.currentChanged.connect(self.open_tab)
        self.dos_plot.scene().sigMouseClicked.connect(self.dos_clicked)
        dos_layout.addWidget(QLabel("Área integrada por canal = número de orbitais com energia publicada."))

    def request_projection(self):
        window = self.window()
        if not window.selected:
            self.note.setText("Selecione na cena os átomos que participarão da PDOS.")
            return
        window.start_job(self.calc.source, self.calc, window.frame, pdos=tuple(window.selected))

    def set_projection(self, ids, weights):
        self.projection = ids, weights
        self.update_dos()
        self.note.setText("Projeção Löwdin · átomos " + ", ".join(map(str, ids)))

    def open_tab(self, index):
        if index == 1 and self.grid is None:
            self.update_dos()

    def update_dos(self):
        from ...analysis.electronic import molecular_dos

        try:
            self.grid, self.density = molecular_dos(self.energies, self.width.value())
            if self.projection is not None:
                _, self.projected_density = molecular_dos(self.energies, self.width.value(), self.projection[1])
        except ValueError as error:
            self.grid = self.density = None
            self.note.setText(str(error))
            for curve in self.curves + self.partial_curves:
                curve.clear()
        else:
            for curve, values in zip(self.curves, self.density):
                curve.setData(self.grid, values)
            if self.projection is not None:
                for curve, values in zip(self.partial_curves, self.projected_density):
                    curve.setData(self.grid, values)
        self.export.setEnabled(self.grid is not None)

    def dos_clicked(self, event):
        view = self.dos_plot.getViewBox()
        if (self.grid is None or event.button() != Qt.MouseButton.LeftButton
                or not view.sceneBoundingRect().contains(event.scenePos())):
            return
        energy = view.mapSceneToView(event.scenePos()).x()
        spin = self.spin.currentIndex()
        levels = self.energies[spin]
        ids = np.flatnonzero(np.isfinite(levels))
        if len(ids):
            self.select(spin, int(ids[np.argmin(abs(levels[ids] - energy))]))

    def table_selected(self, index, _previous):
        if index.isValid():
            self.select(*self.model.indices(index.row()))

    def select(self, spin, index):
        if not 0 <= spin < len(self.energies) or not 0 <= index < len(self.energies[spin]):
            return
        self.selection = spin, index
        row = int(self.model.offsets[spin] + index)
        if self.table.currentIndex().row() != row:
            self.table.selectRow(row)
        self.spin.setCurrentIndex(spin)
        energy = self.energies[spin][index]
        if not np.isfinite(energy):
            self.note.setText("Energia indisponível para este orbital.")
            self.marker.clear()
            self.cursor.hide()
            return
        self.marker.setData([index + 1], [energy])
        self.cursor.setValue(energy)
        self.cursor.show()
        role = self.model.frontier(spin,index)
        channel = self.model.names[spin]
        details = ""
        if "mo_occupations" in self.calc.properties:
            occ = self.calc.properties["mo_occupations"]["value"][spin][index]
            details += f" · ocupação {occ:g} e"
        if self.projection is not None:
            ids, weights = self.projection
            details += f" · Löwdin {weights[spin][index]:.2%} em {list(ids)}"
        self.note.setText(f"MO {index + 1} {channel} · {role + ' · ' if role else ''}{energy:.6f} eV{details} · {self.origin}")

    def export_to(self, path):
        if self.grid is None or Path(path).resolve() == self.source.resolve():
            raise ValueError("Escolha um destino diferente do cálculo e uma DOS válida.")
        with Path(path).open("w",encoding="utf-8",newline="") as stream:
            writer = csv.writer(stream)
            extra = []
            if self.projection is not None:
                atoms = "_".join(map(str, self.projection[0]))
                extra = [f"PDOS_Lowdin_atomos_{atoms}_{name}_orbitais_por_eV" for name in self.model.names]
            writer.writerow(["arquivo", "origem", "FWHM_eV", "energia_eV",
                             *[f"DOS_{name}_orbitais_por_eV" for name in self.model.names], *extra])
            for i, energy in enumerate(self.grid):
                partial = self.projected_density[:, i] if self.projection is not None else ()
                writer.writerow([self.source.name,self.origin,self.width.value(),energy,*self.density[:,i],*partial])

    def choose_export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Exportar densidade de estados", "", "CSV (*.csv)")
        if path:
            try:
                self.export_to(path)
            except (OSError, ValueError) as error:
                self.note.setText(str(error))
