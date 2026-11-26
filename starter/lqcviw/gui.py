"""Desktop entry point and supervised Qt worker."""

import json
import os
from pathlib import Path
import sys

from .ui.main_window import Window


def main():
    if sys.argv[1:2] != ["--qt-worker"]:
        from .launcher import main as launch

        return launch()
    from PySide6.QtCore import QTimer, qVersion
    from PySide6.QtWidgets import QApplication
    from vtkmodules.vtkCommonCore import vtkVersion

    ready = Path(sys.argv[2])
    args = sys.argv[3:]
    app = QApplication([sys.argv[0]])
    app.setApplicationName("LQCViw")
    window = Window()
    window.show()

    def first_frame():
        render = window.viewer.scene.window
        render.Render()
        if not render.SupportsOpenGL():
            app.exit(2)
            return
        gl = [
            line.strip()
            for line in render.ReportCapabilities().splitlines()
            if line.lower().startswith(
                ("opengl vendor string", "opengl renderer string", "opengl version string")
            )
        ]
        report = {
            "Qt": qVersion(),
            "plataforma": app.platformName(),
            "VTK": vtkVersion.GetVTKVersion(),
            "janela": render.GetClassName(),
            "OpenGL": gl,
            "software_solicitado": os.getenv("LIBGL_ALWAYS_SOFTWARE") == "1",
        }
        window.graphics_report = report
        staging = ready.with_suffix(".tmp")
        staging.write_text(json.dumps(report))
        staging.replace(ready)
        if "--diagnostico-grafico" in args:
            window.close()
        elif args:
            window.show_file(args[0])

    def initialize():
        try:
            first_frame()
        except Exception as exc:
            print(f"Falha ao validar a janela Qt/VTK: {exc}", file=sys.stderr)
            app.exit(2)

    QTimer.singleShot(0, initialize)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
