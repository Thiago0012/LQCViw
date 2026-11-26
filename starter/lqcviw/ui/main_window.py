"""Main desktop window and asynchronous document loading."""
from concurrent.futures import CancelledError
from pathlib import Path
from tempfile import TemporaryDirectory
import math
import os

from PySide6.QtCore import QObject, QRunnable, QThreadPool, QTimer, QSettings, Qt, Signal, Slot
from PySide6.QtWidgets import (
    QDockWidget, QFileDialog, QLabel, QMainWindow, QPlainTextEdit, QProgressBar,
    QInputDialog, QSlider, QTreeWidget, QTreeWidgetItem,
)
from PySide6.QtGui import QAction

from ..analysis.geometry import angle, dihedral, distance
from ..export.images import write_png
from ..export.tables import write_coordinates
from ..project.store import read_project, save_project
from ..editor.commands import move_atom
from ..io.input_writer import write_xyz
from ..io.registry import load
from ..io.xyz import ELEMENTS
from ..model.connectivity import infer_bonds
from ..render.camera import frame_all, set_orthographic
from ..render.styles import STYLES
from ..services.tasks import Cancellation
from .viewer import Viewer


class LoadSignals(QObject):
    progress = Signal(int, int)
    finished = Signal(int, object, str)


class LoadJob(QRunnable):
    def __init__(self, ticket, path, calculation=None, frame=None, isovalue=None, source_job=None, hessian_masses=None):
        super().__init__()
        self.hessian_masses = hessian_masses
        self.source_job = source_job
        self.isovalue = isovalue
        self.ticket = ticket
        self.path = path
        self.calculation = calculation
        self.frame = frame
        self.cancel = Cancellation()
        self.signals = LoadSignals()

    def report(self, start, width, fraction):
        self.signals.progress.emit(self.ticket, round(start + width * fraction))

    def run(self):
        try:
            calculation = self.calculation
            if calculation is None:
                calculation = load(
                    self.path, cancel=self.cancel, source_job=self.source_job, hessian_masses=self.hessian_masses,
                    progress=lambda fraction: self.report(0, 65, fraction),
                )
            self.cancel.check()
            frame = len(calculation.coords_angstrom) - 1 if self.frame is None else self.frame
            if not 0 <= frame < len(calculation.coords_angstrom):
                raise ValueError("quadro de projeto indisponível")
            self.report(65, 0, 0)
            bonds = calculation.bonds
            if bonds is None and calculation.metadata.get("pbc"):
                bonds = ()
            if bonds is None:
                bonds = infer_bonds(
                    calculation.atomic_numbers, calculation.coords_angstrom[frame], cancel=self.cancel,
                    progress=lambda fraction: self.report(65, 34, fraction),
                )
            meshes = []
            if self.isovalue is not None:
                from ..render.volumes import isosurface
                for level in (self.isovalue, -self.isovalue):
                    self.cancel.check()
                    mesh = isosurface(calculation.volume, level)
                    if mesh.GetNumberOfPoints():
                        meshes.append((level, mesh))
                if not meshes:
                    raise ValueError("nenhum dos isovalores cruza o campo")
            self.cancel.check()
        except CancelledError:
            self.signals.finished.emit(self.ticket, None, "Operação cancelada")
        except Exception as error:
            self.signals.finished.emit(self.ticket, None, f"Falha ao abrir: {error}")
        else:
            self.signals.finished.emit(self.ticket, (calculation, frame, bonds, meshes), "")


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("LQCViw")
        self.resize(1180, 740)
        self.viewer = Viewer(self)
        self.setCentralWidget(self.viewer)
        self.viewer.picked.connect(self.pick_atom)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabel("Cálculo")
        self.props = QPlainTextEdit()
        self.props.setReadOnly(True)
        self._dock("Arquivos", self.tree, Qt.DockWidgetArea.LeftDockWidgetArea)
        self._dock("Propriedades", self.props, Qt.DockWidgetArea.RightDockWidgetArea)
        self.progress = QProgressBar()
        self.progress.hide()
        self.statusBar().addPermanentWidget(self.progress)
        self.frame_slider = QSlider(Qt.Orientation.Horizontal)
        self.frame_slider.setTracking(False)
        self.frame_slider.setEnabled(False)
        self.frame_slider.valueChanged.connect(self.change_frame)
        self.frame_info = QLabel("Quadro —")
        self.statusBar().addPermanentWidget(self.frame_info)
        self.statusBar().addPermanentWidget(self.frame_slider)

        self.calculation = None
        self.frame = None
        self.selected = []
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        self.jobs = {}
        self.ticket = 0
        self.closed = False
        self.undo_state = None
        self.redo_state = None
        self.analysis_dock = None
        self.mode_timer = QTimer(self)
        self.mode_timer.setInterval(50)
        self.mode_timer.timeout.connect(self.advance_mode)
        self.current_bonds = ()
        self._menus()
        self.settings = QSettings("LQC", "LQCViw")
        if self.settings.contains("layout"):
            self.restoreState(self.settings.value("layout"))
        self.viewer.Initialize()

    def _dock(self, title, widget, area):
        dock = QDockWidget(title, self)
        dock.setObjectName(title)
        dock.setWidget(widget)
        self.addDockWidget(area, dock)
        return dock

    def _menus(self):
        names = ("Editor", "Arquivos", "Visualizador", "Análise", "Ferramentas", "Ajuda")
        menus = {name: self.menuBar().addMenu(name) for name in names}
        menus["Editor"].addAction("Limpar seleção", self.clear_selection, "Esc")
        menus["Editor"].addAction("Editar coordenadas do átomo…", self.edit_atom)
        menus["Editor"].addAction("Desfazer edição", self.undo_edit, "Ctrl+Z")
        menus["Editor"].addAction("Refazer edição", self.redo_edit, "Ctrl+Shift+Z")
        menus["Arquivos"].addAction("Exportar estrutura XYZ…", self.export_xyz)
        menus["Arquivos"].addAction("Abrir…", self.open_file, "Ctrl+O")
        menus["Arquivos"].addAction("Abrir Hessiana FCHK…", self.open_hessian)
        menus["Arquivos"].addAction("Abrir execução Gaussian/ORCA…", self.open_selected_job)
        menus["Arquivos"].addAction("Abrir projeto…", self.open_project)
        menus["Arquivos"].addAction("Salvar projeto…", self.save_current_project)
        menus["Arquivos"].addAction("Exportar coordenadas CSV…", self.export_csv)
        menus["Arquivos"].addAction("Exportar imagem PNG…", self.export_png)
        self.cancel_action = menus["Arquivos"].addAction("Cancelar operação", self.cancel_job)
        self.cancel_action.setEnabled(False)
        menus["Arquivos"].addAction("Sair", self.close, "Ctrl+Q")
        view = menus["Visualizador"]
        for dock in self.findChildren(QDockWidget):
            view.addAction(dock.toggleViewAction())
        view.addAction("Enquadrar", self.reset_camera, "Home")
        projection = QAction("Projeção ortográfica", self, checkable=True)
        projection.toggled.connect(self.set_projection)
        view.addAction(projection)
        styles = view.addMenu("Representação")
        for style in STYLES:
            styles.addAction(style, lambda checked=False, style=style: self.viewer.scene.set_style(style))
        menus["Análise"].addAction("Medir seleção (2 a 4 átomos)", self.measure)
        menus["Análise"].addAction("Animar modo vibracional…", self.select_mode)
        menus["Análise"].addAction("Encerrar animação", self.stop_mode)
        menus["Análise"].addAction("Perfil de energias", self.show_energies)
        menus["Análise"].addAction("Isosuperfície CUBE…", self.show_cube)
        for kind in ("IR", "Raman", "UV-vis"):
            menus["Análise"].addAction(f"Espectro {kind}", lambda checked=False, kind=kind: self.show_spectrum(kind))
        menus["Ferramentas"].addAction("Ajustar à janela", self.reset_camera)
        menus["Ajuda"].addAction(
            "Como medir", lambda: self.statusBar().showMessage("Clique em 2, 3 ou 4 átomos na ordem da medida.")
        )

    def reset_camera(self):
        scene = self.viewer.scene
        frame_all(scene.renderer)
        scene.window.Render()

    def set_projection(self, enabled):
        scene = self.viewer.scene
        set_orthographic(scene.renderer, enabled)
        scene.window.Render()

    def open_file(self):
        name, _ = QFileDialog.getOpenFileName(
            self, "Abrir cálculo", "", "Estruturas e cálculos (*.xyz *.extxyz *.trj *.cif *.out *.log *.fchk *.mol *.sdf *.cube *.cub *.vasp POSCAR CONTCAR);;Todos (*)"
        )
        if name:
            self.show_file(name)

    def open_hessian(self):
        path, _ = QFileDialog.getOpenFileName(self, "Hessiana cartesiana", "", "FCHK (*.fchk *.fch);;Todos (*)")
        if not path:
            return
        value, ok = QInputDialog.getText(self, "Massas isotópicas", "Use o campo vazio para as massas do FCHK ou informe uma massa (u) por átomo.")
        if ok:
            try:
                masses = [float(x) for x in value.split()]
            except ValueError:
                self.statusBar().showMessage("Use valores numéricos separados por espaços.")
                return
            self.start_job(path, hessian_masses=masses)

    def open_selected_job(self):
        path, _ = QFileDialog.getOpenFileName(self, "Arquivo composto", "", "Outputs (*.log *.out);;Todos (*)")
        if path:
            number, ok = QInputDialog.getInt(self, "Execução independente", "Índice no arquivo", 1, 1)
            if ok:
                self.start_job(path, source_job=number)

    def _save(self, title, filters, writer, *, staged=True):
        if self.calculation is None:
            self.statusBar().showMessage("Abra um cálculo primeiro.")
            return
        path, _ = QFileDialog.getSaveFileName(self, title, "", filters)
        if path:
            try:
                target = Path(path)
                if target.resolve() == Path(self.calculation.source).resolve():
                    raise ValueError("Escolha um destino diferente do arquivo de cálculo.")
                if not staged:
                    writer(target)
                    self.statusBar().showMessage(f"Projeto salvo: {target.name}")
                    return
                with TemporaryDirectory(dir=target.parent) as scratch:
                    temporary = Path(scratch) / target.name
                    writer(temporary)
                    os.replace(temporary, target)
            except (OSError, ValueError) as error:
                self.statusBar().showMessage(str(error))
            else:
                self.statusBar().showMessage(f"Arquivo salvo: {Path(path).name}")

    def edit_atom(self):
        if len(self.selected) != 1:
            self.statusBar().showMessage("Selecione um átomo para editar.")
            return
        atom = self.selected[0]
        xyz = self.calculation.coords_angstrom[self.frame, atom - 1]
        value, ok = QInputDialog.getText(self, "Coordenadas cartesianas", "x y z (Å)",
                                         text=" ".join(f"{x:.9g}" for x in xyz))
        if ok:
            try:
                edited = move_atom(self.calculation, self.frame, atom, value.split())
            except ValueError as exc:
                self.statusBar().showMessage(str(exc))
                return
            self.undo_state, self.redo_state = (self.calculation, self.frame), None
            self.start_job(edited.source, edited, 0)

    def undo_edit(self):
        if self.undo_state and not self.jobs:
            self.redo_state = (self.calculation, self.frame)
            calc, frame = self.undo_state
            self.undo_state = None
            self.start_job(calc.source, calc, frame)

    def redo_edit(self):
        if self.redo_state and not self.jobs:
            self.undo_state = (self.calculation, self.frame)
            calc, frame = self.redo_state
            self.redo_state = None
            self.start_job(calc.source, calc, frame)

    def export_xyz(self):
        self._save("Exportar estrutura", "XYZ (*.xyz)", lambda p: write_xyz(p, self.calculation, self.frame))

    def export_csv(self):
        self._save("Exportar coordenadas", "CSV (*.csv)",
                   lambda path: write_coordinates(path, self.calculation, self.frame))

    def export_png(self):
        self._save("Exportar imagem", "PNG (*.png)",
                   lambda path: write_png(path, self.viewer.scene.window))

    def save_current_project(self):
        if self.calculation and self.calculation.metadata.get("edited"):
            self.statusBar().showMessage("Exporte e abra o XYZ editado antes de salvar o projeto.")
            return
        self._save("Salvar projeto", "Projeto LQCViw (*.json)",
                   lambda path: save_project(path, self.calculation.source, self.frame,
                                             source_job=self.calculation.metadata.get("source_job"),
                                             hessian_masses=self.calculation.metadata.get("hessian_masses")), staged=False)

    def open_project(self):
        path, _ = QFileDialog.getOpenFileName(self, "Abrir projeto", "", "Projeto LQCViw (*.json)")
        if path:
            try:
                source, frame, reader = read_project(path, include_reader=True)
            except (OSError, ValueError) as error:
                self.statusBar().showMessage(str(error))
            else:
                self.start_job(source, frame=frame, **reader)

    def select_mode(self):
        if not self.calculation:
            return
        frequencies = self.calculation.properties.get("vibfreqs", {}).get("value", [])
        if not frequencies or "vibdisps" not in self.calculation.properties:
            self.statusBar().showMessage("Vetores e frequências vibracionais indisponíveis.")
            return
        if len(self.calculation.coords_angstrom) > 1 and self.frame != len(self.calculation.coords_angstrom) - 1:
            self.statusBar().showMessage("Selecione a geometria final para visualizar os modos reportados.")
            return
        if self.calculation.metadata.get("gaussian_internal_steps"):
            self.statusBar().showMessage("Abra a etapa vibracional isolada para associar os vetores à geometria.")
            return
        labels = [f"{i + 1} · {value} cm⁻¹" for i, value in enumerate(frequencies)]
        choice, ok = QInputDialog.getItem(self, "Modo vibracional", "Modo no quadro atual", labels, editable=False)
        if ok:
            self.mode_index = labels.index(choice)
            self.mode_tick = 0
            self.mode_timer.start()

    def advance_mode(self):
        from ..analysis.vibrations import mode_geometry
        self.mode_tick += 1
        calc = self.calculation
        try:
            points = mode_geometry(calc, self.mode_index, 0.5, self.mode_tick * math.pi / 10, frame=self.frame)
            self.viewer.scene.show(calc.atomic_numbers, points, self.current_bonds, calc.atom_ids, reset=False)
            self.statusBar().showMessage(f"Modo {self.mode_index + 1} · movimento ilustrativo · medidas na geometria original")
        except (ValueError, IndexError) as error:
            self.stop_mode()
            self.statusBar().showMessage(str(error))

    def stop_mode(self):
        if self.mode_timer.isActive():
            self.mode_timer.stop()
            calc = self.calculation
            self.viewer.scene.show(calc.atomic_numbers, calc.coords_angstrom[self.frame],
                                   self.current_bonds, calc.atom_ids, reset=False)

    def show_energies(self):
        import pyqtgraph as pg
        import numpy as np
        from ..analysis.thermo import relative_eh
        if self.calculation is None:
            return
        props = self.calculation.properties
        plot = pg.PlotWidget(background="w")
        plot.addLegend()
        if "conformerenergies" in props:
            energies = props["conformerenergies"]["value"]
            plot.plot(relative_eh(energies, int(np.argmin(energies))), symbol="o", pen="#2060a0")
            plot.setLabel("left", "Energia relativa", units="kcal/mol")
            plot.setLabel("bottom", "Índice do confôrmero (base zero)")
        elif "scanenergies" in props:
            plot.plot(props["scanenergies"]["value"], symbol="o", pen="#2060a0", name="SCAN")
            plot.setLabel("left", "Energia do SCAN", units="eV")
            plot.setLabel("bottom", "Ponto do SCAN (base zero)")
        elif "scfenergies" in props:
            plot.plot(props["scfenergies"]["value"], symbol="o", pen="#2060a0", name="SCF")
            plot.setLabel("left", "Energia SCF", units="eV")
            plot.setLabel("bottom", "Índice do resultado SCF (base zero)")
        else:
            plot.deleteLater()
            self.statusBar().showMessage("Série de energias indisponível.")
            return
        self.set_analysis("Energias", plot)

    def set_analysis(self, name, widget):
        if self.analysis_dock is not None:
            self.analysis_dock.deleteLater()
        self.analysis_dock = self._dock(name, widget, Qt.DockWidgetArea.BottomDockWidgetArea)

    def show_cube(self):
        if self.calculation is None or self.calculation.volume is None:
            self.statusBar().showMessage("Abra um arquivo CUBE com um campo escalar.")
            return
        level, ok = QInputDialog.getDouble(self, "Isosuperfície", "Magnitude do isovalor ± (unidade do arquivo)",
                                           0.03, 0.000001, 1e6, 6)
        if ok:
            self.start_job(self.calculation.source, self.calculation, self.frame, isovalue=level)

    def show_spectrum(self, kind="IR"):
        from .docks.spectra import spectrum_plot

        if self.calculation is None:
            self.statusBar().showMessage("Abra um cálculo primeiro.")
            return
        try:
            plot = spectrum_plot(self.calculation, kind)
        except ValueError as error:
            self.statusBar().showMessage(str(error))
            return
        self.set_analysis(f"Espectro {kind}", plot)

    def show_file(self, path):
        self.start_job(path)

    def start_job(self, path, calculation=None, frame=None, isovalue=None, source_job=None, hessian_masses=None):
        self.stop_mode()
        self.cancel_job()
        self.ticket += 1
        job = LoadJob(self.ticket, path, calculation, frame, isovalue, source_job, hessian_masses)
        job.signals.progress.connect(self.update_progress)
        job.signals.finished.connect(self.finish_job)
        self.jobs[self.ticket] = job
        self.progress.setValue(0)
        self.progress.show()
        self.cancel_action.setEnabled(True)
        self.statusBar().showMessage(f"Processando {Path(path).name}…")
        self.pool.start(job)

    def cancel_job(self):
        job = self.jobs.get(self.ticket)
        if job:
            job.cancel.cancel()

    @Slot(int, int)
    def update_progress(self, ticket, value):
        if ticket == self.ticket and not self.closed:
            self.progress.setValue(value)

    @Slot(int, object, str)
    def finish_job(self, ticket, result, message):
        job = self.jobs.pop(ticket, None)
        if ticket != self.ticket or self.closed:
            return
        self.progress.hide()
        self.cancel_action.setEnabled(False)
        if job:
            try:
                job.cancel.check()
            except CancelledError:
                result, message = None, "Operação cancelada"
        if result is None:
            self.sync_slider()
            self.statusBar().showMessage(message)
            return
        calculation, frame, bonds, meshes = result
        is_new = calculation is not self.calculation
        try:
            self.viewer.scene.show(
                calculation.atomic_numbers, calculation.coords_angstrom[frame], bonds,
                calculation.atom_ids, reset=is_new,
            )
            if meshes or self.viewer.scene.surfaces:
                self.viewer.scene.set_surfaces(meshes)
        except ValueError as error:
            self.sync_slider()
            self.statusBar().showMessage(str(error))
            return
        if is_new:
            if job and job.calculation is None:
                self.undo_state = self.redo_state = None
            if self.analysis_dock is not None:
                self.analysis_dock.deleteLater()
                self.analysis_dock = None
            self.selected.clear()
            self.tree.clear()
            self.tree.addTopLevelItem(QTreeWidgetItem([Path(calculation.source).name]))
        self.calculation, self.frame, self.current_bonds = calculation, frame, bonds
        self.sync_slider()
        self.describe()
        if calculation.bonds is not None:
            message = f"{len(bonds)} ligações da tabela de conectividade"
        elif calculation.metadata.get("pbc"):
            message = "Célula periódica · coordenadas da célula primária"
        else:
            message = f"{len(bonds)} ligações inferidas por distância"
        self.statusBar().showMessage(message)

    def sync_slider(self):
        if self.calculation is None:
            return
        count = len(self.calculation.coords_angstrom)
        self.frame_slider.blockSignals(True)
        self.frame_slider.setRange(0, count - 1)
        self.frame_slider.setValue(self.frame)
        self.frame_slider.blockSignals(False)
        self.frame_slider.setEnabled(count > 1)
        self.frame_info.setText(f"Quadro {self.frame + 1}/{count}")

    def change_frame(self, frame):
        if self.calculation is not None and (frame != self.frame or self.ticket in self.jobs):
            self.start_job(self.calculation.source, self.calculation, frame)

    def describe(self):
        calculation = self.calculation
        if calculation is None:
            return
        lines = [
            f"Motor: {calculation.engine}", f"Átomos: {len(calculation.atom_ids)}",
            f"Estado da execução: {calculation.status}",
        ]
        if calculation.metadata.get("source_job"):
            lines.append(f"Execução no arquivo: {calculation.metadata['source_job']}")
        if calculation.metadata.get("property_scope"):
            lines.append(calculation.metadata["property_scope"])
        if calculation.frame_comments:
            lines.append(calculation.frame_comments[self.frame])
        for key, prop in calculation.properties.items():
            value = prop["value"]
            if isinstance(value, (dict, list)):
                value = f"{len(value)} entradas"
            lines.append(f"{key}: {value} {prop['unit'] or ''} [{prop['origin']}]")
        if self.selected:
            labels = [f"{ELEMENTS[calculation.atomic_numbers[i - 1]]}{i}" for i in self.selected]
            lines.append("Seleção: " + " → ".join(labels))
        self.props.setPlainText("\n".join(lines))

    def clear_selection(self):
        self.selected.clear()
        self.describe()

    @Slot(int)
    def pick_atom(self, atom_id):
        if atom_id in self.selected:
            self.selected.remove(atom_id)
        else:
            self.selected = [*self.selected[-3:], atom_id]
        self.describe()
        self.measure()

    def measure(self):
        count = len(self.selected)
        if count < 2 or self.calculation is None:
            self.statusBar().showMessage("Selecione 2, 3 ou 4 átomos.")
            return
        points = self.calculation.coords_angstrom[self.frame, [i - 1 for i in self.selected]]
        operation, unit = {2: (distance, "Å"), 3: (angle, "°"), 4: (dihedral, "°")}[count]
        try:
            value = operation(*points)
        except ValueError as error:
            self.statusBar().showMessage(str(error))
        else:
            self.statusBar().showMessage(f"Medida: {value:.4f} {unit}")

    def closeEvent(self, event):
        self.settings.setValue("layout", self.saveState())
        self.closed = True
        self.mode_timer.stop()
        for job in self.jobs.values():
            job.cancel.cancel()
        self.pool.clear()
        self.viewer.Finalize()
        super().closeEvent(event)
