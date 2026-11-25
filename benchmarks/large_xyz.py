"""Measure Qt heartbeat during load and cancellation with a real, generated multi-XYZ.

Run on Linux with X11 (or Xvfb). Input sizes use decimal MB. Fixture generation is
outside the timed region. Anonymous input storage avoids persisting gigabyte files.
"""
import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

import numpy as np
from PySide6.QtCore import QThread, QTimer
from PySide6.QtWidgets import QApplication
from lqcviw.gui import Window


def measure(size_mb, cancel):
    atoms = 1000
    # 1000 carbons on a cubic lattice. Decimal formatting is representative of XYZ output.
    rows = [f"C {i % 10 * 1.5:.9f} {(i // 10) % 10 * 1.5:.9f} {i // 100 * 1.5:.9f}\n" for i in range(atoms)]
    frame = (f"{atoms}\nBenchmark\n" + "".join(rows)).encode("ascii")
    frames = (size_mb * 1_000_000 + len(frame) - 1) // len(frame)
    with os.fdopen(os.memfd_create("lqcviw-xyz"), "wb") as source, TemporaryDirectory() as tmp:
        for _ in range(frames):
            source.write(frame)
        source.flush()
        path = Path(tmp) / "trajectory.xyz"
        path.symlink_to(f"/proc/{os.getpid()}/fd/{source.fileno()}")
        app = QApplication.instance() or QApplication([])
        view = Window()
        view.show()
        app.processEvents()
        start = monotonic()
        beats = [start]
        cancel_at = None
        timer = QTimer()
        timer.setInterval(30)
        timer.timeout.connect(lambda: beats.append(monotonic()))
        timer.start()
        view.show_file(path)
        while view.jobs:
            app.processEvents()
            now = monotonic()
            if cancel and cancel_at is None and view.progress.value() >= 1:
                cancel_at = now
                view.cancel_job()
            if now - start > 300:
                view.cancel_job()
                raise TimeoutError("large XYZ benchmark timed out")
            QThread.msleep(3)
        end = monotonic()
        timer.stop()
        try:
            if cancel:
                assert view.calculation is None and "cancelada" in view.statusBar().currentMessage()
            else:
                assert view.calculation.coords_angstrom.shape == (frames, atoms, 3)
                assert isinstance(view.calculation.coords_angstrom, np.memmap)
            assert len(beats) >= 3
            gaps = np.diff([*beats, end]) * 1000
            print(json.dumps({"bytes": frames * len(frame), "frames": frames, "atoms_per_frame": atoms,
                              "operation": "cancel" if cancel else "load", "seconds": round(end-start, 4),
                              "heartbeat_p95_ms": round(float(np.percentile(gaps, 95)), 2),
                              "heartbeat_max_ms": round(float(max(gaps)), 2),
                              "cancel_ack_ms": round((end-cancel_at)*1000, 2) if cancel_at else None}))
        finally:
            view.close()
            app.processEvents()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("size_mb", type=int, choices=(100, 1000))
    parser.add_argument("--cancel", action="store_true")
    args = parser.parse_args()
    measure(args.size_mb, args.cancel)
