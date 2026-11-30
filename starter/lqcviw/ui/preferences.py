"""Application-owned light palette and compact scientific desktop controls."""

from PySide6.QtCore import QByteArray
from PySide6.QtGui import QColor, QIcon, QPalette, QPixmap
from PySide6.QtWidgets import QApplication


def apply_light_theme():
    app = QApplication.instance()
    if app.property("lqc-light"):
        return
    app.setStyle("Fusion")
    palette = QPalette()
    colors = {
        "Window": "#f5f7fa",
        "WindowText": "#182333",
        "Base": "#ffffff",
        "AlternateBase": "#f3f6fa",
        "Text": "#182333",
        "Button": "#eff3f8",
        "ButtonText": "#182333",
        "Highlight": "#c9e1fc",
        "HighlightedText": "#102f52",
        "ToolTipBase": "#ffffff",
        "ToolTipText": "#182333",
        "PlaceholderText": "#647489",
    }
    for name, value in colors.items():
        palette.setColor(getattr(QPalette.ColorRole, name), QColor(value))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor("#758398"))
    app.setPalette(palette)
    app.setStyleSheet("""
      QMainWindow {background:#f5f7fa}
      QMenuBar,QToolBar {background:#fafbfd; border-bottom:1px solid #cbd5e1}
      QToolBar {spacing:4px;padding:3px} QToolBar QToolButton {padding:3px 7px}
      QToolButton:hover,QToolButton:checked {background:#deedfc;border-radius:4px}
      QDockWidget::title {background:#e8eef6;padding:5px;font-weight:600}
      QTreeWidget {border:1px solid #d4dee9; alternate-background-color:#f5f8fc}
      QHeaderView::section {background:#f0f4f9;border:0;border-bottom:1px solid #d4dee9;padding:3px}
      QLineEdit {background:white;border:1px solid #c6d0dc;border-radius:4px;padding:4px}
      QTabBar::tab:selected {background:#e1edfc;color:#163f6d}
      QTabWidget::pane {border:1px solid #ccd6e2}
      QStatusBar {background:#f1f5f5;border-top:1px solid #c9d5d6}
      QMenuBar {background:#203b45;color:#f2f7f7;padding:2px 6px}
      QMenuBar::item:selected {background:#375860;color:white}
      QToolBar {background:white;border:0;border-bottom:1px solid #becfd0;spacing:2px}
      QToolBar::separator {width:1px;background:#d6e1e1;margin:6px}
      QLabel#brandMark {font-size:17px;font-weight:700;color:#164653;padding:0 9px}
      QWidget#documentBar {background:#eff5f4;border-bottom:1px solid #cadad7}
      QLabel#documentTitle {font-weight:600;color:#244752}
      #documentBar QToolButton {color:#115f61;background:white;border:1px solid #abcac4;border-radius:4px;padding:4px 14px 4px 8px}
      QDockWidget::title {background:#e6eeef;color:#264a54;border-bottom:1px solid #cad7d9;padding:5px 7px}
      #analysisCard {text-align:left;background:#f6fafb;border:1px solid #c8d8db;border-radius:4px;padding:5px 9px}
      #analysisCard:hover {background:#dcedef;border-color:#46827e}
      #transport {background:#eaf2f2;border-top:1px solid #b5cacc}
      QTreeWidget::item {padding:2px 0}
      QTreeWidget::item:selected {background:#d4eae6;color:#163d40}
      QTabBar::tab {padding:5px 9px}
      QTabBar::tab:selected {background:white;color:#126668;border-bottom:2px solid #20867a}
    """)
    app.setProperty("lqc-light", True)


