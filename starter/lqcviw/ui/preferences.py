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
      QStatusBar {border-top:1px solid #cbd5e1}
    """)
    app.setProperty("lqc-light", True)


# Original line icons on a common 24-unit grid.
_PATHS = {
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
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24">'
        f'<path d="{_PATHS[name]}" fill="none" stroke="#28517c" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>'
    )
    pixmap = QPixmap()
    pixmap.loadFromData(QByteArray(svg.encode()), "SVG")
    return QIcon(pixmap)
