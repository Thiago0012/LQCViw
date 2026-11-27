"""Measure normal-mode playback in the Qt/VTK application with a real calculation."""

import argparse
from importlib.metadata import version
import json
from pathlib import Path
from time import monotonic

import numpy as np
from PySide6.QtCore import QEventLoop, QTimer, Qt
from PySide6.QtWidgets import QApplication


def wait_until(app, predicate, timeout=45):
    loop = QEventLoop()
    poll = QTimer()
    poll.timeout.connect(lambda: loop.quit() if predicate() else None)
    poll.start(10)
    QTimer.singleShot(timeout * 1000, loop.quit)
    loop.exec()
    poll.stop()
    app.processEvents()
    if not predicate():
        raise RuntimeError("tempo esgotado esperando a interface")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("calculo", type=Path)
    parser.add_argument("--modo", type=int, default=1)
    parser.add_argument("--segundos", type=int, default=4)
    parser.add_argument("--captura", type=Path)
    args = parser.parse_args()
    if args.modo < 1 or args.segundos < 2:
        parser.error("informe modo a partir de 1 e amostra de pelo menos dois segundos")
    from lqcviw.gui import Window
    import lqcviw

    app = QApplication([])
    window = Window()
    window.resize(1280, 780)
    window.show()
    scene = window.viewer.scene
    window.show_file(args.calculo)
    wait_until(app, lambda: not window.jobs)
    if window.calculation is None:
        raise RuntimeError(window.statusBar().currentMessage())

    row = args.modo - 1
    window.open_analysis(("mode", row))
    wait_until(app, lambda: not window.jobs)
    if not window.mode_timer.isActive():
        window.start_mode(row)  # dev4 selecionava o modo pela árvore e exigia Animar.
    if not window.mode_timer.isActive():
        raise RuntimeError(window.mode_panel.note.text())

    wait_until(
        app,
        lambda: scene.positions is not None
        and np.any(scene.positions != window.calculation.coords_angstrom[window.frame]),
    )
    sample = QEventLoop()
    frames = []
    observer = scene.window.AddObserver("EndEvent", lambda *_: frames.append(monotonic()))
    QTimer.singleShot(args.segundos * 1000, sample.quit)
    sample.exec()
    scene.window.RemoveObserver(observer)
    if len(frames) < 2:
        raise RuntimeError("nenhum intervalo de renderização medido")

    if args.captura:
        document = next(item for item in window.explorer.files.values() if item.text(0) == args.calculo.name)
        modes = next(
            document.child(i)
            for i in range(document.childCount())
            if document.child(i).text(0).startswith("Frequências")
        )
        modes.setExpanded(True)
        if modes.childCount() == window.mode_panel.table.rowCount():
            item = modes.child(row)
            window.explorer.tree.setCurrentItem(item)
            window.explorer.tree.scrollToItem(item)
        window.mode_panel.arrows.setChecked(True)
        window.pick_atom(1)
        window.resizeDocks([window.analysis_dock], [265], Qt.Orientation.Vertical)
        app.processEvents()
        scene.window.Render()
        if not app.primaryScreen().grabWindow(window.winId()).save(str(args.captura)):
            raise OSError("não foi possível gravar a captura")
    print(
        json.dumps(
            {
                "version": version("lqcviw"),
                "python_source": lqcviw.__file__,
                "source": args.calculo.name,
                "atoms": len(window.calculation.atom_ids),
                "reference_frame": window.frame + 1,
                "mode": args.modo,
                "frame_count": len(frames),
                "fps": round((len(frames) - 1) / (frames[-1] - frames[0]), 2),
                "frame_ms_p50": round(float(np.median(np.diff(frames))) * 1000, 2),
                "frame_ms_p95": round(float(np.percentile(np.diff(frames), 95)) * 1000, 2),
                "interval_ms": window.mode_timer.interval(),
            }
        )
    )
    window.close()


if __name__ == "__main__":
    main()
