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


def test_multi_document_project_reopens_active_and_lazy_results(tmp_path, desktop_settings, monkeypatch):
    from time import monotonic
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication, QFileDialog
    from PySide6.QtTest import QTest
    from lqcviw.gui import Window
    app=QApplication.instance() or QApplication([])
    w=Window();w.show()
    def wait():
        end=monotonic()+15
        while w.jobs and monotonic()<end: QTest.qWait(10)
        assert not w.jobs
    try:
        files=[tmp_path/'a.xyz',tmp_path/'b.xyz']
        for z,path in zip(('Al','Cl'),files):
            path.write_text(f'1\nquadro\n{z} 0 0 0\n')
            w.show_file(path);wait()
        project=tmp_path/'workspace.json'
        monkeypatch.setattr(QFileDialog,'getSaveFileName',lambda *_:(str(project),''))
        w.save_current_project()
        monkeypatch.setattr(QFileDialog,'getOpenFileName',lambda *_:(str(project),''))
        w.open_project();wait()
        assert w.calculation.atomic_numbers.tolist()==[17]
        item=next(node for key,node in w.explorer.files.items() if key[0]==str(files[0]))
        assert item.childCount()==0
        w.explorer.open_item(item,0);wait()
        assert w.calculation.atomic_numbers.tolist()==[13] and len(w.explorer.files)==2
    finally:
        w.close();app.processEvents()
