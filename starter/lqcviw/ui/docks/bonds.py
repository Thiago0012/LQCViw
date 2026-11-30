"""Inspect the origin of a pair independently of drawn bond multiplicities."""
import csv
from pathlib import Path
import numpy as np
from PySide6.QtCore import Qt, QAbstractTableModel
from PySide6.QtWidgets import (QComboBox, QFileDialog, QHBoxLayout, QHeaderView, QLabel,
                               QInputDialog, QMenu, QPushButton, QTableView, QVBoxLayout, QWidget)
from ...io.xyz import ELEMENTS
from ...model.abp import PAIR_EVIDENCE, geometric_score, electronic_pairs, geometric_environment


class BondTable(QAbstractTableModel):
    headers = ("Átomo A", "Átomo B", "Distância (Å)", "Ordem / índice", "C geom.", "Fonte do par")
    def rowCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(self.pairs)

    def columnCount(self, parent=None):
        return len(self.headers)

    def headerData(self, section, orientation, role):
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            if section == 3 and getattr(self, "kind", None) == "overlap_population":
                return "População (e)"
            return self.headers[section]
        return super().headerData(section, orientation, role)

    def set_pairs(self, calc, frame, pairs, kind):
        self.beginResetModel()
        self.calc, self.frame, self.pairs, self.kind = calc, frame, pairs, kind
        self.endResetModel()

    def values(self, row):
        pair = self.pairs[row]
        coords = self.calc.coords_angstrom[self.frame]
        if self.kind == "vias periódicas":
            xyz = pair.points(self.calc, self.frame)
            def image_label(atom, image):
                return f"{ELEMENTS[self.calc.atomic_numbers[atom]]}{atom+1} {image}"
            return (image_label(pair.a, pair.image_a), image_label(pair.b, pair.image_b),
                    float(np.linalg.norm(xyz[0]-xyz[2])), None, None,
                    "Via " + image_label(pair.site, (0,0,0)))
        if any(isinstance(site, tuple) for site in pair[:2]):
            from ...analysis.interactions import CONTACT_LABELS, contact_point

            def site_label(site):
                if isinstance(site, tuple):
                    return "π(" + ", ".join(str(i+1) for i in site) + ")"
                return f"{ELEMENTS[self.calc.atomic_numbers[site]]}{site+1}"
            a, b = pair
            distance = np.linalg.norm(contact_point(coords, a) - contact_point(coords, b))
            return site_label(a), site_label(b), float(distance), None, None, CONTACT_LABELS[self.kind]
        a, b = map(int, pair[:2])
        order = None if len(pair) < 3 else pair[2]
        if self.kind == "arquivo" and self.calc.engine == "MDL V2000" and order == 4:
            order = "aromática"
        z, t = map(int, self.calc.atomic_numbers[[a, b]])
        distance = float(np.linalg.norm(coords[a] - coords[b]))
        score, origin = None, self.kind
        if self.kind in ("pontes", "vias"):
            origin = "Possíveis ligantes em ponte: " + ", ".join(
                f"{ELEMENTS[self.calc.atomic_numbers[i]]}{i + 1}" for i in pair[2])
            order = None
        if self.kind == "candidatos":
            key = tuple(sorted((z, t)))
            origin = "Candidato sem índice impresso · " + ("intervalo manual" if key in self.limits else "ABP geométrico")
        if self.kind == "distância" and self.decision is not None:
            origin = self.decision.origin
            if self.decision.method == "geometry":
                key = tuple(sorted((z, t)))
                if key in self.limits:
                    origin = "Intervalo manual"
                elif key in PAIR_EVIDENCE:
                    score = geometric_score(distance, *PAIR_EVIDENCE[key][:2])
                    origin = "ABP-G1 · calibrado"
                else:
                    origin = "ABP-G1 · extrapolado por raios"
                environment = geometric_environment(z, t)
                if environment != "Par geométrico":
                    origin += " · " + environment
        return (f"{ELEMENTS[z]}{a+1}", f"{ELEMENTS[t]}{b+1}", distance, order, score, origin)

    def data(self, index, role):
        if index.isValid() and role == Qt.ItemDataRole.DisplayRole:
            val = self.values(index.row())[index.column()]
            return "Indisponível" if val is None else (f"{val:.5f}" if isinstance(val, float) else str(val))


