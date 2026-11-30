"""Editable rendering parameters for the active VTK scene."""

from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QPushButton,
)
from ..render.styles import STYLES
from ..io.xyz import ELEMENTS


def edit_appearance(window):
    scene = window.viewer.scene
    dialog = QDialog(window)
    dialog.setWindowTitle("Representação molecular")
    form = QFormLayout(dialog)
    style = QComboBox()
    style.addItems(STYLES)
    style.setCurrentText(scene.style)
    form.addRow("Estilo", style)
    lighting = QComboBox()
    lighting.addItems(["Frontal", "Estúdio", "Lateral"])
    lighting.setCurrentText(scene.lighting)
    form.addRow("Iluminação", lighting)

    def number(title, value, minimum, maximum):
        box = QDoubleSpinBox()
        box.setRange(minimum, maximum)
        box.setSingleStep(0.05)
        box.setValue(value)
        form.addRow(title, box)
        return box

    def check(title, value):
        box = QCheckBox(title)
        box.setChecked(value)
        form.addRow(box)
        return box

    atoms = number("Escala dos átomos", scene.atom_scale, 0.2, 2.5)
    bonds = number("Escala das ligações", scene.bond_scale, 0.2, 3.0)
    gloss = number("Brilho especular", scene.actor.GetProperty().GetSpecular(), 0, 1)
    opacity = number("Opacidade das isosuperfícies", scene.surface_opacity, 0.05, 1.0)
    multiple = check("Cilindros para ordens duplas e triplas explícitas", scene.multiple)
    aa = check("Suavizar contornos (FXAA)", scene.renderer.GetUseFXAA())
    labels = check("Numerar átomos (até 300 por cena)", scene.all_labels)
    axes = check("Mostrar eixos cartesianos", window.viewer.axes.GetEnabled())
    colors = {}
    elements = QComboBox()
    if scene.numbers is not None:
        elements.addItems([ELEMENTS[n] for n in sorted(set(scene.numbers))])
    form.addRow("Elemento", elements)

    def choose_color(which):
        if which == "element":
            if not elements.currentText():
                return
            key = ELEMENTS.index(elements.currentText())
            initial = scene.mapper.GetLookupTable().GetTableValue(key)[:3]
        else:
            key = "background"
            initial = scene.renderer.GetBackground()
        color = QColorDialog.getColor(QColor.fromRgbF(*colors.get(key, initial)), dialog)
        if color.isValid():
            colors[key] = color.getRgbF()[:3]

    for key, title in (("element", "Cor do elemento…"), ("background", "Cor de fundo…")):
        button = QPushButton(title)
        button.clicked.connect(lambda _checked=False, key=key: choose_color(key))
        form.addRow(button)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    form.addRow(buttons)
    if not dialog.exec():
        return
    scene.atom_scale, scene.bond_scale = atoms.value(), bonds.value()
    scene.surface_opacity = opacity.value()
    for actor in scene.surfaces:
        actor.GetProperty().SetOpacity(scene.surface_opacity)
    scene.style, scene.multiple, scene.all_labels = (
        style.currentText(),
        multiple.isChecked(),
        labels.isChecked(),
    )
    scene.apply_style()
    scene.set_lighting(lighting.currentText())
    scene.actor.GetProperty().SetSpecular(gloss.value())
    scene.renderer.SetUseFXAA(aa.isChecked())
    window.viewer.axes.SetEnabled(axes.isChecked())
    table = scene.mapper.GetLookupTable()
    for key, value in colors.items():
        if key == "background":
            scene.renderer.SetBackground(*value)
        else:
            scene.element_colors[key] = value
            table.SetTableValue(key, *value, 1.0)
    table.Modified()
    scene.annotate(window.selected, window.contacts)


def save_appearance(settings, viewer):
    import json

    scene = viewer.scene
    settings.setValue(
        "render-v2",
        json.dumps(
            {
                "style": scene.style,
                "lighting": scene.lighting,
                "atoms": scene.atom_scale,
                "bonds": scene.bond_scale,
                "multiple": scene.multiple,
                "labels": scene.all_labels,
                "axes": bool(viewer.axes.GetEnabled()),
                "gloss": scene.actor.GetProperty().GetSpecular(),
                "opacity": scene.surface_opacity,
                "fxaa": bool(scene.renderer.GetUseFXAA()),
                "background": scene.renderer.GetBackground(),
                "colors": scene.element_colors,
            }
        ),
    )


def restore_appearance(settings, viewer):
    import json

    try:
        saved = json.loads(settings.value("render-v2", "{}"))
        scene = viewer.scene
        if not saved or saved.get("style") not in STYLES:
            return
        scene.surface_opacity = max(0.05, min(1.0, float(saved.get("opacity", 0.55))))
        scene.atom_scale = max(0.2, min(2.5, float(saved["atoms"])))
        scene.bond_scale = max(0.2, min(3.0, float(saved["bonds"])))
        scene.style, scene.multiple, scene.all_labels = saved["style"], saved["multiple"], saved["labels"]
        scene.apply_style()
        scene.set_lighting(saved.get("lighting", "Frontal"))
        scene.actor.GetProperty().SetSpecular(saved["gloss"])
        scene.renderer.SetUseFXAA(saved["fxaa"])
        scene.renderer.SetBackground(*saved["background"])
        viewer.axes.SetEnabled(saved["axes"])
        for key, value in saved["colors"].items():
            number = int(key)
            if 1 <= number <= 118:
                scene.element_colors[number] = value
                scene.mapper.GetLookupTable().SetTableValue(number, *value, 1.0)
    except (AttributeError, KeyError, TypeError, ValueError):
        settings.remove("render-v2")


# VTK mapper, relative radii, lighting and specular strength. Element colours stay user-defined.
PRESETS = {
    "Estrutura analítica": ("Bolas e varetas", 0.85, 0.85, "Estúdio", 0.24),
    "Volume molecular": ("Esferas vdW", 1.0, 1.0, "Lateral", 0.18),
    "Complexo de coordenação": ("Bolas e varetas", 0.76, 0.67, "Estúdio", 0.26),
    "Rede cristalina": ("Bolas e varetas", 0.66, 0.62, "Lateral", 0.20),
    "Biomolécula compacta": ("Rápido", 0.62, 0.58, "Frontal", 0.15),
    "Superfície eletrônica": ("Licorice", 0.60, 0.62, "Lateral", 0.18),
    "Traçado de ligações": ("Licorice", 0.80, 0.80, "Estúdio", 0.32),
}


def apply_preset(window, name):
    scene = window.viewer.scene
    style, scene.atom_scale, scene.bond_scale, light, gloss = PRESETS[name]
    scene.set_lighting(light)
    scene.actor.GetProperty().SetSpecular(gloss)
    scene.set_style(style)
