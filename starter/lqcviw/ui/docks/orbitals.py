"""Local Molden-to-CUBE evaluation with an isolated, cancellable Python worker."""

import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PySide6.QtCore import QProcess, QProcessEnvironment
from PySide6.QtWidgets import (
    QFileDialog,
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
        quantity = window.calculation.properties.get("scalar_quantity")
        if quantity:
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


class OrbitalLevels(QWidget):
    def __init__(self, calc):
        import numpy as np
        import pyqtgraph as pg

        self.energies = calc.properties["moenergies"]["value"]
        super().__init__()
        layout = QVBoxLayout(self)
        self.plot = pg.PlotWidget(background="w")
        layout.addWidget(self.plot)
        self.plot.setLabel("left", "Energia orbital", units="eV")
        self.plot.setLabel("bottom", "Índice do orbital (base 1)")
        self.note = QLabel("Selecione um nível para consultar seu valor.")
        layout.addWidget(self.note)
        self.homos = calc.properties.get("homos", {}).get("value", [])
        self.channels = []
        for spin, energies in enumerate(self.energies):
            ids = [i for i, value in enumerate(energies) if value is not None and np.isfinite(value)]
            spots = pg.ScatterPlotItem(
                x=[i + 1 for i in ids],
                y=[energies[i] for i in ids],
                symbol="_",
                data=ids,
                size=13,
                pen=pg.mkPen(("#285785", "#ac5a25")[spin % 2], width=2),
            )
            spots.sigClicked.connect(lambda _, points, ev, spin=spin: self.select(spin, points[0].data()))
            self.plot.addItem(spots)
            self.channels.append(spots)
        self.marker = pg.ScatterPlotItem(size=15, brush=None, pen=pg.mkPen("#9b5421", width=2))
        self.plot.addItem(self.marker)

    def select(self, spin, index):
        if spin >= len(self.energies) or not 0 <= index < len(self.energies[spin]):
            return
        energy = self.energies[spin][index]
        if energy is None:
            self.note.setText("Energia indisponível para este orbital.")
            self.marker.clear()
            return
        self.marker.setData([index + 1], [energy])
        homo = self.homos[spin] if spin < len(self.homos) else None
        role = " · HOMO" if index == homo else " · LUMO" if homo is not None and index == homo + 1 else ""
        channel = (" α" if spin == 0 else " β") if len(self.energies) > 1 else ""
        self.note.setText(f"MO {index + 1}{channel}{role} · {energy:.6f} eV · cclib:moenergies")
