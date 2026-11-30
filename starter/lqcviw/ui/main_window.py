"""Main desktop window and asynchronous document loading."""

from concurrent.futures import CancelledError
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
import math
import os

from PySide6.QtCore import QObject, QRunnable, QThreadPool, QTimer, QSettings, QSize, Qt, Signal, Slot
from PySide6.QtWidgets import (
    QDockWidget,
    QComboBox,
    QFileDialog,
    QLabel,
    QMainWindow,
    QMenu,
    QSizePolicy,
    QPlainTextEdit,
    QProgressBar,
    QInputDialog,
    QSlider,
    QSplitter,
    QStackedWidget,
    QToolBar,
    QToolButton,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QSpinBox,
    QMessageBox,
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
from ..model.abp import perceive
from ..render.camera import set_orthographic
from ..render.styles import STYLES
from ..services.tasks import Cancellation
from .viewer import Viewer
from .preferences import apply_light_theme, icon
from .docks.properties import CATEGORIES, Properties, identity
from .docks.workbench import Explorer, Results


class LoadSignals(QObject):
    progress = Signal(int, int)
    finished = Signal(int, object, str)


class LoadJob(QRunnable):
    def __init__(
        self,
        ticket,
        path,
        calculation=None,
        frame=None,
        isovalue=None,
        source_job=None,
        hessian_masses=None,
        analyze_contacts=False,
        neb_images=None,
    ):
        super().__init__()
        self.perception_mode = "auto"
        self.perception = None
        self.pair_limits = {}
        self.critic2 = None
        self.pdos = None
        self.mapped_potential = None
        self.population_file = None
        self.valence_charge = None
        self.velocity_selection = None
        self.displacements = None
        self.supercell_export = None
        self.periodic_site = None
        self.rdf = None
        self.profile = None
        self.irc_pair = None
        self.mechanism_comparison = None
        self.compare_with = None
        self.neb_images = neb_images
        self.analyze_contacts = analyze_contacts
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
            if self.critic2 is not None:
                from ..integrations.critic2 import run_critic2

                result = run_critic2(self.critic2, self.calculation, cancel=self.cancel)
                self.signals.finished.emit(self.ticket, result, "")
                return
            if self.pdos is not None:
                import numpy as np
                from ..io.wavefunction import read_molden_calculation

                calc, weights = read_molden_calculation(self.path, projected_atoms=self.pdos, cancel=self.cancel)
                current = self.calculation
                if (not np.array_equal(calc.atomic_numbers, current.atomic_numbers)
                        or not np.array_equal(calc.coords_angstrom, current.coords_angstrom)
                        or calc.properties != current.properties):
                    raise ValueError("O Molden mudou desde a abertura. Reabra o arquivo.")
                self.signals.finished.emit(self.ticket, weights, "")
                return
            if self.mapped_potential is not None:
                from ..io.wavefunction import read_cube
                from ..render.volumes import map_electrostatic_potential

                path, level = self.mapped_potential
                potential = read_cube(path, cancel=self.cancel, progress=lambda f: self.report(0, 75, f))
                mesh = map_electrostatic_potential(self.calculation.volume, potential, level, cancel=self.cancel)
                self.signals.finished.emit(self.ticket, mesh, "")
                return
            if self.population_file is not None:
                from ..analysis.populations import molden_bond_indices

                data = molden_bond_indices(self.population_file, self.calculation, self.frame, cancel=self.cancel)
                self.signals.finished.emit(self.ticket, data, "")
                return
            if self.valence_charge is not None:
                from ..model.connectivity import perceive_bond_orders

                result = perceive_bond_orders(self.calculation, self.frame, self.valence_charge)
                self.cancel.check()
                self.signals.finished.emit(self.ticket, result, "")
                return
            if self.velocity_selection is not None:
                from ..analysis.dynamics import velocity_autocorrelation

                result = velocity_autocorrelation(self.calculation, self.velocity_selection, cancel=self.cancel,
                                                  progress=lambda f: self.report(0, 100, f))
                self.signals.finished.emit(self.ticket, result, "")
                return
            if self.displacements is not None:
                from ..analysis.dynamics import trajectory_displacements

                result = trajectory_displacements(self.calculation, **self.displacements, cancel=self.cancel,
                                                  progress=lambda f: self.report(0, 100, f))
                self.signals.finished.emit(self.ticket, result, "")
                return
            if self.supercell_export is not None:
                from ..analysis.crystals import export_supercell

                path = export_supercell(self.calculation, self.frame, *self.supercell_export,
                                        cancel=self.cancel, progress=lambda f: self.report(0, 100, f))
                self.signals.finished.emit(self.ticket, path, "")
                return
            if self.periodic_site is not None:
                from ..analysis.crystals import periodic_shell

                shell = periodic_shell(self.calculation, self.frame, *self.periodic_site, cancel=self.cancel)
                self.signals.finished.emit(self.ticket, shell, "")
                return
            if self.rdf is not None:
                from ..analysis.dynamics import pair_rdf

                result = pair_rdf(self.calculation, *self.rdf, cancel=self.cancel,
                                  progress=lambda f: self.report(0, 100, f))
                self.signals.finished.emit(self.ticket, result, "")
                return
            if self.mechanism_comparison is not None:
                records = [
                    load(path, cancel=self.cancel, progress=lambda f: self.report(50 * i, 50, f))
                    for i, path in enumerate(self.mechanism_comparison)
                ]
                self.signals.finished.emit(self.ticket, records, "")
                return
            if self.profile:
                from ..analysis.thermo import relative_profile

                paths, key = self.profile
                records = []
                for i, path in enumerate(paths):
                    self.cancel.check()
                    records.append(
                        load(
                            path,
                            cancel=self.cancel,
                            progress=lambda f: self.report(100 * i / len(paths), 100 / len(paths), f),
                        )
                    )
                relative_profile(records, key, 0, True)
                self.signals.finished.emit(self.ticket, (records, key), "")
                return
            calculation = self.calculation
            if self.irc_pair is not None:
                from ..analysis.reaction import join_gaussian_irc

                first, second = self.irc_pair
                calculation = join_gaussian_irc(
                    load(first, cancel=self.cancel, progress=lambda f: self.report(0, 32, f)),
                    load(second, cancel=self.cancel, progress=lambda f: self.report(32, 32, f)),
                )
            if calculation is None:
                calculation = load(
                    self.path,
                    cancel=self.cancel,
                    source_job=self.source_job,
                    hessian_masses=self.hessian_masses,
                    neb_images=self.neb_images,
                    progress=lambda fraction: self.report(0, 65, fraction),
                )
            self.cancel.check()
            frame = len(calculation.coords_angstrom) - 1 if self.frame is None else self.frame
            if self.irc_pair is not None:
                frame = calculation.metadata["joined_irc_profile"]["ts"]
            if not 0 <= frame < len(calculation.coords_angstrom):
                raise ValueError("quadro de projeto indisponível")
            self.report(65, 0, 0)
            self.perception = perceive(
                calculation, frame, mode=self.perception_mode, pair_limits=self.pair_limits,
                cancel=self.cancel, progress=lambda fraction: self.report(65, 34, fraction),
            )
            bonds = self.perception.pairs
            if self.compare_with is not None:
                from ..analysis.geometry import compare_structures

                reference, ref_frame, ref_bonds = self.compare_with
                aligned, rmsd, added, removed = compare_structures(
                    reference, ref_frame, ref_bonds, calculation, frame, bonds
                )
                self.cancel.check()
                self.signals.finished.emit(
                    self.ticket, (aligned, bonds, rmsd, added, removed, frame, calculation), ""
                )
                return
            contacts = None
            contact_warning = ""
            if self.analyze_contacts and not calculation.metadata.get("pbc"):
                from ..analysis.interactions import ContactLimitError, geometric_contacts

                try:
                    contacts = geometric_contacts(
                        calculation.atomic_numbers, calculation.coords_angstrom[frame], bonds, self.cancel,
                        formal_charges=calculation.metadata.get("formal_charges_e"),
                        mdl_aromatic=calculation.engine == "MDL V2000",
                    )
                except ContactLimitError as error:
                    contact_warning = str(error)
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
            self.signals.finished.emit(
                self.ticket, (calculation, frame, bonds, meshes, contacts, contact_warning), ""
            )


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        apply_light_theme()
        self.setWindowTitle("LQCViw")
        self.setWindowIcon(icon("logo"))
        self.setDockNestingEnabled(True)
        self.resize(1180, 740)
        self.viewer = Viewer(self)
        central = QWidget()
        body = QVBoxLayout(central)
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        self.document_bar = QWidget()
        self.document_bar.setObjectName("documentBar")
        heading = QHBoxLayout(self.document_bar)
        heading.setContentsMargins(12, 4, 8, 4)
        self.document_title = QLabel("Área molecular")
        self.document_title.setObjectName("documentTitle")
        self.document_title.setTextFormat(Qt.TextFormat.PlainText)
        self.document_title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        heading.addWidget(self.document_title, 1)
        self.tools_button = QToolButton()
        self.tools_button.setText("Analisar cálculo")
        self.tools_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.context_tools = QMenu(self.tools_button)
        self.context_tools.aboutToShow.connect(self.populate_context_tools)
        self.tools_button.setMenu(self.context_tools)
        from .appearance import PRESETS, apply_preset
        self.representation = QComboBox()
        self.representation.setAccessibleName("Predefinição da representação 3D")
        self.representation.setToolTip("Aplicar uma representação à cena atual")
        self.representation.setPlaceholderText("Representação 3D")
        self.representation.addItems(PRESETS)
        self.representation.setCurrentIndex(-1)
        self.representation.textActivated.connect(lambda name: apply_preset(self, name))
        heading.addWidget(self.representation)
        heading.addWidget(self.tools_button)
        self.bridge_button = QToolButton()
        self.bridge_button.setIcon(icon("angle"))
        self.bridge_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.bridge_button.clicked.connect(self.show_bridges)
        self.bridge_button.hide()
        heading.insertWidget(1, self.bridge_button)
        body.addWidget(self.document_bar)
        self.view_split = QSplitter(Qt.Orientation.Horizontal)
        self.view_split.addWidget(self.viewer)
        self.reference_view = None
        body.addWidget(self.view_split, 1)
        self.workspace = QStackedWidget()
        self.workspace.addWidget(central)
        self.setCentralWidget(self.workspace)
        self.builder = None
        self.viewer.picked.connect(self.pick_atom)
        self.explorer = Explorer()
        self.explorer.activate.connect(self.activate_result)
        self.props = Properties()
        self.left = self._dock("Projeto", self.explorer, Qt.DockWidgetArea.LeftDockWidgetArea)
        self.right = self._dock("Propriedades científicas", self.props, Qt.DockWidgetArea.RightDockWidgetArea)
        self.results = Results()
        self.shell_panel = None
        self.bond_panel = None
        self.crystal_panel = None
        self.critical_points_panel = None
        self.field_job = None
        self.overlay_actor = None
        self.overlay_panel = None
        self.mode_panel = None
        self.mode_index = None
        self.mode_direction = None
        self.mode_phase = 0.0
        self.mode_clock = 0.0
        self.mode_render_ms = 0.0
        self.vector_actor = None
        self.results.closing.connect(self.result_closing)
        self.analysis_dock = self._dock("Resultados", self.results, Qt.DockWidgetArea.BottomDockWidgetArea)
        from .docks.catalog import Frames
        self.results.info.activate.connect(self.open_analysis)
        self.trajectory = Frames(self)
        self.transport = QWidget()
        self.transport.setObjectName("transport")
        self.track = QHBoxLayout(self.transport)
        self.track.setContentsMargins(8, 3, 8, 3)
        body.addWidget(self.transport)
        self.transport.hide()
        self.results.add_permanent(self.trajectory, "Trajetória")
        self.contacts = None
        self.graphics_report = {}
        self.play_timer = QTimer(self)
        self.play_timer.setInterval(160)
        self.play_timer.timeout.connect(self.play_step)
        self.composition = None
        self.progress = QProgressBar()
        self.progress.hide()
        self.statusBar().addPermanentWidget(self.progress)
        self.frame_slider = QSlider(Qt.Orientation.Horizontal)
        self.frame_slider.setTracking(False)
        self.frame_slider.setEnabled(False)
        self.frame_slider.valueChanged.connect(self.change_frame)
        self.frame_info = QLabel("Quadro —")
        self.track_controls = []
        for key, title, operation in (
            ("first", "Primeiro quadro", lambda: self.go_frame(0)),
            ("prev", "Quadro anterior", lambda: self.go_frame(self.frame - 1)),
            ("play", "Reproduzir ou pausar", self.toggle_play),
            ("next", "Próximo quadro", lambda: self.go_frame(self.frame + 1)),
            ("last", "Último quadro", lambda: self.go_frame(len(self.calculation.coords_angstrom) - 1)),
        ):
            button = QToolButton()
            button.setIcon(icon(key))
            button.setToolTip(title)
            button.setAccessibleName(title)
            button.clicked.connect(operation)
            self.track.addWidget(button)
            self.track_controls.append(button)
        self.track.addWidget(self.frame_slider, 1)
        self.track.addWidget(self.frame_info)
        self.rate = QSpinBox()
        self.rate.setRange(1, 30)
        self.rate.setValue(6)
        self.rate.setSuffix(" q/s")
        self.rate.valueChanged.connect(lambda fps: self.play_timer.setInterval(round(1000 / fps)))
        self.track.addWidget(self.rate)
        self.file_summary = QLabel("Nenhum arquivo aberto")
        self.statusBar().addPermanentWidget(self.file_summary)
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
        self.mode_timer = QTimer(self)
        self.mode_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.mode_timer.setInterval(17)
        self.mode_timer.timeout.connect(self.advance_mode)
        self.perception_mode = "auto"
        self.perception = None
        self.pair_limits = {}
        self.current_bonds = ()
        self._menus()
        self._toolbar()
        self.sync_controls()
        self.settings = QSettings("LQC", "LQCViw")
        from .appearance import restore_appearance

        if self.settings.contains("render-v2"):
            restore_appearance(self.settings, self.viewer)
        else:
            from .appearance import apply_preset

            apply_preset(self, "Estrutura analítica")
        if self.settings.contains("layout-v2"):
            self.restoreState(self.settings.value("layout-v2"))
        else:
            self.resizeDocks([self.left, self.right], [260, 288], Qt.Orientation.Horizontal)
            self.resizeDocks([self.analysis_dock], [210], Qt.Orientation.Vertical)
        from .preferences import ShortcutPreferences

        self.shortcuts = ShortcutPreferences(self, {
            key: (self.toolbar_actions[key], default) for key, default in (
                ("distance", "Alt+D"), ("angle", "Alt+A"), ("orbital", "Alt+O"),
                ("spectrum", "Alt+E"), ("play", "Alt+T"), ("surface", "Alt+S"),
            )
        })
        self.results.currentChanged.connect(self.refresh_scene_notes)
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
        menus["Editor"].addAction("Construção molecular…", self.open_builder, "Ctrl+B")
        menus["Editor"].addAction("Limpar seleção", self.clear_selection, "Esc")
        menus["Editor"].addAction("Editar coordenadas do átomo…", self.edit_atom)
        menus["Editor"].addAction("Desfazer edição", self.undo_edit, "Ctrl+Z")
        menus["Editor"].addAction("Refazer edição", self.redo_edit, "Ctrl+Shift+Z")
        menus["Arquivos"].addAction("Exportar estrutura XYZ…", self.export_xyz)
        menus["Arquivos"].addAction("Abrir…", self.open_file, "Ctrl+O")
        menus["Arquivos"].addAction("Abrir Hessiana FCHK ou ORCA…", self.open_hessian)
        menus["Arquivos"].addAction("Abrir execução Gaussian/ORCA…", self.open_selected_job)
        menus["Arquivos"].addAction("Abrir banda NEB do ASE…", self.open_neb)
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
        view.addAction("Ampliar área 3D", self.toggle_canvas, "F11")
        view.addAction("Fixar quadro em segundo visualizador", self.pin_reference)
        view.addAction("Enquadrar", self.reset_camera, "Home")
        view.addAction("Orientar pelo plano médio", self.orient_plane)
        self.transition_action = QAction("Mostrar conectividade geométrica contínua", self, checkable=True)
        self.transition_action.setToolTip("Opacidade segundo C geom. do ABP para pares calibrados da trajetória")
        self.transition_action.toggled.connect(self.change_transition)
        view.addAction(self.transition_action)
        self.hysteresis_width = 0.0
        self.active_pairs = set()
        self.hysteresis_action = view.addAction("Histerese da conectividade…", self.configure_hysteresis)
        projection = QAction("Projeção ortográfica", self, checkable=True)
        projection.toggled.connect(self.set_projection)
        view.addAction(projection)
        styles = view.addMenu("Representação")
        for style in STYLES:
            styles.addAction(style, lambda checked=False, style=style: self.viewer.scene.set_style(style))
        self.analysis_menu = menus["Análise"]
        self.menus = menus
        geometry = self.analysis_menu.addMenu("Estrutura e comparação")
        self.geometry_menu = geometry
        reactions = self.analysis_menu.addMenu("Otimização e mecanismos")
        spectra = self.analysis_menu.addMenu("Vibrações e espectros")
        thermo = self.analysis_menu.addMenu("Termodinâmica")
        fields = self.analysis_menu.addMenu("Campos eletrônicos")
        materials = self.analysis_menu.addMenu("Materiais e dinâmica")
        geometry.addAction("Inspecionar ligações e ordens", self.show_bonds)
        materials.addAction("Célula, planos de Miller e distribuição radial", self.show_crystal)
        self.vacf_action = materials.addAction("Autocorrelação de velocidades", self.show_vacf)
        self.displacements_action = materials.addAction("Deslocamentos e flutuações…", self.show_displacements)
        geometry.addAction("Medir seleção (2 a 4 átomos)", self.measure)
        spectra.addAction("Frequências e modos normais", self.select_mode)
        spectra.addAction("Encerrar animação", self.stop_mode)
        reactions.addAction("Mecanismos e trajetórias", self.show_reaction)
        reactions.addAction("Unir ramos IRC Gaussian…", self.join_irc_dialog)
        reactions.addAction("Comparar perfis de mecanismos…", self.mechanism_comparison_dialog)
        reactions.addAction("Perfil de energias", self.show_energies)
        geometry.addAction("Comparar com outro quadro…", self.compare_frame)
        geometry.addAction("Comparar com outro arquivo…", self.compare_file)
        thermo.addAction("Termoquímica", self.show_thermo)
        thermo.addAction("Comparar energias de cálculos…", self.profile_dialog)
        self.nmr_action = spectra.addAction("RMN por núcleo", lambda: self.show_spectrum("RMN"))
        fields.addAction("Cargas atômicas…", self.show_charges)
        fields.addAction("Calcular índices de Mayer e Wiberg de Molden…", self.molden_indices)
        reactions.addAction("Convergência da otimização", lambda: self.show_energies(True))
        self.critic2_action = fields.addAction("Pontos críticos da densidade · Critic2…", self.choose_critic2)
        fields.addAction("Isosuperfície CUBE…", self.show_cube)
        fields.addAction("Mapear potencial sobre a densidade…", self.map_potential)
        fields.addAction("Exportar superfície de potencial…", self.export_mapped_surface)
        for kind in ("IR", "Raman", "UV-vis", "ECD"):
            spectra.addAction(
                f"Espectro {kind}", lambda checked=False, kind=kind: self.show_spectrum(kind)
            )
        fields.addAction("Níveis de orbitais", self.show_orbitals)
        from .docks.orbitals import choose_field

        for kind, title in (
            ("Orbital", "Orbital Molden → CUBE…"),
            ("Densidade", "Densidade total Molden → CUBE…"),
            ("Spin", "Densidade de spin Molden → CUBE…"),
            ("MEP", "Potencial eletrostático Molden → CUBE…"),
            ("NCI", "Amostras NCI da densidade → CSV…"),
        ):
            fields.addAction(title, lambda checked=False, k=kind: choose_field(self, k))
        menus["Ferramentas"].addAction("Ajustar à janela", self.reset_camera)
        menus["Ferramentas"].addAction("Representação molecular…", self.appearance)
        menus["Ferramentas"].addAction("Atalhos de teclado…", lambda: self.shortcuts.edit())
        presets = view.addMenu("Acabamento da cena")
        from .appearance import PRESETS, apply_preset

        for name in PRESETS:
            presets.addAction(name, lambda _=False, n=name: apply_preset(self, n))
        menus["Ajuda"].addAction("Diagnóstico gráfico", self.diagnostics)
        menus["Ajuda"].addAction(
            "Como medir",
            lambda: self.statusBar().showMessage("Clique em 2, 3 ou 4 átomos na ordem da medida."),
        )

    def _toolbar(self):
        bar = QToolBar("Ferramentas moleculares", self)
        bar.setObjectName("principal")
        bar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        bar.setIconSize(QSize(24, 24))
        self.addToolBar(bar)
        emblem = QLabel()
        emblem.setPixmap(icon("logo").pixmap(28, 28))
        bar.addWidget(emblem)
        mark = QLabel("LQCViw")
        mark.setObjectName("brandMark")
        bar.addWidget(mark)
        bar.addSeparator()
        self.toolbar_actions = {}
        for key, title, tip, callback in (
            ("open", "Abrir", "Abrir estrutura ou cálculo", self.open_file),
            ("save", "Salvar", "Salvar projeto e quadro", self.save_current_project),
            ("distance", "Distância", "Selecionar dois átomos", lambda: self.begin_measure(2)),
            ("angle", "Ângulo", "Selecionar três átomos", lambda: self.begin_measure(3)),
            ("fit", "Enquadrar", "Centralizar a molécula", self.reset_camera),
            ("surface", "Superfície", "Isosuperfície de um campo CUBE", self.show_cube),
            ("orbital", "Orbitais", "Examinar níveis, canais de spin e ocupações", self.show_orbitals),
            ("spectrum", "Espectros", "Inspecionar transições e traçar perfil", self.choose_spectrum),
            ("play", "Trajetória", "Abrir controles de trajetória", self.show_track),
            ("view", "Aparência", "Ajustar cores, raios, iluminação e rótulos", self.appearance),
        ):
            if key in ("distance", "surface", "view"):
                bar.addSeparator()
            action = bar.addAction(icon(key), title, callback)
            action.setToolTip(tip)
            self.toolbar_actions[key] = action
        self.contacts_action = QAction("Contatos geométricos", self, checkable=True)
        self.contacts_action.setToolTip("Exibir candidatos direcionais, contatos próximos e pares com cargas formais opostas")
        self.contacts_action.toggled.connect(self.change_contacts)
        self.geometry_menu.addAction(self.contacts_action)

    def sync_controls(self):
        from ..io.wavefunction import DENSITY_HEADER

        calc = self.calculation
        self.critic2_action.setEnabled(calc is not None and calc.volume is not None and calc.volume.comments[0] == DENSITY_HEADER)
        paths = (self.perception.bridge_paths or self.perception.periodic_bridges) if self.perception else ()
        self.bridge_button.setVisible(bool(paths))
        self.bridge_button.setText(f"Pontes · {len(paths)}")
        self.bridge_button.setToolTip("Inspecionar possíveis caminhos centro–ligante–centro neste quadro")
        self.tools_button.setEnabled(calc is not None)
        self.vacf_action.setEnabled(calc is not None and calc.velocities_angstrom_per_ps is not None
                                    and len(calc.metadata.get("frame_times_ps", [])) >= 2)
        self.nmr_action.setEnabled(calc is not None and "nmr_shielding" in calc.properties)
        for key in ("save", "distance", "angle", "fit"):
            self.toolbar_actions[key].setEnabled(calc is not None)
        self.toolbar_actions["surface"].setEnabled(calc is not None and calc.volume is not None)
        self.toolbar_actions["spectrum"].setEnabled(
            calc is not None and any(k in calc.properties for k in ("vibirs", "vibramans", "etoscs", "etrotats", "nmr_shielding"))
        )
        self.toolbar_actions["orbital"].setEnabled(calc is not None and "moenergies" in calc.properties)
        moving = calc is not None and len(calc.coords_angstrom) > 1
        self.transport.setVisible(moving)
        self.toolbar_actions["play"].setEnabled(moving)
        self.displacements_action.setEnabled(moving)
        self.transition_action.setEnabled(bool(moving and self.perception and self.perception.geometry is not None))
        self.hysteresis_action.setEnabled(self.transition_action.isEnabled())
        for button in self.track_controls:
            button.setEnabled(moving)
        self.contacts_action.setEnabled(calc is not None and not calc.metadata.get("pbc"))

    def populate_context_tools(self):
        menu = self.context_tools
        menu.clear()
        calc = self.calculation
        if calc is None:
            return
        props = calc.properties
        meta = calc.metadata
        menu.addAction("Ligações e ordens", self.show_bonds)
        menu.addAction("Propriedades do cálculo", lambda: self.open_analysis(("summary", None)))
        if len(calc.coords_angstrom) > 1:
            menu.addAction("Deslocamentos e flutuações…", self.show_displacements)
        if len(calc.coords_angstrom) > 1 or meta.get("orca_irc_profile"):
            menu.addAction("Trajetória e mecanismos", self.show_reaction if meta.get("orca_irc_profile") else self.show_track)
        if "vibfreqs" in props:
            menu.addAction("Frequências e modos normais", self.select_mode)
        for kind, prop in (("IR", "vibirs"), ("Raman", "vibramans"), ("UV-vis", "etoscs"), ("ECD", "etrotats"), ("RMN", "nmr_shielding")):
            if prop in props:
                menu.addAction("Espectro " + kind, lambda checked=False, k=kind: self.open_analysis(("spectrum", k)))
        if "moenergies" in props:
            menu.addAction("Diagrama de orbitais", self.show_orbitals)
        if "atomcharges" in props:
            menu.addAction("Cargas atômicas", self.show_charges)
        if any(key in props for key in ("enthalpy", "freeenergy", "zpve", "entropy")):
            menu.addAction("Termoquímica", self.show_thermo)
        if calc.volume is not None:
            menu.addAction("Isosuperfície", self.show_cube)
        if meta.get("pbc") == [True] * 3:
            menu.addAction("Cristalografia e distribuição radial", self.show_crystal)

    def appearance(self):
        from .appearance import edit_appearance

        edit_appearance(self)

    def diagnostics(self):
        import json

        report = self.graphics_report or {
            "Qt": self.viewer.window().windowTitle(),
            "janela": self.viewer.scene.window.GetClassName(),
        }
        QMessageBox.information(self, "Diagnóstico gráfico", json.dumps(report, ensure_ascii=False, indent=2))

    def begin_measure(self, count):
        self.clear_selection()
        self.statusBar().showMessage(f"Selecione {count} átomos na ordem da medida.")

    def show_orbitals(self):
        if self.calculation is None or "moenergies" not in self.calculation.properties:
            self.statusBar().showMessage("Abra um output com níveis de energia dos orbitais impressos.")
            return
        self.open_analysis(("orbitals", None))

    def choose_spectrum(self):
        available = [
            kind
            for kind, key in (("IR", "vibirs"), ("Raman", "vibramans"), ("UV-vis", "etoscs"), ("ECD", "etrotats"), ("RMN", "nmr_shielding"))
            if key in self.calculation.properties
        ]
        if len(available) == 1:
            self.show_spectrum(available[0])
        elif available:
            kind, ok = QInputDialog.getItem(
                self, "Espectros", "Transições disponíveis", available, editable=False
            )
            if ok:
                self.show_spectrum(kind)

    def show_track(self):
        if self.calculation is not None and 1 < len(self.calculation.coords_angstrom) <= 50000:
            self.show_reaction()
            return
        self.analysis_dock.show()
        self.results.setCurrentWidget(self.trajectory)

    def go_frame(self, frame):
        if self.calculation is not None:
            self.stop_play()
            self.frame_slider.setValue(max(0, min(frame, len(self.calculation.coords_angstrom) - 1)))

    def toggle_play(self):
        if self.play_timer.isActive():
            self.stop_play()
        elif self.calculation and len(self.calculation.coords_angstrom) > 1:
            self.stop_mode()
            self.play_timer.start()
            self.track_controls[2].setIcon(icon("pause"))

    def stop_play(self):
        self.play_timer.stop()
        self.track_controls[2].setIcon(icon("play"))

    def play_step(self):
        if self.calculation and not self.jobs:
            self.frame_slider.setValue((self.frame + 1) % len(self.calculation.coords_angstrom))

    def configure_hysteresis(self):
        value, ok = QInputDialog.getDouble(self, "Conectividade geométrica",
            "Semilargura em C geom. em torno de 0,5 (0 desativa o filtro)", self.hysteresis_width, 0, 0.4, 2)
        if ok:
            self.hysteresis_width = value
            self.active_pairs.clear()
            self.change_transition(self.transition_action.isChecked())

    def change_transition(self, enabled):
        self.active_pairs.clear()
        if self.calculation is not None:
            self.start_job(self.calculation.source, self.calculation, self.frame)

    def stop_transition(self):
        if self.transition_action.isChecked():
            self.transition_action.blockSignals(True)
            self.transition_action.setChecked(False)
            self.transition_action.blockSignals(False)
            if self.calculation is not None:
                self.viewer.scene.show(self.calculation.atomic_numbers, self.calculation.coords_angstrom[self.frame],
                                       self.current_bonds, self.calculation.atom_ids, reset=False, render=False)
                self.viewer.scene.annotate(self.selected, self.contacts)

    def change_contacts(self, enabled):
        if self.calculation:
            self.start_job(self.calculation.source, self.calculation, self.frame)

    def activate_result(self, reader, action):
        source, job, masses, neb = reader
        if self.calculation and (
            self.calculation.source,
            self.calculation.metadata.get("source_job"),
            self.calculation.metadata.get("hessian_masses"),
            self.calculation.metadata.get("neb_images"),
        ) == tuple(reader):
            self.open_analysis(action)
        else:
            self.start_job(source, source_job=job, hessian_masses=masses, neb_images=neb, tree_action=action)

    def open_analysis(self, action):
        kind, arg = action
        calc = self.calculation
        self.right.show()
        category = {
            "mode": "Vibrações",
            "modes": "Vibrações",
            "thermo": "Termodinâmica",
            "spectrum": "Espectros",
            "orbital": "Orbitais",
            "orbitals": "Orbitais",
        }.get(kind, "Estrutura")
        self.props.group.button(CATEGORIES.index(category)).click()
        if kind == "summary":
            self.analysis_dock.show()
            self.results.setCurrentWidget(self.results.info)
        if kind == "record" and arg in calc.properties:
            from .docks.catalog import PropertyRecord
            self.set_analysis("Propriedade extraída", PropertyRecord(arg, calc.properties[arg]))
        if kind == "charges":
            self.show_charges(scheme=arg)
        if kind in ("surface", "critical", "potential", "velocity"):
            {"surface": self.show_cube, "critical": self.choose_critic2,
             "potential": self.map_potential, "velocity": self.show_vacf}[kind]()
        if kind == "bonds":
            self.show_bonds()
        if kind == "crystal":
            self.show_crystal()
        if kind in ("trajectory", "frame"):
            self.show_track()
        if kind in ("reaction", "reaction_point"):
            self.show_reaction(point=arg)
        if kind in ("opt", "convergence"):
            self.show_energies(True)
        elif kind in ("scan", "irc", "energy", "ensemble", "energies"):
            self.show_energies()
        if kind == "neb_point":
            self.show_energies()
            plot = self.results.currentWidget()
            plot.select_sample(arg)
        if kind in ("frame", "opt", "scan", "irc", "energy", "ensemble") and arg is not None:
            if 0 <= arg < len(calc.coords_angstrom):
                self.go_frame(arg)
        elif kind in ("mode", "modes"):
            self.select_mode()
            if kind == "mode" and self.mode_panel is not None and arg < self.mode_panel.table.rowCount():
                self.mode_panel.table.selectRow(arg)
                self.start_mode(arg)
        elif kind in ("orbital", "orbitals") and "moenergies" in calc.properties:
            from .docks.orbitals import OrbitalLevels

            panel = self.results.currentWidget()
            if not isinstance(panel, OrbitalLevels):
                panel = OrbitalLevels(calc)
                self.set_analysis("Níveis orbitais", panel)
            if arg is not None:
                panel.select(*arg)
        elif kind == "thermo":
            self.show_thermo()
            if arg is not None:
                table = self.results.currentWidget().table
                for i in range(table.topLevelItemCount()):
                    if table.topLevelItem(i).data(0, Qt.ItemDataRole.UserRole) == arg:
                        table.setCurrentItem(table.topLevelItem(i))
                        break
        elif kind == "spectrum":
            self.show_spectrum(arg)

    def orient_plane(self):
        from ..render.camera import molecular_plane

        if self.calculation is None:
            self.statusBar().showMessage("Abra uma geometria para orientar a cena.")
            return
        try:
            molecular_plane(self.viewer.scene.renderer, self.calculation.coords_angstrom[self.frame])
        except ValueError as error:
            self.statusBar().showMessage(str(error))
        else:
            self.reset_camera()

    def reset_camera(self):
        scene = self.viewer.scene
        scene.fit()
        scene.window.Render()

    def toggle_canvas(self):
        if getattr(self, "canvas_layout", None) is None:
            self.canvas_layout = self.saveState()
            for dock in self.findChildren(QDockWidget):
                dock.hide()
        else:
            self.restoreState(self.canvas_layout)
            self.canvas_layout = None

    def set_projection(self, enabled):
        scene = self.viewer.scene
        set_orthographic(scene.renderer, enabled)
        scene.window.Render()

    def open_file(self):
        name, _ = QFileDialog.getOpenFileName(
            self,
            "Abrir cálculo",
            "",
            "Estruturas e cálculos (*.xyz *.extxyz *.lammpstrj *.dump *.trj *.cif *.out *.log *.fchk *.hess *.mol *.sdf *.cube *.cub *.molden *.mold *.molden.input *.vasp POSCAR CONTCAR);;Todos (*)",
        )
        if name:
            self.show_file(name)

    def open_hessian(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Hessiana cartesiana", "", "Hessiana (*.fchk *.fch *.hess);;Todos (*)"
        )
        if not path:
            return
        value, ok = QInputDialog.getText(
            self,
            "Massas isotópicas",
            "Use o campo vazio para as massas do arquivo ou informe uma massa (u) por átomo.",
        )
        if ok:
            try:
                masses = [float(x) for x in value.split()]
            except ValueError:
                self.statusBar().showMessage("Use valores numéricos separados por espaços.")
                return
            self.start_job(path, hessian_masses=masses)

    def open_neb(self):
        path, _ = QFileDialog.getOpenFileName(self, "Banda NEB do ASE", "", "Trajetória ASE (*.traj)")
        if path:
            n, ok = QInputDialog.getInt(
                self, "Banda NEB", "Imagens por banda, incluindo os extremos", 5, 3, 100000
            )
            if ok:
                self.start_job(path, neb_images=n)

    def open_selected_job(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Arquivo composto", "", "Outputs (*.log *.out);;Todos (*)"
        )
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

    def pin_reference(self):
        if self.calculation is None or self.jobs:
            self.statusBar().showMessage("Abra uma molécula antes de fixar uma referência.")
            return
        if any(self.calculation.metadata.get("pbc", ())):
            self.statusBar().showMessage("O comparador usa estruturas moleculares sem periodicidade.")
            return
        from .docks.reference import ReferenceView
        self.close_reference()
        self.reference_view = ReferenceView(self)
        self.view_split.addWidget(self.reference_view)
        self.view_split.setSizes([max(1,self.view_split.width()//2)]*2)
        self.reference_view.viewer.Initialize()

    def close_reference(self):
        if self.reference_view is not None:
            ref = self.reference_view
            self.reference_view = None
            ref.viewer.Finalize()
            ref.hide()
            ref.deleteLater()

    def open_builder(self):
        if self.builder is not None:
            return
        if self.jobs:
            self.statusBar().showMessage("Aguarde a leitura da estrutura.")
            return
        from .docks.builder import Builder

        self.stop_play()
        self.stop_mode()
        try:
            editor = Builder(self)
        except ValueError as error:
            self.statusBar().showMessage(str(error))
            return
        self.builder = editor
        self.statusBar().showMessage("Construção molecular · edições em uma cópia da estrutura.")
        self.editor_docks = [widget for widget in (self.left, self.right, self.analysis_dock,
                             *self.findChildren(QToolBar)) if widget.isVisible()]
        for widget in self.editor_docks:
            widget.hide()
        self.menuBar().setEnabled(False)
        self.workspace.addWidget(editor)
        self.workspace.setCurrentWidget(editor)
        editor.preview.Initialize()
        editor.finished.connect(self.finish_builder)

    def finish_builder(self, accepted):
        editor = self.builder
        self.builder = None
        self.statusBar().clearMessage()
        self.workspace.setCurrentIndex(0)
        self.workspace.removeWidget(editor)
        editor.preview.setUpdatesEnabled(False)
        editor.preview.Finalize()
        self.menuBar().setEnabled(True)
        for widget in self.editor_docks:
            widget.show()
        if accepted:
            self.undo_state = (editor.calc, editor.frame) if editor.calc is not None else None
            self.redo_state = None
            self.start_job(editor.edited.source, editor.edited, 0)
        editor.deleteLater()

    def edit_atom(self):
        if len(self.selected) != 1:
            self.statusBar().showMessage("Selecione um átomo para editar.")
            return
        atom = self.selected[0]
        xyz = self.calculation.coords_angstrom[self.frame, atom - 1]
        value, ok = QInputDialog.getText(
            self, "Coordenadas cartesianas", "x y z (Å)", text=" ".join(f"{x:.9g}" for x in xyz)
        )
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
        self._save(
            "Exportar coordenadas",
            "CSV (*.csv)",
            lambda path: write_coordinates(path, self.calculation, self.frame),
        )

    def export_png(self):
        if self.calculation is None:
            return
        scale, ok = QInputDialog.getInt(self, "Exportação PNG", "Ampliação da imagem (1–4×)", 2, 1, 4)
        if not ok:
            return
        dpi, ok = QInputDialog.getInt(self, "Exportação PNG", "Resolução física (DPI)", 300, 72, 1200)
        if not ok:
            return
        background, ok = QInputDialog.getItem(
            self, "Exportação PNG", "Fundo", ["Cor da cena", "Transparente"], editable=False
        )
        if not ok:
            return
        self._save(
            "Exportar imagem",
            "PNG (*.png)",
            lambda path: write_png(
                path, self.viewer.scene.window, scale=scale, dpi=dpi, transparent=background == "Transparente"
            ),
        )

    def save_current_project(self):
        if self.calculation and self.calculation.metadata.get("derived_reaction"):
            self.statusBar().showMessage("Use Exportar no painel Mecanismos para salvar o IRC unido.")
            return
        if self.calculation and self.calculation.metadata.get("edited"):
            self.statusBar().showMessage("Exporte e abra o XYZ editado antes de salvar o projeto.")
            return
        self._save(
            "Salvar projeto",
            "Projeto LQCViw (*.json)",
            lambda path: save_project(
                path,
                self.calculation.source,
                self.frame,
                source_job=self.calculation.metadata.get("source_job"),
                hessian_masses=self.calculation.metadata.get("hessian_masses"),
                neb_images=self.calculation.metadata.get("neb_images"),
                documents=self.explorer.files.keys(),
            ),
            staged=False,
        )

    def open_project(self):
        path, _ = QFileDialog.getOpenFileName(self, "Abrir projeto", "", "Projeto LQCViw (*.json)")
        if path:
            try:
                source, frame, reader, docs = read_project(path, include_documents=True)
            except (OSError, ValueError) as error:
                self.statusBar().showMessage(str(error))
            else:
                self.start_job(source, frame=frame, **reader)
                self.jobs[self.ticket].project_documents = docs

    def start_field(self, source, destination, arguments, reopen):
        from .docks.orbitals import FieldJob

        if self.field_job is not None:
            self.results.remove_result(self.results.indexOf(self.field_job))
        try:
            self.field_job = FieldJob(self, source, destination, arguments, reopen)
        except (OSError, ValueError) as error:
            self.statusBar().showMessage(str(error))
            return
        self.set_analysis("Campo eletrônico", self.field_job)

    def profile_dialog(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Perfis de uma espécie com composição e nível de teoria comuns",
            "",
            "Cálculos (*.out *.log)",
        )
        if len(paths) < 2:
            return
        quantities = {"Gibbs": "freeenergy", "Entalpia": "enthalpy", "Última energia SCF": "scfenergies"}
        label, ok = QInputDialog.getItem(
            self, "Perfil de energias", "Grandeza", list(quantities), editable=False
        )
        if not ok:
            return
        answer = QMessageBox.question(
            self,
            "Condições dos cálculos",
            "Conferiu nos outputs o mesmo meio, estado padrão, ECP, dispersão e protocolo eletrônico? O programa também verifica a composição e os metadados disponíveis.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.start_job(paths[0], profile=(paths, quantities[label]))

    def molden_indices(self):
        self.show_bonds()
        if self.bond_panel is not None:
            self.bond_panel.request_populations()

    def show_bridges(self):
        self.show_bonds()
        panel = self.bond_panel
        if panel is not None:
            index = panel.sources.findData("vias periódicas" if self.perception.periodic_bridges else "vias")
            if index >= 0:
                panel.sources.setCurrentIndex(index)
                if panel.model.rowCount():
                    panel.pick(panel.model.index(0, 0))

    def show_bonds(self):
        if self.calculation is None:
            self.statusBar().showMessage("Abra uma estrutura ou um cálculo com coordenadas atômicas.")
            return
        self.right.show()
        self.props.group.button(CATEGORIES.index("Interações")).click()
        if self.bond_panel is None:
            from .docks.bonds import Bonds

            self.bond_panel = Bonds(self)
            self.set_analysis("Ligações", self.bond_panel)
        else:
            self.results.setCurrentWidget(self.bond_panel)
            self.analysis_dock.show()

    def show_vacf(self):
        calc = self.calculation
        if calc is not None and calc.velocities_angstrom_per_ps is not None:
            self.stop_play()
            self.start_job(calc.source, calc, self.frame, velocity_selection=tuple(self.selected or calc.atom_ids))

    def show_displacements(self):
        from .docks.dynamics import choose_displacements
        choose_displacements(self)

    def show_crystal(self):
        if self.calculation is None or self.calculation.metadata.get("pbc") != [True] * 3:
            self.statusBar().showMessage("Abra um CIF, POSCAR ou EXTXYZ com célula periódica tridimensional.")
            return
        if self.crystal_panel is None:
            from .docks.materials import CrystalPanel

            self.crystal_panel = CrystalPanel(self)
            self.set_analysis("Cristalografia", self.crystal_panel)
        else:
            self.analysis_dock.show()
            self.results.setCurrentWidget(self.crystal_panel)

    def show_thermo(self):
        if self.calculation is not None:
            from .docks.thermo import Thermochemistry

            self.set_analysis("Termoquímica", Thermochemistry(self.calculation))

    def show_charges(self, checked=False, *, scheme=None):
        if self.calculation is None:
            return
        from .docks.charges import Charges
        schemes = self.calculation.properties.get("atomcharges", {}).get("value", {})
        if not schemes:
            self.statusBar().showMessage("O arquivo não contém cargas por esquema.")
            return
        try:
            panel = Charges(self, scheme or next(iter(schemes)))
        except ValueError as error:
            self.statusBar().showMessage(str(error))
            return
        self.set_analysis("Cargas", panel)

    def compare_frame(self):
        if self.calculation is None or len(self.calculation.coords_angstrom) < 2:
            self.statusBar().showMessage("Abra um arquivo com duas ou mais geometrias.")
            return
        number, ok = QInputDialog.getInt(
            self,
            "Comparar geometrias",
            "Quadro a sobrepor ao quadro atual",
            1,
            1,
            len(self.calculation.coords_angstrom),
        )
        if ok:
            self.start_job(self.calculation.source, self.calculation, number - 1, compare=True)

    def compare_file(self):
        if self.calculation is None:
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Sobrepor a última geometria de um arquivo com a mesma ordem atômica"
        )
        if path:
            self.start_job(path, compare=True)

    def clear_overlay(self):
        if self.overlay_actor is not None:
            self.viewer.scene.renderer.RemoveActor(self.overlay_actor)
            self.overlay_actor = None
            self.viewer.scene.window.Render()

    def result_closing(self, widget):
        if widget is self.critical_points_panel:
            widget.detach()
            self.critical_points_panel = None
        if widget is self.shell_panel:
            widget.detach()
            self.shell_panel = None
        if widget is self.bond_panel:
            self.bond_panel.clear_preview()
            self.bond_panel = None
        if widget is self.crystal_panel:
            self.viewer.scene.set_plane(None)
            self.viewer.scene.window.Render()
            self.crystal_panel = None
        if widget is self.field_job:
            widget.cancel()
            self.field_job = None
        if widget is self.overlay_panel:
            self.clear_overlay()
            self.overlay_panel = None
        if widget is self.mode_panel:
            self.stop_mode()
            self.mode_panel = None

    def select_mode(self):
        if self.calculation is None or not self.calculation.properties.get("vibfreqs", {}).get("value"):
            self.statusBar().showMessage("Frequências vibracionais indisponíveis.")
            return
        if self.mode_panel is None:
            from .docks.vibrations import Vibrations

            self.mode_panel = Vibrations(self)
            self.set_analysis("Modos normais", self.mode_panel)
        else:
            self.analysis_dock.show()
            self.results.setCurrentWidget(self.mode_panel)
        self.sync_mode_spectra(self.mode_panel.table.currentRow())

    def mode_issue(self, row):
        calc = self.calculation
        if calc is None or "vibdisps" not in calc.properties:
            return "O arquivo contém frequências, mas não contém vetores para animar."
        if "vibration_frame" not in calc.metadata:
            return calc.metadata.get("vibration_frame_issue", "Geometria vibracional não identificada.")
        try:
            self.normalized_mode(row)
        except (ValueError, IndexError) as error:
            return str(error)
        return None

    def normalized_mode(self, row):
        import numpy as np

        if row < 0:
            raise ValueError("Selecione uma frequência.")
        raw = self.calculation.properties["vibdisps"]["value"][row]
        vectors = np.asarray(raw, dtype=float)
        if vectors.shape != (len(self.calculation.atom_ids), 3):
            raise ValueError("O vetor deste modo não corresponde aos átomos do cálculo.")
        peak = np.max(np.linalg.norm(vectors, axis=1))
        if not np.isfinite(peak) or peak == 0:
            raise ValueError("O vetor deste modo está vazio ou contém valores inválidos.")
        return vectors / peak

    def start_mode(self, row):
        panel = self.mode_panel
        issue = self.mode_issue(row)
        if issue:
            panel.update_state(issue)
            return
        calc = self.calculation
        reference = calc.metadata["vibration_frame"]
        if self.frame != reference or self.jobs:
            panel.note.setText(f"Abrindo a geometria vibracional · quadro {reference + 1}…")
            self.start_job(calc.source, calc, reference, tree_action=("mode", row))
            return
        if self.mode_timer.isActive() and self.mode_index == row:
            return
        self.stop_play()
        self.stop_transition()
        self.mode_index = row
        self.mode_direction = self.normalized_mode(row)
        self.mode_clock = monotonic()
        self.mode_render_ms = 0.0
        self.mode_vectors(panel)
        self.mode_timer.start(17)
        panel.update_state()

    def pause_mode(self):
        self.mode_timer.stop()
        self.mode_panel.update_state()

    def change_mode(self, row):
        panel = self.mode_panel
        issue = self.mode_issue(row)
        if issue:
            self.stop_mode()
            panel.update_state(issue)
        elif self.mode_direction is not None:
            self.mode_direction = self.normalized_mode(row)
            self.mode_index = row
            self.draw_mode()
        self.mode_vectors(panel)
        panel.update_state(issue)
        self.sync_mode_spectra(row)

    def sync_mode_spectra(self, row):
        from .docks.spectra import VibrationalSpectrum

        for i in range(self.results.count()):
            plot = self.results.widget(i)
            if isinstance(plot, VibrationalSpectrum):
                plot.select_mode(row)

    def animate_spectral_mode(self, row):
        self.select_mode()
        self.mode_panel.table.selectRow(row)
        self.start_mode(row)

    def adjust_mode(self):
        panel = self.mode_panel
        if self.mode_direction is not None and not self.mode_timer.isActive():
            self.draw_mode()
        self.mode_vectors(panel)

    def visual_displacement(self, panel):
        return self.normalized_mode(panel.table.currentRow()) * panel.amplitude.value()

    def clear_vectors(self):
        if self.vector_actor is not None:
            self.viewer.scene.renderer.RemoveActor(self.vector_actor)
            self.vector_actor = None

    def mode_vectors(self, panel):
        import numpy as np
        from ..render.annotations import displacement_arrows

        self.clear_vectors()
        calc = self.calculation
        scene = self.viewer.scene
        if (panel.arrows.isChecked() and not self.mode_issue(panel.table.currentRow())
                and self.frame == calc.metadata["vibration_frame"]):
            vectors = self.visual_displacement(panel)
            lengths = np.linalg.norm(vectors, axis=1)
            moving = lengths > 1e-8
            vectors = vectors[moving]
            lengths = lengths[moving]
            radii = np.array([scene.atom_radius(n) for n in calc.atomic_numbers[moving]])
            # Place each arrow beyond the maximum excursion of its atom. Its length remains
            # proportional to the displacement, including for the space-filling style.
            anchors = calc.coords_angstrom[self.frame][moving] + vectors * (
                1 + (radii + 0.08) / lengths
            )[:, None]
            self.vector_actor = displacement_arrows(anchors, vectors)
            scene.renderer.AddActor(self.vector_actor)
        scene.window.Render()

    def draw_mode(self):
        equilibrium = self.calculation.coords_angstrom[self.frame]
        factor = self.mode_panel.amplitude.value() * math.sin(self.mode_phase)
        self.viewer.scene.show_mode_positions(equilibrium + self.mode_direction * factor, self.selected)

    def advance_mode(self):
        tick = monotonic()
        self.mode_phase = (self.mode_phase + math.tau * (tick - self.mode_clock) * self.mode_panel.rate.value()) % math.tau
        self.mode_clock = tick
        self.draw_mode()
        elapsed = 1000 * (monotonic() - tick)
        self.mode_render_ms += 0.18 * (elapsed - self.mode_render_ms)
        interval = max(17, min(100, round(self.mode_render_ms * 1.35)))
        if abs(self.mode_timer.interval() - interval) >= 4:
            self.mode_timer.setInterval(interval)

    def stop_mode(self):
        self.mode_timer.stop()
        had_vectors = self.vector_actor is not None
        self.clear_vectors()
        scene = self.viewer.scene
        scene.clear_mode_marks()
        displaced = self.mode_direction is not None
        self.mode_direction = None
        self.mode_index = None
        self.mode_phase = 0.0
        if self.mode_panel is not None:
            self.mode_panel.arrows.blockSignals(True)
            self.mode_panel.arrows.setChecked(False)
            self.mode_panel.arrows.blockSignals(False)
            self.mode_panel.update_state()
        if displaced:
            if scene.candidate_actor is not None:
                scene.candidate_actor.VisibilityOn()
            scene.move_positions(self.calculation.coords_angstrom[self.frame])
            scene.annotate(self.selected, self.contacts)
        elif had_vectors:
            scene.window.Render()

    def mechanism_comparison_dialog(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Perfis para comparação", "", "Cálculos (*.log *.out)")
        if len(paths) == 2:
            self.start_job(paths[0], mechanism_comparison=paths)
        elif paths:
            self.statusBar().showMessage("Selecione dois cálculos com perfis eletrônicos.")

    def join_irc_dialog(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Dois ramos IRC do mesmo cálculo",
                                                 "", "Gaussian (*.log *.out)")
        if not paths:
            return
        if len(paths) != 2:
            self.statusBar().showMessage("Selecione exatamente dois ramos IRC.")
            return
        answer = QMessageBox.question(
            self, "Mesmo protocolo eletrônico",
            "Os dois arquivos usam o mesmo protocolo, meio, dispersão e tratamento de elétrons de caroço?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.start_job(paths[0], irc_pair=paths)

    def show_reaction(self, checked=False, *, point=None):
        from .docks.reaction import ReactionPanel

        if self.calculation is None:
            self.statusBar().showMessage("Abra um cálculo ou uma trajetória.")
            return
        panel = next((self.results.widget(i) for i in range(self.results.count())
                      if isinstance(self.results.widget(i), ReactionPanel)
                      and self.results.widget(i).calc is self.calculation), None)
        if panel is None:
            try:
                panel = ReactionPanel(self)
            except ValueError as error:
                self.statusBar().showMessage(str(error))
                return
            self.set_analysis("Mecanismos", panel)
        else:
            self.analysis_dock.show()
            self.results.setCurrentWidget(panel)
        if point is not None:
            panel.pause()
            panel.select(point)

    def show_energies(self, convergence=False):
        from .docks.convergence import FramePlot

        if self.calculation is None:
            return
        if not convergence and any(k in self.calculation.metadata for k in ("orca_irc_profile", "gaussian_irc", "joined_irc_profile")):
            self.show_reaction()
            return
        try:
            plot = FramePlot(self.calculation, self.frame, convergence)
        except ValueError as error:
            self.statusBar().showMessage(str(error))
            return
        plot.frame_requested.connect(self.go_frame)
        self.set_analysis("Convergência" if convergence else "Energias", plot)

    def set_analysis(self, name, widget):
        self.results.put(name, widget)
        self.analysis_dock.show()

    def show_cube(self):
        if self.calculation is None or self.calculation.volume is None:
            self.statusBar().showMessage("Abra um arquivo CUBE com um campo escalar.")
            return
        unit = self.calculation.properties.get("scalar_quantity", {}).get("unit") or "unidade do arquivo"
        level, ok = QInputDialog.getDouble(
            self, "Isosuperfície", f"Magnitude do isovalor ± ({unit})", 0.03, 0.000001, 1e6, 6
        )
        if ok:
            self.start_job(self.calculation.source, self.calculation, self.frame, isovalue=level)

    def choose_critic2(self):
        import shutil

        path = QFileDialog.getOpenFileName(self, "Executável local do Critic2",
                                           shutil.which("critic2") or "", "Todos (*)")[0]
        if path and QMessageBox.question(
                self, "Analisar densidade", f"Executar {path} localmente sobre uma cópia de "
                f"{Path(self.calculation.source).name}? Limite de 180 segundos.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            self.start_job(self.calculation.source, self.calculation, self.frame, critic2=path)

    def map_potential(self):
        from ..io.wavefunction import DENSITY_HEADER

        calc = self.calculation
        if calc is None or calc.volume is None or calc.volume.comments[0] != DENSITY_HEADER:
            self.statusBar().showMessage("Abra um CUBE de densidade total gerado pelo PySCF ou pelo LQCViw.")
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Potencial em Eh/e da mesma estrutura e estado eletrônico", "", "CUBE (*.cube *.cub);;Todos (*)"
        )
        if path:
            level, ok = QInputDialog.getDouble(self, "Superfície de densidade", "Densidade (e/bohr³)",
                                               0.001, 0.000001, 1e6, 6)
            if ok:
                self.start_job(calc.source, calc, self.frame, mapped_potential=(path, level))

    def export_mapped_surface(self):
        from ..render.volumes import export_mapped_surface

        data = self.viewer.scene.mapped_surface
        if data is None:
            self.statusBar().showMessage("Mapeie um potencial sobre a densidade antes de exportar.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Exportar superfície com potencial", "", "VTK PolyData (*.vtp)")
        if path:
            try:
                export_mapped_surface(path, *data)
                self.statusBar().showMessage(f"Superfície com potencial exportada para {Path(path).name}.")
            except (OSError, ValueError) as error:
                self.statusBar().showMessage(str(error))

    def show_spectrum(self, kind="IR"):
        from .docks.spectra import spectrum_plot

        if self.calculation is None:
            self.statusBar().showMessage("Abra um cálculo primeiro.")
            return
        try:
            if kind == "RMN":
                from .docks.nmr import NMRPanel

                if "nmr_shielding" in self.calculation.properties:
                    self.set_analysis("RMN por núcleo", NMRPanel(self))
                return
            plot = spectrum_plot(self.calculation, kind)
        except ValueError as error:
            self.statusBar().showMessage(str(error))
            return
        from .docks.spectra import VibrationalSpectrum

        if isinstance(plot, VibrationalSpectrum):
            plot.mode_selected.connect(self.animate_spectral_mode)
            if self.mode_panel is not None:
                plot.select_mode(self.mode_panel.table.currentRow())
        self.set_analysis(f"Espectro {kind}", plot)

    def show_file(self, path):
        self.start_job(path)

    def start_job(
        self,
        path,
        calculation=None,
        frame=None,
        isovalue=None,
        source_job=None,
        hessian_masses=None,
        neb_images=None,
        compare=False,
        profile=None,
        irc_pair=None,
        mechanism_comparison=None,
        tree_action=None,
        rdf=None,
        periodic_site=None,
        supercell_export=None,
        critic2=None,
        pdos=None,
        mapped_potential=None,
        velocity_selection=None,
        displacements=None,
        valence_charge=None,
        population_file=None,
        pair_limits=None,
        perception_mode=None,
    ):
        self.stop_mode()
        if calculation is not self.calculation or calculation is None:
            self.stop_play()
        self.cancel_job()
        self.ticket += 1
        job = LoadJob(
            self.ticket,
            path,
            calculation,
            frame,
            isovalue,
            source_job,
            hessian_masses,
            self.contacts_action.isChecked(),
            neb_images,
        )
        if calculation is not None and calculation is self.calculation:
            job.perception_mode = self.perception_mode if perception_mode is None else perception_mode
            job.pair_limits = dict(self.pair_limits if pair_limits is None else pair_limits)
        job.critic2 = critic2
        job.pdos = pdos
        job.mapped_potential = mapped_potential
        job.population_file = population_file
        job.valence_charge = valence_charge
        job.velocity_selection = velocity_selection
        job.displacements = displacements
        job.supercell_export = supercell_export
        job.periodic_site = periodic_site
        job.rdf = rdf
        job.tree_action = tree_action
        job.profile = profile
        job.irc_pair = irc_pair
        job.mechanism_comparison = mechanism_comparison
        if compare:
            self.stop_play()
            job.compare_with = (self.calculation, self.frame, self.current_bonds)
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
            self.stop_play()
            self.sync_slider()
            self.statusBar().showMessage(message)
            return
        if job and job.critic2 is not None:
            from .docks.topology import CriticalPoints

            panel = CriticalPoints(self, result)
            self.set_analysis("Topologia da densidade", panel)
            self.critical_points_panel = panel
            self.statusBar().showMessage(f"Critic2 terminou com {len(result['rows'])} pontos críticos.")
            return
        if job and job.pdos is not None:
            from .docks.orbitals import OrbitalLevels

            for i in range(self.results.count()):
                panel = self.results.widget(i)
                if isinstance(panel, OrbitalLevels) and panel.calc is job.calculation:
                    panel.set_projection(job.pdos, result)
                    break
            return
        if job and job.mapped_potential is not None:
            path, level = job.mapped_potential
            self.viewer.scene.set_mapped_surface(result, job.calculation.source, path, level)
            low, high = result.GetPointData().GetScalars().GetRange()
            origin = result.GetFieldData().GetAbstractArray("electronic_source").GetValue(0)
            source_note = "Mesmo arquivo Molden verificado" if origin.startswith("Molden SHA256") else origin
            self.statusBar().showMessage(f"{source_note} · {Path(path).name} · potencial de {low:.5g} a {high:.5g} Eh/e"
                                        f" · densidade {level:g} e/bohr³")
            return
        if job and job.population_file is not None:
            if self.bond_panel is not None and job.calculation is self.calculation and job.frame == self.frame:
                self.bond_panel.accept_populations(result)
                self.statusBar().showMessage("Índices calculados a partir dos orbitais ocupados do Molden.")
            return
        if job and job.valence_charge is not None:
            if self.bond_panel is not None and job.calculation is self.calculation and job.frame == self.frame:
                self.bond_panel.accept_valence(result)
                self.statusBar().showMessage("Ordens de valência atribuídas ao quadro atual.")
            return
        if job and job.velocity_selection is not None:
            from .docks.dynamics import VelocityCorrelation

            self.set_analysis("Autocorrelação de velocidades", VelocityCorrelation(self, result))
            return
        if job and job.displacements is not None:
            from .docks.dynamics import Displacements

            self.set_analysis("Deslocamentos", Displacements(self, result))
            self.statusBar().showMessage("Deslocamentos e flutuações calculados sobre os quadros.")
            return
        if job and job.supercell_export is not None:
            self.show_file(result)
            return
        if job and job.periodic_site is not None:
            from .docks.materials import CoordinationPanel

            panel = CoordinationPanel(self, result)
            self.set_analysis("Coordenação periódica", panel)
            self.shell_panel = panel
            self.statusBar().showMessage("Vizinhança geométrica calculada incluindo imagens periódicas.")
            return
        if job and job.rdf:
            from .docks.materials import PairDistribution

            self.set_analysis("Distribuição radial", PairDistribution(job.calculation, job.rdf, result))
            self.statusBar().showMessage("Distribuição parcial calculada sobre todos os quadros.")
            return
        if job and job.mechanism_comparison:
            from .docks.reaction import MechanismComparison

            try:
                panel = MechanismComparison(self, result)
            except ValueError as error:
                self.statusBar().showMessage(str(error))
                return
            self.set_analysis("Comparação de mecanismos", panel)
            self.statusBar().showMessage("Perfis com referência eletrônica individual.")
            return
        if job and job.profile:
            from .docks.thermo import EnergyProfile

            self.set_analysis("Perfil comparativo", EnergyProfile(*result))
            self.statusBar().showMessage("Perfil comparativo calculado em kcal/mol")
            return
        if job and job.compare_with is not None:
            from ..render.annotations import comparison_actor

            aligned, bonds, rmsd, added, removed, n, other = result
            if self.overlay_panel is not None:
                self.results.remove_result(self.results.indexOf(self.overlay_panel))
            self.overlay_actor = comparison_actor(aligned, bonds)
            self.viewer.scene.renderer.AddActor(self.overlay_actor)
            self.viewer.scene.window.Render()
            text = QPlainTextEdit()
            text.setReadOnly(True)

            def pairs(items):
                return ", ".join(f"{i}–{j}" for i, j in items[:100]) or "nenhum"

            text.setPlainText(
                f"Referência: {Path(self.calculation.source).name} · quadro {self.frame + 1}\n"
                f"Sobreposição: {Path(other.source).name} · quadro {n + 1} (verde)\n"
                f"RMSD cartesiano sem pesos: {rmsd:.6f} Å · alinhamento de Kabsch por ordem atômica\n"
                f"Pares exclusivos da sobreposição ({len(added)}): {pairs(added)}\n"
                f"Pares exclusivos da referência ({len(removed)}): {pairs(removed)}\n"
                "Pares da conectividade explícita ou inferida por distância. Lista limitada a 100 por grupo."
            )
            self.overlay_panel = text
            self.set_analysis("Sobreposição", text)
            self.statusBar().showMessage(f"Sobreposição · RMSD {rmsd:.6f} Å")
            return
        if self.overlay_panel is not None:
            self.results.remove_result(self.results.indexOf(self.overlay_panel))
        calculation, frame, bonds, meshes, contacts, contact_warning = result
        is_new = calculation is not self.calculation
        try:
            from ..analysis.crystals import frame_cell

            if self.bond_panel is not None:
                self.bond_panel.clear_preview(restore=False)
            self.viewer.scene.mdl_aromatic = calculation.engine == "MDL V2000" or calculation.metadata.get("mdl_aromatic", False)
            origins = calculation.metadata.get("frame_origins_angstrom")
            self.viewer.scene.set_cell(frame_cell(calculation, frame), origins[frame] if origins else (0, 0, 0))
            geom = job.perception.geometry
            if is_new:
                reaction = (any(k in calculation.metadata for k in
                            ("orca_irc_profile", "gaussian_irc", "joined_irc_profile", "orca_neb_profile"))
                            or any(k in calculation.properties for k in ("scanenergies", "nebenergies")))
                self.transition_action.blockSignals(True)
                self.transition_action.setChecked(reaction and geom is not None)
                self.transition_action.blockSignals(False)
                self.active_pairs.clear()
            active = (self.transition_action.isChecked() and geom is not None
                      and len(calculation.coords_angstrom) > 1)
            displayed = bonds
            if active:
                import numpy as np

                calibrated = np.isfinite(geom.scores)
                displayed = geom.indices[geom.accepted & ~calibrated]
                if self.hysteresis_width:
                    if is_new or abs(frame - self.frame) > 1:
                        self.active_pairs.clear()
                    was_active = np.fromiter((tuple(pair) in self.active_pairs for pair in geom.indices),
                                             bool, count=len(geom.indices))
                    cut = 0.5 + np.where(was_active, -self.hysteresis_width, self.hysteresis_width)
                    calibrated &= geom.scores >= cut
                    self.active_pairs = set(map(tuple, geom.indices[calibrated]))
            elif self.transition_action.isChecked():
                self.transition_action.blockSignals(True)
                self.transition_action.setChecked(False)
                self.transition_action.blockSignals(False)
            self.viewer.scene.show(
                calculation.atomic_numbers,
                calculation.coords_angstrom[frame],
                displayed,
                calculation.atom_ids,
                reset=is_new,
                render=False,
            )
            self.viewer.scene.show_candidates(job.perception.display_candidates)
            if job.perception.periodic_images:
                from ..render.annotations import segments

                scene = self.viewer.scene
                xyz = scene.positions
                actor = segments(((xyz[i], (xyz[i] + xyz[j] + shift @ scene.cell) / 2)
                                  for i,j,shift,_,_ in job.perception.periodic_images), (0.19, 0.46, 0.50))
                scene.periodic_neighbors_actor = actor
                scene.renderer.AddActor(actor)
            if active and calibrated.any():
                from ..render.annotations import transition_lines

                scene = self.viewer.scene
                scene.transition_actor = transition_lines(scene.positions, geom.indices[calibrated], geom.scores[calibrated])
                scene.renderer.AddActor(scene.transition_actor)
            if meshes or self.viewer.scene.surfaces:
                self.viewer.scene.set_surfaces(meshes)
                if is_new:
                    self.viewer.scene.fit()
        except ValueError as error:
            self.sync_slider()
            self.statusBar().showMessage(str(error))
            return
        if is_new:
            if job and job.calculation is None:
                self.undo_state = self.redo_state = None
            self.results.clear_plots()
            self.selected.clear()
            from collections import Counter

            self.composition = Counter(ELEMENTS[n] for n in calculation.atomic_numbers)
            if getattr(job, "project_documents", None) is not None:
                self.explorer.load_references(job.project_documents)
            self.explorer.register(calculation, frame)
            self.trajectory.bind(calculation)
            self.results.info.bind(calculation)
            self.results.setCurrentWidget(self.results.info)
        self.perception = job.perception
        self.perception_mode = job.perception_mode
        self.pair_limits = job.pair_limits
        self.calculation, self.frame, self.current_bonds, self.contacts = calculation, frame, bonds, contacts
        if self.reference_view is not None:
            self.reference_view.update_mobile()
        self.sync_controls()
        self.sync_slider()
        self.describe()
        if calculation.bonds is not None:
            message = f"{len(bonds)} ligações da tabela de conectividade"
        elif calculation.metadata.get("pbc"):
            message = self.perception.origin
        else:
            message = f"{len(bonds)} pares · {self.perception.origin}"
        self.statusBar().showMessage(
            message + (f" · Busca de contatos interrompida: {contact_warning}" if contact_warning else "")
        )

        if job and job.tree_action:
            self.open_analysis(job.tree_action)
        elif is_new and (
            any(k in calculation.metadata for k in ("orca_irc_profile", "gaussian_irc", "joined_irc_profile"))
            or calculation.engine == "XYZ" and 1 < len(calculation.coords_angstrom) <= 50000
        ):
            self.show_reaction()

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
        for i in range(self.results.count()):
            tab = self.results.widget(i)
            if hasattr(tab, "sync_frame"):
                tab.sync_frame(self.frame)

    def change_frame(self, frame):
        if self.calculation is not None and (frame != self.frame or self.ticket in self.jobs):
            self.start_job(self.calculation.source, self.calculation, frame)

    def refresh_scene_notes(self, index):
        scene = self.viewer.scene
        if self.calculation is None or self.closed:
            return
        panel = self.results.widget(index)
        scene.atom_notes = getattr(panel, "scene_notes", {})
        if self.mode_direction is None and scene.positions is not None and len(scene.positions) == len(self.calculation.atom_ids):
            scene.annotate(self.selected, self.contacts)

    def describe(self):
        calculation = self.calculation
        if calculation is None:
            return
        panel = self.results.currentWidget()
        if hasattr(panel, "sync_selection"):
            panel.sync_selection(self.selected)
        self.props.show_record(calculation, self.frame, self.selected, self.contacts, self.composition,
                               self.perception.origin if self.perception else None)
        fmt, engine, origin = identity(calculation, self.frame)
        self.document_title.setText(Path(calculation.source).name)
        self.document_title.setToolTip(str(calculation.source))
        self.file_summary.setText(
            f"{len(calculation.atom_ids)} átomos  ·  {fmt}  ·  Quadro {self.frame + 1}/{len(calculation.coords_angstrom)}"
        )
        if self.mode_direction is None:
            self.viewer.scene.annotate(self.selected, self.contacts)
        else:
            self.draw_mode()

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
        from .appearance import save_appearance

        if self.builder is not None:
            self.builder.reject()
        save_appearance(self.settings, self.viewer)
        self.settings.setValue("layout-v2", getattr(self, "canvas_layout", None) or self.saveState())
        self.play_timer.stop()
        self.closed = True
        if self.field_job:
            self.field_job.cancel()
        self.mode_timer.stop()
        for job in self.jobs.values():
            job.cancel.cancel()
        self.pool.clear()
        self.close_reference()
        self.viewer.Finalize()
        super().closeEvent(event)
