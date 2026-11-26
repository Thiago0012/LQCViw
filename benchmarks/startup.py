"""Benchmark a new Qt process and a 100-atom XYZ without resetting the OS page cache."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic


def sample(path, started):
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication
    from lqcviw.gui import Window

    app = QApplication([])
    window = Window()
    window.show()
    app.processEvents()
    visible = monotonic()
    status = Path("/proc/self/status").read_text().splitlines()
    rss_kib = int(next(line for line in status if line.startswith("VmRSS:")).split()[1])
    window.show_file(path)
    timer = QTimer()

    def check():
        if not window.jobs:
            timer.stop()
            if window.calculation is None:
                app.exit(1)
                return
            print(json.dumps({"startup_ms": 1000 * (visible - started),
                              "open_ms": 1000 * (monotonic() - visible), "idle_rss_mib": rss_kib / 1024}))
            window.close()
            app.quit()

    timer.timeout.connect(check)
    timer.start(5)
    sys.exit(app.exec())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--worker", nargs=2, metavar=("FILE", "START"))
    args = parser.parse_args()
    if args.worker:
        sample(args.worker[0], float(args.worker[1]))
    import numpy as np

    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "hundred.xyz"
        path.write_text("100\nSynthetic carbon grid\n" + "".join(
            f"C {i % 10 * 1.5} {i // 10 * 1.5} 0\n" for i in range(100)))
        records = []
        for _ in range(10):
            raw = subprocess.check_output([sys.executable, __file__, "--worker", str(path), str(monotonic())],
                                          text=True, timeout=30)
            records.append(json.loads(raw))
    for key in records[0]:
        print(key, "p50/p95", np.percentile([r[key] for r in records], [50, 95]).round(2).tolist())


if __name__ == "__main__":
    main()