# Original line icons on a common 24-unit grid.
_PATHS = {
    "project": "M3 8V5h7l2 3h9v12H3Z M3 10h18",
    "file": "M6 3h8l4 4v14H6Z M14 3v5h4 M9 12h6 M9 16h6",
    "crystal": "M3 8l9-5 9 5v9l-9 5-9-5Z M3 8l9 5 9-5 M12 13v9",
    "energy": "M3 3v17h18 M5 15l5-7 4 4 6-8",
    "logo": "M3 7l8-4 9 5v9l-8 4-9-5Z M3 7l9 5 8-4 M12 12v9 M6 14l4 2",
    "orbital": "M4 17c-4-7 4-13 8-5 4 8 12 2 8-5-3-4-5 1-8 5s-5 9-8 5Z",
    "open": "M3 18V6h6l2 3h10v3 M3 18l3-7h16l-3 8H3Z",
    "save": "M4 3h13l4 4v14H4Z M8 3v7h8V3 M8 21v-7h9v7",
    "distance": "M5 19l14-14 M3 17l4 4 M17 3l4 4",
    "angle": "M3 19h18 M3 19L15 4 M9 12q5 3 5 7",
    "fit": "M3 9V3h6 M15 3h6v6 M21 15v6h-6 M9 21H3v-6 M8 12h8 M12 8v8",
    "surface": "M2 16q3-2 6-9t8 2q2 6 6 7-10 8-20 0Z M5 16q7-1 10-8 M11 18q3-6 7-6",
    "spectrum": "M2 20h20 M3 15h3l3-11 3 13 3-8 2 6h4",
    "view": "M3 6h18 M3 12h18 M3 18h18 M8 3v6 M15 9v6 M10 15v6",
    "first": "M5 5v14 M18 5l-10 7 10 7Z",
    "prev": "M16 5l-10 7 10 7Z",
    "next": "M8 5l10 7-10 7Z",
    "last": "M19 5v14 M6 5l10 7-10 7Z",
    "play": "M6 3l14 9-14 9Z",
    "pause": "M8 4v16 M16 4v16",
}


def icon(name):
    accent = {"energy": "#9a6126", "orbital": "#61538c", "crystal": "#137d7d", "spectrum": "#286fa0", "project": "#588279"}.get(name, "#27535d")
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24">'
        f'<path d="{_PATHS[name]}" fill="none" stroke="{accent}" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>'
    )
    pixmap = QPixmap()
    pixmap.loadFromData(QByteArray(svg.encode()), "SVG")
    return QIcon(pixmap)


class ShortcutPreferences:
    """User bindings for scientific commands, stored as portable Qt key sequences."""
    def __init__(self, window, bindings):
        from PySide6.QtGui import QKeySequence

        self.window = window
        self.bindings = bindings
        for key, (action, default) in bindings.items():
            saved = window.settings.value("atalhos/" + key, default)
            action.setShortcut(QKeySequence(saved))

    def edit(self):
        from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QKeySequenceEdit, QLabel

        dialog = QDialog(self.window)
        dialog.setWindowTitle("Atalhos de teclado")
        form = QFormLayout(dialog)
        editors = {}
        for key, (action, _) in self.bindings.items():
            editor = QKeySequenceEdit(action.shortcut())
            editor.setMaximumSequenceLength(1)
            form.addRow(action.text(), editor)
            editors[key] = editor
        error = QLabel()
        error.setWordWrap(True)
        form.addRow(error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
                                   | QDialogButtonBox.StandardButton.RestoreDefaults)
        form.addRow(buttons)

        def commit():
            from PySide6.QtGui import QKeySequence
            from PySide6.QtGui import QAction

            occupied = {a.shortcut().toString() for a in self.window.findChildren(QAction)
                        if not a.shortcut().isEmpty() and a not in [v[0] for v in self.bindings.values()]}
            for editor in editors.values():
                sequence = editor.keySequence().toString()
                if sequence and sequence in occupied:
                    error.setText("O mesmo atalho está atribuído a dois comandos: " + sequence)
                    return
                if sequence:
                    occupied.add(sequence)
            for key, editor in editors.items():
                seq = editor.keySequence()
                self.bindings[key][0].setShortcut(seq)
                self.window.settings.setValue("atalhos/" + key, seq.toString(QKeySequence.SequenceFormat.PortableText))
            dialog.accept()

        def reset():
            from PySide6.QtGui import QKeySequence
            for key, editor in editors.items():
                editor.setKeySequence(QKeySequence(self.bindings[key][1]))

        buttons.accepted.connect(commit)
        buttons.rejected.connect(dialog.reject)
        buttons.button(QDialogButtonBox.StandardButton.RestoreDefaults).clicked.connect(reset)
        dialog.exec()
