import shutil
from pathlib import Path

from lqcviw.project.store import read_project, save_project


def test_relative_reference_survives_move(tmp_path):
    old = tmp_path / "old"
    old.mkdir()
    shutil.copy(Path(__file__).parents[1] / "examples/water.xyz", old)
    save_project(old / "session.json", old / "water.xyz", 0)
    new = old.rename(tmp_path / "new")
    assert read_project(new / "session.json") == (new / "water.xyz", 0)
