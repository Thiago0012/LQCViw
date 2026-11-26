"""Local Molden-to-CUBE evaluation with an isolated, cancellable Python worker."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PySide6.QtCore import QProcess, QProcessEnvironment
from PySide6.QtWidgets import (QFileDialog, QHBoxLayout, QInputDialog, QLabel, QProgressBar,
                               QPushButton, QVBoxLayout, QWidget)


class FieldJob(QWidget):
    def __init__(self, window, source, destination, arguments, reopen):
        super().__init__()
        self.window, self.reopen = window, reopen
        self.destination = Path(destination)
        if self.destination.exists():
            raise ValueError("escolha um arquivo de saída novo")
        self.tmp = TemporaryDirectory(prefix=".lqcviw-", dir=self.destination.parent)
        self.result = Path(self.tmp.name)/"field"
        self.stopped = False
        self.ticket = window.ticket
        self.progress = QProgressBar()
        self.progress.setRange(0,0)
        layout = QVBoxLayout(self)
        self.message = QLabel(f"{Path(source).name} → {self.destination.name}")
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        bar=QHBoxLayout()
        bar.addWidget(self.progress)
        self.cancel_button=QPushButton("Cancelar")
        self.cancel_button.clicked.connect(self.cancel)
        bar.addWidget(self.cancel_button)
        layout.addLayout(bar)
        self.job=QProcess(self)
        env=QProcessEnvironment.systemEnvironment()
        if not env.contains("OMP_NUM_THREADS"):
            env.insert("OMP_NUM_THREADS","1")
        self.job.setProcessEnvironment(env)
        self.job.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.job.readyReadStandardOutput.connect(self.read_output)
        self.job.finished.connect(self.finished)
        self.job.errorOccurred.connect(self.failed)
        self.log = ""
        self.job.start(sys.executable,["-m","lqcviw",str(source),*arguments,"--output",str(self.result)])

    def read_output(self):
        self.log=(self.log+bytes(self.job.readAllStandardOutput()).decode(errors="replace"))[-4000:]

    def failed(self, error):
        if error==QProcess.ProcessError.FailedToStart:
            self.finished(1,None)

    def finished(self, code, _status):
        self.read_output()
        self.progress.hide()
        self.cancel_button.setEnabled(False)
        success=False
        if self.stopped:
            message="Operação cancelada."
        elif code:
            message=self.log.strip() or self.job.errorString()
        else:
            try:
                os.link(self.result,self.destination)
                success=True
                message=self.destination.name+" · "+self.log.strip()
            except OSError as error:
                message=str(error)
        self.message.setText(message)
        self.tmp.cleanup()
        self.window.statusBar().showMessage(message)
        if success and self.reopen and self.ticket==self.window.ticket and not self.window.closed:
            self.window.show_file(self.destination)

    def cancel(self):
        if self.job.state()!=QProcess.ProcessState.NotRunning:
            self.stopped=True
            self.job.kill()
            self.job.waitForFinished(1500)


def choose_field(window, kind):
    if kind=="NCI":
        if window.calculation is None or window.calculation.volume is None:
            window.statusBar().showMessage("Abra um CUBE de densidade em e/bohr³.")
            return
        choice,ok=QInputDialog.getItem(window,"Densidade para NCI","Grandeza do CUBE",
                                        ["Selecionar unidade","Densidade eletrônica em e/bohr³"],editable=False)
        if not ok or not choice.startswith("Densidade"):
            return
        source=window.calculation.source
        args=["--nci-density"]
        extension="CSV (*.csv)"
    else:
        source,_=QFileDialog.getOpenFileName(window,"Função de onda Molden","","Molden (*.molden *.mold *.input);;Todos (*)")
        if not source:
            return
        if kind=="Orbital":
            n,ok=QInputDialog.getInt(window,"Orbital molecular","Índice no canal de spin",1,1,100000)
            if not ok:
                return
            spin,ok=QInputDialog.getItem(window,"Orbital molecular","Canal",["alpha","beta"],editable=False)
            if not ok:
                return
            args=["--molden-orbital",str(n),"--spin",spin]
        else:
            args=["--molden-density"]
        n,ok=QInputDialog.getInt(window,"Grade do campo","Pontos por eixo",64,8,128)
        if not ok:
            return
        args.extend(["--grid-points",str(n)])
        extension="CUBE (*.cube)"
    target,_=QFileDialog.getSaveFileName(window,"Gravar novo arquivo","",extension)
    if target:
        window.start_field(source,target,args,kind!="NCI")
