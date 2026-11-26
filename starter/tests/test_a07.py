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


def test_hessian_project_roundtrip(tmp_path):
    from lqcviw.project.store import save_project, read_project
    source = tmp_path / "calculation.fchk"
    source.touch()
    project = tmp_path / "session.json"
    save_project(project, source, 0, hessian_masses=[16., 2., 2.])
    assert read_project(project, include_reader=True) == (source, 0, {"source_job": None, "hessian_masses": [16., 2., 2.]})