class Bonds(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.calc = window.calculation
        self.frame = self.valence = self.populations = self.preview_actor = None
        self.image_labels = []
        self.previewing = False
        self.model = BondTable(self)
        self.model.pairs = ()
        layout = QVBoxLayout(self)
        bar = QHBoxLayout()
        self.method = QComboBox()
        for title, key in (("Automático · ABP", "auto"), ("Geometria · ABP", "geometry"), ("Legado · dev7", "legacy")):
            self.method.addItem(title, key)
        self.method.setCurrentIndex(self.method.findData(window.perception_mode))
        self.method.setEnabled(self.calc.bonds is None and not self.calc.metadata.get("pbc"))
        self.method.setToolTip("Escolher a conectividade exibida na cena para este cálculo.")
        self.method.activated.connect(self.change_method)
        bar.addWidget(self.method)
        self.sources = QComboBox()
        bar.addWidget(self.sources)
        save = QPushButton("Exportar CSV…")
        bar.addWidget(save)
        self.preview = QPushButton("Mostrar na estrutura")
        self.preview.setCheckable(True)
        self.preview.clicked.connect(self.draw_preview)
        bar.addWidget(self.preview)
        options = QPushButton("Opções")
        menu = QMenu(options)
        valence = menu.addAction("Atribuir valência com RDKit…", self.request_valence)
        valence.setEnabled(self.calc.bonds is None and not self.calc.metadata.get("pbc"))
        menu.addAction("Calcular índices de orbitais Molden…", self.request_populations)
        adjust = menu.addAction("Ajustar intervalo do par selecionado…", self.edit_limits)
        adjust.setEnabled(valence.isEnabled())
        self.clear_limits = QPushButton("Restaurar intervalos")
        self.clear_limits.clicked.connect(lambda: self.apply_limits({}))
        bar.addWidget(self.clear_limits)
        options.setMenu(menu)
        bar.addWidget(options)
        bar.addStretch()
        layout.addLayout(bar)
        self.note = QLabel()
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().hide()
        layout.addWidget(self.table)
        self.table.clicked.connect(self.pick)
        self.sources.currentIndexChanged.connect(self.refresh)
        save.clicked.connect(self.export_dialog)
        self.sync_frame(window.frame)

    def sync_frame(self, frame):
        previous = self.sources.currentData()
        same = self.frame is not None
        if frame != self.frame:
            self.valence = self.populations = None
        self.frame = frame
        self.sources.blockSignals(True)
        self.sources.clear()
        self.electronic_kind, self.electronic_title, self.record = electronic_pairs(self.calc, frame)
        if self.record:
            self.sources.addItem(self.electronic_title, self.electronic_kind)
        if self.window.perception and self.window.perception.unreported_candidates:
            self.sources.addItem("Candidatos geométricos sem índice impresso", "candidatos")
        if self.window.perception and self.window.perception.shared_ligands:
            self.sources.addItem("Contatos diretos indeterminados entre centros", "pontes")
        if self.calc.bonds is not None:
            self.sources.addItem("Tabela de ligações · arquivo", "arquivo")
        else:
            self.sources.addItem("Pares exibidos na cena", "distância")
        if self.window.perception and self.window.perception.periodic_bridges:
            self.sources.addItem("Caminhos polares por imagens periódicas", "vias periódicas")
        if self.window.perception and self.window.perception.bridge_paths:
            self.sources.addItem("Possíveis pontes · caminhos centro–ligante–centro", "vias")
        from ...analysis.interactions import CONTACT_LABELS
        for key, title in CONTACT_LABELS.items():
            if self.window.contacts and self.window.contacts.get(key):
                self.sources.addItem(title, key)
        if self.populations is not None:
            self.sources.addItem("Mayer · matriz Molden", "mayer_matrix")
            self.sources.addItem("Wiberg · Löwdin simétrico", "wiberg_lowdin")
            self.sources.addItem("População de sobreposição · Mulliken", "overlap_population")
        if self.valence is not None:
            self.sources.addItem("Valência atribuída · RDKit", "valência")
        index = self.sources.findData(previous) if same else -1
        self.sources.setCurrentIndex(max(0, index))
        self.sources.blockSignals(False)
        self.refresh()

    def refresh(self):
        self.clear_preview()
        kind = self.sources.currentData()
        self.preview.setEnabled(kind in ("mayer", "wbo", "valência"))
        if kind in ("mayer", "wbo"):
            pairs = self.record["pairs"]
            origin = f"{self.electronic_title} · limite de impressão {self.record['threshold']:g} · índice adimensional"
        elif kind in ("mayer_matrix", "wiberg_lowdin", "overlap_population"):
            pairs = self.populations[kind]
            origin = (f"{self.populations['engine']} · {self.sources.currentText()} · "
                      f"{Path(self.populations['source']).name} · todos os pares, sem corte")
        elif kind == "vias periódicas":
            pairs = self.window.perception.periodic_bridges
            origin = "Vizinhança de Hoppe · triagem de Allen · imagens relativas ao sítio compartilhado"
        elif kind == "vias":
            pairs = self.window.perception.bridge_paths
            origin = f"Caminho pelo sítio compartilhado · Allen · origem das arestas: {self.window.perception.origin}"
        elif kind == "pontes":
            pairs = self.window.perception.shared_ligands
            origin = "Geometria · possível ponte; ligação direta entre centros indeterminada"
        elif kind == "candidatos":
            pairs = self.window.perception.unreported_candidates
            origin = "ABP geométrico · sem índice eletrônico impresso neste quadro"
        elif self.window.contacts and kind in self.window.contacts:
            pairs = self.window.contacts[kind]
            origin = f"{self.sources.currentText()} · triagem geométrica · quadro {self.frame+1}"
        elif kind == "valência":
            pairs = [(a - 1, b - 1, val) for a, b, val in self.valence["bonds"]]
            origin = self.valence["origin"] + f" · carga total {self.valence['charge_e']:+d} e"
        else:
            pairs = self.window.current_bonds
            origin = (self.calc.metadata.get("bond_origin", "Tabela MDL V2000 · ordem explícita do arquivo") if kind == "arquivo" else
                      "Raios covalentes de Cordero · distância > 0,3 Å e ≤ 1,20 × soma dos raios")
            if kind == "distância" and self.window.perception:
                origin = self.window.perception.origin
            if kind != "arquivo" and self.calc.metadata.get("pbc"):
                origin = "Inferência de pares periódicos indisponível nesta visualização."
        self.clear_limits.setVisible(bool(self.window.pair_limits))
        if kind == "distância" and self.window.pair_limits:
            overrides = ", ".join(f"{ELEMENTS[a]}–{ELEMENTS[b]} ({lo:g}, {hi:g}] Å"
                                  for (a, b), (lo, hi) in self.window.pair_limits.items())
            origin += " · intervalos definidos pelo usuário: " + overrides
        if self.calc.metadata.get("bond_table_issue"):
            origin += " · " + self.calc.metadata["bond_table_issue"]
        self.origin = origin
        self.note.setText(f"Quadro {self.frame + 1} · {len(pairs)} pares · {origin}")
        self.model.decision = self.window.perception
        self.model.limits = self.window.pair_limits
        self.model.set_pairs(self.calc, self.frame, pairs, kind)

    def change_method(self, index):
        self.window.stop_play()
        self.window.start_job(self.calc.source, self.calc, self.frame, perception_mode=self.method.itemData(index))

    def edit_limits(self):
        selected = self.window.selected
        if len(selected) != 2:
            self.note.setText("Selecione dois átomos na estrutura para ajustar esse par de elementos.")
            return
        a, b = sorted(int(self.calc.atomic_numbers[i - 1]) for i in selected)
        from ...model.abp import radius_prior, RADIUS_SCALE

        limits = PAIR_EVIDENCE.get((a, b))
        ref, scale = radius_prior()
        default = (limits[0] + limits[1]) / 2 if limits else ref[a,b] + RADIUS_SCALE * scale[a,b]
        low, high = self.window.pair_limits.get((a, b), (0.3, default))
        name = f"{ELEMENTS[a]}–{ELEMENTS[b]} · neste documento"
        low, ok = QInputDialog.getDouble(self, name, "Distância mínima, exclusiva (Å)", low, 0, 19.999, 3)
        if not ok:
            return
        high, ok = QInputDialog.getDouble(self, name, "Distância máxima, inclusiva (Å)",
                                          max(low + 0.001, high), low + 0.001, 20, 3)
        if ok:
            self.apply_limits({**self.window.pair_limits, (a, b): (low, high)})

    def apply_limits(self, limits):
        self.window.stop_play()
        self.window.start_job(self.calc.source, self.calc, self.frame, pair_limits=limits)

    def request_populations(self):
        path, _ = QFileDialog.getOpenFileName(self, "Orbitais restritos do mesmo quadro", "",
                                              "Molden (*.molden *.mold *.input);;Todos (*)")
        if path:
            self.window.stop_play()
            self.window.start_job(self.calc.source, self.calc, self.frame, population_file=path)

    def accept_populations(self, result):
        self.populations = result
        self.sync_frame(self.frame)
        self.sources.setCurrentIndex(self.sources.findData("mayer_matrix"))

    def request_valence(self):
        charge, ok = QInputDialog.getInt(
            self, "Atribuição de valência",
            "Para molécula isolada de camada fechada com hidrogênios explícitos. Carga total (e)",
            self.calc.properties.get("charge", {}).get("value") or 0, -100, 100)
        if ok:
            self.window.stop_play()
            self.window.start_job(self.calc.source, self.calc, self.frame, valence_charge=charge)

    def accept_valence(self, result):
        self.valence = result
        self.sync_frame(self.frame)
        self.sources.setCurrentIndex(self.sources.findData("valência"))
        self.preview.click()

    def clear_preview(self, restore=True):
        scene = self.window.viewer.scene
        for caption in self.image_labels:
            scene.renderer.RemoveActor(caption)
        self.image_labels.clear()
        if self.preview_actor is not None:
            scene.renderer.RemoveActor(self.preview_actor)
            self.preview_actor = None
        if self.previewing and restore:
            scene.show(self.calc.atomic_numbers, self.calc.coords_angstrom[self.frame], self.window.current_bonds,
                       self.calc.atom_ids, reset=False, render=False)
            scene.show_candidates(self.window.perception.display_candidates)
            scene.annotate(self.window.selected, self.window.contacts)
        self.previewing = False
        self.preview.setChecked(False)

    def draw_preview(self, enabled):
        if not enabled:
            self.clear_preview()
            return
        from ...render.annotations import segments

        scene = self.window.viewer.scene
        positions = self.calc.coords_angstrom[self.frame]
        self.window.stop_transition()
        if self.model.kind in ("mayer", "wbo"):
            # Overlay the printed pairs with a distinct colour; the index is continuous.
            if len(self.model.pairs) > 10000:
                self.preview.setChecked(False)
                self.note.setText("A prévia 3D admite até 10.000 pares. A tabela e a exportação estão completas.")
                return
            scene.show(self.calc.atomic_numbers, positions, (), self.calc.atom_ids, reset=False, render=False)
            self.preview_actor = segments(((positions[a], positions[b]) for a, b, _ in self.model.pairs),
                                          (0.04, 0.55, 0.54), dashed=True)
            scene.renderer.AddActor(self.preview_actor)
        else:
            scene.show(self.calc.atomic_numbers, positions, self.model.pairs, self.calc.atom_ids,
                       reset=False, render=False)
        self.previewing = True
        scene.annotate(self.window.selected, self.window.contacts)

    def pick(self, index):
        pair = self.model.pairs[index.row()]
        if self.model.kind == "vias periódicas":
            from ...render.annotations import segments
            self.clear_preview()
            a, x, b = pair.points(self.calc, self.frame)
            self.preview_actor = segments([(x,a),(x,b)], (0.04,0.55,0.54))
            self.preview_actor.GetProperty().SetLineWidth(4)
            from ...render.annotations import label
            from ...render.camera import frame_all
            scene = self.window.viewer.scene
            renderer = scene.renderer
            renderer.AddActor(self.preview_actor)
            for position, atom, shift in ((a,pair.a,pair.image_a),(b,pair.b,pair.image_b)):
                caption = label(position, f"{ELEMENTS[self.calc.atomic_numbers[atom]]}{atom+1} {shift}")
                renderer.AddActor(caption)
                self.image_labels.append(caption)
            visible = []
            for point in (a,x,b):
                renderer.SetWorldPoint(*point, 1.)
                renderer.WorldToDisplay()
                px, py, depth = renderer.GetDisplayPoint()
                width, height = scene.window.GetSize()
                visible.append(8 <= px <= width-8 and 8 <= py <= height-8 and 0 <= depth <= 1)
            if not all(visible):
                coords = np.array([a,x,b])
                bounds = np.column_stack((coords.min(axis=0)-.5, coords.max(axis=0)+.5))
                frame_all(renderer, tuple(bounds.ravel()))
            self.window.selected = [pair.site+1]
            self.window.describe()
            row = pair.record(self.calc, self.frame)
            self.note.setText(f"Imagens relativas a X{pair.site+1} · A–X {row['AX_Angstrom']:.4f} Å · "
                              f"X–B {row['XB_Angstrom']:.4f} Å · A–X–B {row['AXB_graus']:.3f}°")
            return
        a, b = pair[:2]
        if self.model.kind == "vias":
            from ...render.annotations import segments
            self.clear_preview()
            scene = self.window.viewer.scene
            pts = scene.positions
            sites = self.model.pairs[index.row()][2]
            self.preview_actor = segments(((pts[center], pts[site]) for site in sites for center in (a, b)),
                                         (0.04, 0.61, 0.56), dashed=True)
            self.preview_actor.GetProperty().SetLineWidth(4)
            scene.renderer.AddActor(self.preview_actor)
            self.window.selected = [int(a)+1, sites[0]+1, int(b)+1]
            self.window.describe()
            self.window.measure()
        elif isinstance(a, tuple) or isinstance(b, tuple):
            from ...analysis.interactions import contact_point
            from ...render.annotations import segments

            self.clear_preview()
            scene = self.window.viewer.scene
            line = (contact_point(scene.positions,a), contact_point(scene.positions,b))
            self.preview_actor = segments([line], (0.1, 0.3, 0.86), dashed=True)
            scene.renderer.AddActor(self.preview_actor)
            scene.window.Render()
        else:
            self.window.selected = [int(a) + 1, int(b) + 1]
            self.window.describe()
            self.window.measure()
        first, second, d, order, score, origin = self.model.values(index.row())
        parts = [f"{first}–{second}", f"d = {d:.5f} Å", origin]
        if order is not None:
            parts.append(f"População de sobreposição: {order:g} e" if self.model.kind == "overlap_population"
                         else f"Ordem / índice: {order}")
        if score is not None:
            parts.append(f"C geom. = {score:.4f} (ABP-G1, adimensional)")
        self.note.setText(" · ".join(parts))

    def export_to(self, path):
        if Path(path).resolve() == Path(self.calc.source).resolve():
            raise ValueError("Escolha um destino diferente do arquivo do cálculo.")
        with Path(path).open("w", encoding="utf8", newline="") as stream:
            out = csv.writer(stream)
            if self.model.kind == "vias periódicas":
                headers = ("A","imagem_A","X","imagem_X","B","imagem_B","AX_Angstrom","XB_Angstrom","AXB_graus")
                out.writerow(("arquivo","quadro",*headers,"origem"))
                for path in self.model.pairs:
                    row = path.record(self.calc, self.frame)
                    out.writerow((Path(self.calc.source).name,self.frame+1,*(row[k] for k in headers),self.origin))
                return
            if self.model.kind == "vias":
                from ...analysis.geometry import angle
                pts = self.calc.coords_angstrom[self.frame]
                out.writerow(["arquivo", "quadro", "centro_A", "sitio_X", "centro_B", "AX_Angstrom",
                              "XB_Angstrom", "AXB_graus", "origem_das_arestas", "interpretacao"])
                for a,b,sites in self.model.pairs:
                    for x in sites:
                        out.writerow([Path(self.calc.source).name,self.frame+1,a+1,x+1,b+1,
                                      np.linalg.norm(pts[a]-pts[x]),np.linalg.norm(pts[b]-pts[x]),
                                      angle(pts[a],pts[x],pts[b]),self.window.perception.origin,
                                      "caminho polar candidato"])
                return
            headers = [self.model.headerData(i, Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole)
                       for i in range(self.model.columnCount())]
            out.writerow(("arquivo", "quadro", "origem", *headers))
            for i in range(self.model.rowCount()):
                out.writerow((Path(self.calc.source).name, self.frame + 1, self.origin, *self.model.values(i)))

    def export_dialog(self):
        path, _ = QFileDialog.getSaveFileName(self, "Exportar pares", "", "Tabela (*.csv)")
        if path:
            try:
                self.export_to(path)
            except (OSError, ValueError) as error:
                self.note.setText(str(error))
