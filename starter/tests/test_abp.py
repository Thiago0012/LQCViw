"""Quantitative ABP evidence and multi-frame chemistry in the shipped desktop."""
import csv
from pathlib import Path

import numpy as np
import pytest

from lqcviw.io.registry import load
from lqcviw.model.abp import PAIR_EVIDENCE, adaptive_pairs, geometric_score, perceive


def test_calibrated_score_margins_and_unsampled_class():
    a, b, _, _ = PAIR_EVIDENCE[(6, 6)]
    distances = np.array([a, (a+b)/2, b])
    np.testing.assert_allclose(geometric_score(distances, a, b), [.9, .5, .1])
    for d in distances:
        graph = adaptive_pairs([6, 6], [[0,0,0], [0,0,d]])
        np.testing.assert_allclose(graph.scores, [geometric_score(d,a,b)])
    metal = adaptive_pairs([42, 8], [[0,0,0],[0,0,1.7]], include_prior=True)
    assert metal.accepted.tolist() == [True] and np.isnan(metal.scores[0])


def test_xtb_wbo_crosschecks_native_file_and_falls_back_on_bad_table(corpus, tmp_path):
    src = corpus / "XTB/basicXTB6.6.1/dvb_opt/dvb_opt.out"
    calc = load(src)
    record = calc.metadata["xtb_wbo_frames"][0]
    ref = {(int(a)-1,int(b)-1): val for a,b,val in np.loadtxt(src.parent/"wbo")}
    assert len(record["pairs"]) == 20
    for a,b,val in record["pairs"]:
        assert val == pytest.approx(ref[a,b], abs=.00051)
    assert perceive(calc, 0).method == "wbo"
    broken = tmp_path/"broken.out"
    text = src.read_text().replace("6 C    1.363", "6 N    1.363", 1)
    broken.write_text(text)
    other = load(broken)
    assert "xtb_wbo_frames" not in other.metadata
    assert "incompleta" in other.metadata["bond_table_issue"]
    assert perceive(other, 0).method == "geometry"


def test_equivalent_periodic_images_and_effective_coordination():
    from ase.build import bulk
    from lqcviw.analysis.crystals import periodic_shell
    from lqcviw.model.records import Calculation

    for structure, sym, constant, count in (("rocksalt", "NaCl", 5.64, 6), ("zincblende", "SiC", 4.348, 4),
                                            ("fcc", "Cu", 3.61, 12)):
        atoms = bulk(sym, structure, a=constant)
        coords, cell = atoms.positions.copy(), atoms.cell.array
        first_shell = constant * {"rocksalt":.5, "zincblende":np.sqrt(3)/4, "fcc":1/np.sqrt(2)}[structure]
        for offset in (0, 2):
            coords[-1] += offset * cell[0]
            calc = Calculation("cell", "periodic", atoms.numbers, [coords],
                               metadata={"pbc":[True]*3, "cell_angstrom":cell.tolist()})
            shell = periodic_shell(calc, 0, 0, first_shell*1.15)
            assert shell["econ"] == pytest.approx(count)
            assert len(shell["neighbors"]) == count
            for j, shift, dist, weight in shell["neighbors"]:
                assert np.linalg.norm(coords[j]+np.array(shift)@cell-coords[0]) == pytest.approx(dist)
                assert dist == pytest.approx(first_shell) and weight == pytest.approx(1)


def test_dynamic_and_periodic_workspaces(corpus, tmp_path, desktop_settings, monkeypatch):
    import os
    if not os.environ.get("DISPLAY"):
        pytest.skip("requer a janela Qt/VTK")
    from time import monotonic
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QInputDialog
    from lqcviw.gui import Window
    from vtkmodules.util.numpy_support import vtk_to_numpy

    app = QApplication.instance() or QApplication([])
    window = Window()
    def wait():
        end = monotonic()+15
        while window.jobs and monotonic() < end:
            QTest.qWait(15)
        assert not window.jobs, window.statusBar().currentMessage()

    window.show()
    try:
        source = tmp_path / "caminho.xyz"
        source.write_text("".join(f"2\nquadro\nC 0 0 0\nC {d} 0 0\n" for d in (1.6,1.8,2.0)))
        window.show_file(source)
        wait()
        window.transition_action.trigger()
        wait()
        def alpha():
            actor = window.viewer.scene.transition_actor
            return int(vtk_to_numpy(actor.GetMapper().GetInput().GetCellData().GetScalars())[0,3])
        outer = alpha()
        window.go_frame(0)
        wait()
        assert alpha() > outer
        window.selected = [1,2]
        window.show_reaction()
        reaction = window.results.currentWidget()
        reaction.add_measure()
        curve = next(values for key, (_,values) in reaction.series.items() if key.startswith("C geom."))
        assert curve[0] > curve[1] > curve[2]
        window.show_file(corpus/"XTB/basicXTB6.6.1/dvb_opt/dvb_opt.out")
        wait()
        window.show_bonds()
        assert window.bond_panel.sources.currentData() == "wbo"
        window.bond_panel.export_to(tmp_path/"wbo.csv")
        with (tmp_path/"wbo.csv").open() as f:
            assert all("xTB" in r["origem"] for r in csv.DictReader(f))
        poscar = tmp_path/"POSCAR"
        poscar.write_text("NaCl primitive\n1\n0 2.82 2.82\n2.82 0 2.82\n2.82 2.82 0\nNa Cl\n1 1\nDirect\n0 0 0\n0.5 0.5 0.5\n")
        window.show_file(poscar)
        wait()
        window.pick_atom(1)
        window.show_crystal()
        monkeypatch.setattr(QInputDialog, "getDouble", lambda *_: (3.2, True))
        window.crystal_panel.shell()
        wait()
        assert len(window.shell_panel.record["neighbors"]) == 6
        assert window.shell_panel.actor.GetMapper().GetInput().GetNumberOfLines() >= 6
        window.shell_panel.export_to(tmp_path/"shell.csv")
        with (tmp_path/"shell.csv").open() as f:
            assert len(list(csv.DictReader(f))) == 6
    finally:
        window.close()
        app.processEvents()
