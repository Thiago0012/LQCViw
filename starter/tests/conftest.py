from pathlib import Path

import pytest

from lqcviw.core import load


@pytest.fixture
def water():
    return load(Path(__file__).parents[1] / "examples/water.xyz")


@pytest.fixture
def corpus():
    folder = Path(__file__).parents[2] / "vendor/cclib/data"
    assert folder.is_dir(), "Inicialize o submódulo cclib antes da suíte completa."
    return folder


@pytest.fixture
def desktop_settings(tmp_path, monkeypatch):
    """Exercise the shipped defaults independently of previous users or test runs."""
    from PySide6.QtCore import QSettings
    from lqcviw.ui import main_window

    path = str(tmp_path / "desktop.ini")
    monkeypatch.setattr(main_window, "QSettings", lambda *_: QSettings(path, QSettings.Format.IniFormat))
