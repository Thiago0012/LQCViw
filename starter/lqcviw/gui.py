"""Desktop entry point."""
import sys

from PySide6.QtWidgets import QApplication

from .ui.main_window import Window


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("LQCViw")
    window = Window()
    window.show()
    if len(sys.argv) > 1:
        window.show_file(sys.argv[1])
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
