"""Scientific properties grouped by scope with an explicit source for each row."""

from collections import Counter
import re

from PySide6.QtWidgets import (
    QButtonGroup,
    QGridLayout,
    QHeaderView,
    QLabel,
    QStackedWidget,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ...io.xyz import ELEMENTS

CATEGORIES = ("Estrutura", "Orbitais", "Vibrações", "Termodinâmica", "Espectros", "Interações")
_MISSING = "Indisponível"
_ORCA = re.compile(r"^\s*Coordinates from ORCA-job\b", re.I)
_ENERGY = re.compile(
    r"\sE\s*[:=]?\s+([-+]?(?:\d+\.?\d*|\.\d+)(?:[EeDd][-+]?\d+)?)\s*(Eh|Hartree|eV)?\s*$", re.I
)


def identity(calc, frame):
    meta = calc.metadata
    parser = meta.get("parser", "")
    comment = calc.frame_comments[frame] if calc.frame_comments else ""
    fmt = {
        "XYZ": "XYZ",
        "CREST ensemble": "multi-XYZ",
        "xTB": "Output de texto",
        "FCHK · Hessiana": "FCHK",
        "ORCA NEB": "Output de texto · banda NEB",
        "ORCA .hess": "Hessiana .hess",
        "FChk": "FCHK",
        "CUBE": "Gaussian CUBE",
    }.get(calc.engine, calc.engine)
    if meta.get("cclib_version") and calc.engine != "FChk":
        fmt = "Output de texto"
    engine = meta.get("package") or {"xTB": "xTB", "CREST ensemble": "CREST"}.get(calc.engine)
    if engine == "FChk":
        engine = None
    origin = parser or "leitor do arquivo"
    if calc.engine == "XYZ" and _ORCA.match(comment):
        engine, origin = "ORCA", "identificação explícita no comentário XYZ deste quadro"
    return fmt, engine or _MISSING, origin


def summaries(calc, frame, selected, contacts=None, composition=None, bond_origin=None):
    fmt, engine, origin = identity(calc, frame)
    meta, props = calc.metadata, calc.properties
    data = {category: [] for category in CATEGORIES}

    def add(category, group, label, value, source):
        data[category].append((group, label, str(value) if value is not None else _MISSING, source))

    def prop(category, group, label, key, mode=None):
        record = props.get(key)
        if not record:
            add(category, group, label, None, "O leitor não encontrou este dado.")
            return
        value, unit = record["value"], record.get("unit") or ""
        if unit == "1":
            unit = ""
        if mode == "last" and isinstance(value, list):
            value = value[-1] if value else None
        if isinstance(value, float):
            value = f"{value:.10g}"
        if isinstance(value, list):
            value = f"{len(value)} " + ("canais" if key == "moenergies" else "valores")
        add(
            category, group, label, f"{value} {unit}".strip() if value is not None else None, record["origin"]
        )

    add("Estrutura", "Arquivo", "Formato", fmt, "detecção do leitor")
    add("Estrutura", "Arquivo", "Programa", engine, origin)
    method = meta.get("functional") or meta.get("methods")
    if isinstance(method, list):
        method = ", ".join(dict.fromkeys(map(str, method)))
    add("Estrutura", "Arquivo", "Método", method or None, "metadados do cálculo")
    add("Estrutura", "Arquivo", "Base", meta.get("basis_set"), "metadados do cálculo")
    group = "Geometria"
    add(
        "Estrutura",
        group,
        "Quadro",
        f"{frame + 1} / {len(calc.coords_angstrom)}",
        "índice da geometria",
    )
    if "orca_neb_profile" in meta:
        add(
            "Estrutura",
            group,
            "Imagem no output ORCA",
            meta["geometry_steps"][frame]["neb_image"],
            origin,
        )
        prop("Termodinâmica", "Banda NEB", "Barreira direta discreta", "neb_barrier")
        prop(
            "Termodinâmica",
            "Banda NEB",
            "Barreira reversa discreta",
            "neb_reverse_barrier",
        )
        prop(
            "Termodinâmica",
            "TS refinado",
            "Energia relativa ao reagente",
            "neb_ts_relative",
        )
    if "nebenergies" in props:
        entry = props["nebenergies"]
        add(
            "Estrutura",
            group,
            "Energia da imagem NEB",
            f"{entry['value'][frame]:.9g} eV",
            entry["origin"],
        )
        prop("Termodinâmica", "Banda NEB", "Barreira direta discreta", "neb_barrier")
        prop(
            "Termodinâmica",
            "Banda NEB",
            "Barreira reversa discreta",
            "neb_reverse_barrier",
        )
    steps = meta.get("geometry_steps")
    if steps:
        step = steps[frame]
        if step.get("energy_Eh") is not None:
            add(
                "Estrutura", group, "Energia do quadro", f"{step['energy_Eh']:.12g} Eh", step["energy_origin"]
            )
        for key, (value, target, passed) in step["criteria"].items():
            add(
                "Estrutura",
                "Convergência",
                key,
                f"{value:g} / {target:g} · " + ("atingido" if passed else "em aberto"),
                "valor e limite impressos no quadro",
            )
        if step.get("irc"):
            irc = step["irc"]
            if step.get("irc_energy_Eh") is not None:
                add(
                    "Estrutura",
                    group,
                    "Energia IRC",
                    f"{step['irc_energy_Eh']:.12g} Eh",
                    step["irc_energy_origin"],
                )
            add(
                "Estrutura",
                group,
                "IRC",
                f"{irc['direction']} · ponto {irc['point']}",
                "Gaussian:Point Number / Path Number",
            )
    counts = composition or Counter(ELEMENTS[n] for n in calc.atomic_numbers)
    add(
        "Estrutura",
        group,
        "Composição",
        " · ".join(f"{s} {n}" for s, n in counts.items()),
        "números atômicos",
    )
    add("Estrutura", group, "Átomos", len(calc.atom_ids), "coordenadas do arquivo")
    add(
        "Estrutura",
        group,
        "Seleção",
        " → ".join(f"{ELEMENTS[calc.atomic_numbers[i - 1]]}{i}" for i in selected) or "Nenhuma",
        "IDs estáveis na geometria",
    )
    add(
        "Estrutura",
        "Arquivo",
        "Término",
        "Normal" if calc.status == "normal termination" else None,
        "marcador de término no output",
    )
    if "lammps_steps" in meta:
        add("Estrutura", group, "Passo LAMMPS", meta["lammps_steps"][frame], "ITEM: TIMESTEP")
        if "frame_times_ps" in meta:
            add("Estrutura", group, "Tempo (ps)", meta["frame_times_ps"][frame], "ITEM: TIME e ITEM: UNITS")
        if selected:
            add("Estrutura", group, "IDs da seleção no dump", ", ".join(str(meta["lammps_atom_ids"][i-1]) for i in selected), "ITEM: ATOMS id")
    if "totalenergy" in props:
        prop("Estrutura", "Estado eletrônico", "Energia total", "totalenergy")
    prop("Estrutura", "Estado eletrônico", "Carga", "charge")
    prop("Estrutura", "Estado eletrônico", "Multiplicidade", "mult")
    prop("Estrutura", "Estado eletrônico", "Última energia SCF", "scfenergies", "last")
    if calc.frame_comments and _ORCA.match(calc.frame_comments[frame]):
        match = _ENERGY.search(calc.frame_comments[frame])
        if match:
            add(
                "Estrutura",
                "Geometria",
                "Energia do quadro",
                match[1] + " " + (match[2] or "(unidade não indicada)"),
                "campo E do comentário ORCA/XYZ",
            )
    if "conformerenergies" in props:
        entry = props["conformerenergies"]
        add(
            "Estrutura",
            group,
            "Energia do confôrmero",
            f"{entry['value'][frame]} {entry['unit']}",
            entry["origin"],
        )
    for key, label in (
        ("freeenergy", "Energia livre"),
        ("enthalpy", "Entalpia"),
        ("entropy", "Entropia"),
        ("temperature", "Temperatura"),
        ("pressure", "Pressão"),
        ("zpve", "Energia de ponto zero"),
    ):
        prop("Termodinâmica", "Valores do cálculo", label, key)
    for key, label in (("moenergies", "Energias por spin"), ("homos", "Índices HOMO (base zero)")):
        prop("Orbitais", "Estrutura eletrônica", label, key)
    levels = props.get("moenergies", {}).get("value", [])
    for spin, homo in enumerate(props.get("homos", {}).get("value", [])):
        if not isinstance(homo, int) or spin >= len(levels) or homo < 0 or homo >= len(levels[spin]):
            continue
        energies = levels[spin]
        occupied = energies[homo]
        virtual = energies[homo + 1] if homo + 1 < len(energies) else None
        section = ("Canal α" if spin == 0 else "Canal β") if len(levels) > 1 else "Orbitais do cálculo"
        source = props["moenergies"]["origin"] + " e " + props["homos"]["origin"]
        for label, value in (
            ("HOMO", occupied),
            ("LUMO", virtual),
            (
                "Gap HOMO–LUMO",
                virtual - occupied if virtual is not None and occupied is not None else None,
            ),
        ):
            add(
                "Orbitais",
                section,
                label,
                f"{value:.5g} eV" if value is not None else None,
                source,
            )
    if calc.volume is not None:
        prop("Orbitais", "Campo escalar", "Grandeza", "scalar_quantity")
        add(
            "Orbitais",
            "Campo escalar",
            "Grade",
            " × ".join(map(str, calc.volume.values.shape)),
            "cabeçalho CUBE",
        )
    freqs = props.get("vibfreqs", {}).get("value", [])
    add(
        "Vibrações",
        "Modos normais",
        "Número de modos",
        len(freqs) if freqs else None,
        "frequências do cálculo",
    )
    available = [x for x in freqs if x is not None]
    if available:
        add(
            "Vibrações",
            "Modos normais",
            "Menor frequência",
            f"{min(available):.4f} cm⁻¹",
            props["vibfreqs"]["origin"],
        )
        add(
            "Vibrações",
            "Modos normais",
            "Imaginários",
            sum(x < 0 for x in available),
            props["vibfreqs"]["origin"],
        )
    for key, label in (
        ("vibirs", "Intensidades IR"),
        ("vibramans", "Atividades Raman"),
        ("etoscs", "Forças de oscilador"),
    ):
        prop("Espectros", "Transições", label, key)
    add(
        "Interações",
        "Conectividade",
        "Origem",
        bond_origin or ("tabela do arquivo" if calc.bonds is not None else "inferência por distância"),
        "leitor e preparação da cena",
    )
    from ...model.abp import electronic_pairs

    _, title, entry = electronic_pairs(calc, frame)
    if entry:
        add("Interações", title, "Pares impressos", len(entry["pairs"]),
            f"{title} · quadro {frame + 1} com limite {entry['threshold']:g}")
        if len(selected) == 2:
            pair = sorted(i - 1 for i in selected)
            index = next((v for a, b, v in entry["pairs"] if [a, b] == pair), None)
            add("Interações", title, "Par selecionado", index,
                f"{title}. Pares omitidos têm índice indisponível.")
    from ...analysis.interactions import CONTACT_LABELS

    for key, label in CONTACT_LABELS.items():
        add(
            "Interações",
            "Critérios geométricos",
            label,
            len(contacts.get(key, ())) if contacts is not None else "Não calculado",
            "busca espacial no quadro atual; a cena mostra até 500 pares por classe",
        )
    return data


class Properties(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        buttons = QGridLayout()
        buttons.setSpacing(2)
        layout.addLayout(buttons)
        self.stack = QStackedWidget()
        self.group = QButtonGroup(self)
        self.trees = {}
        for i, category in enumerate(CATEGORIES):
            button = QToolButton()
            button.setText(category)
            button.setCheckable(True)
            button.setChecked(i == 0)
            self.group.addButton(button, i)
            buttons.addWidget(button, i // 3, i % 3)
            from PySide6.QtWidgets import QSizePolicy

            button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            tree = QTreeWidget()
            tree.setHeaderLabels(["Propriedade", "Valor"])
            tree.setAlternatingRowColors(True)
            tree.setIndentation(11)
            tree.header().setStretchLastSection(False)
            tree.header().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
            tree.currentItemChanged.connect(self.detail)
            self.trees[category] = tree
            self.stack.addWidget(tree)
        self.group.idClicked.connect(self.stack.setCurrentIndex)
        layout.addWidget(self.stack)
        self.source = QLabel("Selecione uma propriedade para consultar a origem.")
        self.source.setWordWrap(True)
        layout.addWidget(self.source)

    def detail(self, item, _previous):
        if item and item.parent():
            self.source.setText(item.toolTip(1))

    def show_record(self, calc, frame, selected, contacts, composition=None, bond_origin=None):
        self.source.setText("Selecione uma propriedade para consultar a origem.")
        for category, rows in summaries(calc, frame, selected, contacts, composition, bond_origin).items():
            tree = self.trees[category]
            collapsed = {
                tree.topLevelItem(i).text(0)
                for i in range(tree.topLevelItemCount())
                if not tree.topLevelItem(i).isExpanded()
            }
            tree.clear()
            groups = {}
            for group, label, value, source in rows:
                if group not in groups:
                    parent = QTreeWidgetItem(tree, [group])
                    parent.setFirstColumnSpanned(True)
                    font = parent.font(0)
                    font.setBold(True)
                    parent.setFont(0, font)
                    groups[group] = parent
                    parent.setExpanded(group not in collapsed)
                item = QTreeWidgetItem(groups[group], [label, value])
                tooltip = f"{label} · {value}\nOrigem: {source}"
                item.setToolTip(0, tooltip)
                item.setToolTip(1, tooltip)
