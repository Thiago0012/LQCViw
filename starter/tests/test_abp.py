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
        window.hysteresis_width = .12
        window.change_transition(True)
        wait()
        assert (0,1) in window.active_pairs
        window.go_frame(1)
        wait()
        assert (0,1) in window.active_pairs
        window.go_frame(2)
        wait()
        assert (0,1) not in window.active_pairs
        window.go_frame(1)
        wait()
        assert (0,1) not in window.active_pairs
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
        assert window.viewer.scene.periodic_neighbors_actor.GetMapper().GetInput().GetNumberOfLines() == 12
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


def test_electronic_indices_from_closed_shell_molden(tmp_path, corpus, desktop_settings, monkeypatch):
    from pyscf import gto, scf
    from pyscf.tools import molden
    from lqcviw.model.records import Calculation
    from lqcviw.analysis.populations import molden_bond_indices

    mol = gto.M(atom="H 0 0 0; H 0 0 0.74", basis="sto-3g", verbose=0)
    mf = scf.RHF(mol).run()
    source = tmp_path / "h2.molden"
    molden.from_scf(mf, str(source))
    calc = Calculation("h2", "XYZ", [1,1], [mol.atom_coords(unit="Angstrom")])
    result = molden_bond_indices(source, calc, 0)
    assert result["trace_PS"] == pytest.approx(2)
    for key in ("mayer_matrix", "wiberg_lowdin"):
        assert result[key][0][2] == pytest.approx(1, abs=1e-9)
    overlap = mol.intor_symmetric("int1e_ovlp")[0,1]
    assert result["overlap_population"][0][2] == pytest.approx(2*overlap/(1+overlap), abs=1e-9)
    offset = Calculation("shift", "XYZ", [1,1], calc.coords_angstrom + .01)
    with pytest.raises(ValueError, match="geometria"):
        molden_bond_indices(source, offset, 0)

    import os
    if not os.environ.get("DISPLAY"):
        return
    from PySide6.QtWidgets import QApplication, QFileDialog
    from PySide6.QtTest import QTest
    from time import monotonic
    from lqcviw.gui import Window
    app = QApplication.instance() or QApplication([])
    window = Window()
    def wait():
        end = monotonic()+15
        while window.jobs and monotonic() < end:
            QTest.qWait(15)
        assert not window.jobs, window.statusBar().currentMessage()

    window.show()
    try:
        file = corpus.parent / "test/io/data/molden5.7_water_mp2.molden"
        water, *_ = molden.load(str(file), verbose=0)
        xyz = tmp_path / "water.xyz"
        xyz.write_text("3\nMolden\n" + "".join(f"{water.atom_pure_symbol(i)} {x} {y} {z}\n"
                       for i,(x,y,z) in enumerate(water.atom_coords(unit="Angstrom"))))
        window.show_file(xyz)
        wait()
        assert window.calculation is not None, window.statusBar().currentMessage()
        monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_: (str(file), ""))
        window.molden_indices()
        wait()
        panel = window.bond_panel
        assert panel.populations["trace_PS"] == pytest.approx(10, abs=1e-4)
        assert panel.sources.currentData() == "mayer_matrix"
        panel.sources.setCurrentIndex(panel.sources.findData("wiberg_lowdin"))
        panel.export_to(tmp_path/"lowdin.csv")
        with (tmp_path/"lowdin.csv").open() as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 3 and all(file.name in row["origem"] for row in rows)
        assert panel.model.values(0)[3] > panel.model.values(2)[3]
    finally:
        window.close()
        app.processEvents()


def test_default_connectivity_api_and_electronic_scene(tmp_path, corpus, desktop_settings):
    """Deliberately omit one listed pair in a derived fixture to distinguish the two VTK graphs."""
    from lqcviw.model.connectivity import infer_bonds, infer_legacy_bonds
    z, xyz = [6,6], [[0,0,0], [1.82,0,0]]
    assert len(infer_bonds(z, xyz)) == 0 and len(infer_legacy_bonds(z, xyz)) == 1

    from PySide6.QtWidgets import QApplication
    from PySide6.QtTest import QTest
    from time import monotonic
    from lqcviw.gui import Window
    app = QApplication.instance() or QApplication([])
    w = Window()
    source = corpus/"ORCA/basicORCA5.0/water_mp2.out"
    variant = tmp_path/"table.out"
    variant.write_text(source.read_text().replace(" B(  0-O ,  2-H ) :   0.9549", ""))
    w.show()
    try:
        w.show_file(variant)
        def wait():
            deadline = monotonic()+15
            while w.jobs and monotonic() < deadline:
                QTest.qWait(10)
            assert not w.jobs
        wait()
        assert w.perception.method == "mayer"
        assert w.viewer.scene.molecule.GetNumberOfBonds() == 1
        assert w.viewer.scene.candidate_actor.GetMapper().GetInput().GetNumberOfLines() > 0
        w.show_bonds()
        panel = w.bond_panel
        panel.apply_limits({(1,8):(.3,.4)})
        wait()
        assert w.perception.method == "mayer"
        assert w.viewer.scene.molecule.GetNumberOfBonds() == 1
        assert not w.perception.unreported_candidates
        panel.apply_limits({})
        wait()
        panel.sources.setCurrentIndex(panel.sources.findData("candidatos"))
        assert panel.model.rowCount() == 1 and panel.model.values(0)[3] is None
        panel.export_to(tmp_path/"unreported.csv")
        assert "sem índice eletrônico" in (tmp_path/"unreported.csv").read_text()
        w.bond_panel.change_method(w.bond_panel.method.findData("geometry"))
        wait()
        assert w.viewer.scene.molecule.GetNumberOfBonds() == 2
    finally:
        w.close()
        app.processEvents()


def test_directional_contacts_and_formal_charge_overrides(tmp_path, desktop_settings):
    from lqcviw.analysis.interactions import geometric_contacts
    z = [6,35,8,8,6,16,6,8]
    xyz = [[0,0,0],[1.9,0,0],[4.9,0,0],[1.9,3.0,0],
           [10,0,0],[11.8,0,0],[11.8,1.8,0],[14.8,0,0]]
    result = geometric_contacts(z, xyz, [(0,1),(4,5),(5,6)])
    assert result["halogen"] == [(1,2)] and result["chalcogen"] == [(5,7)]
    assert result["salt"] == []
    from PySide6.QtWidgets import QApplication
    from PySide6.QtTest import QTest
    from time import monotonic
    from lqcviw.gui import Window
    mol = tmp_path/"ion-pair.mol"
    mol.write_text("pair\nLQCViw\n\n  2  0  0  0  0  0            999 V2000\n"
        "    0.0000    0.0000    0.0000 N   0  5\n"
        "    3.0000    0.0000    0.0000 O   0  3\n"
        "M  CHG  2   1   1   2  -1\nM  END\n")
    app = QApplication.instance() or QApplication([])
    w = Window()
    def wait():
        deadline = monotonic()+15
        while w.jobs and monotonic() < deadline:
            QTest.qWait(10)
        assert not w.jobs
    try:
        w.show()
        w.show_file(mol)
        wait()
        assert w.calculation.metadata["formal_charges_e"] == [1,-1]
        w.contacts_action.trigger()
        wait()
        assert w.contacts["salt"] == [(0,1)]
        w.show_bonds()
        p = w.bond_panel
        p.sources.setCurrentIndex(p.sources.findData("salt"))
        assert p.model.rowCount() == 1 and p.model.values(0)[2] == 3
        p.export_to(tmp_path/"salt.csv")
        assert "triagem geométrica" in (tmp_path/"salt.csv").read_text()
    finally:
        w.close()
        app.processEvents()


def test_public_stacked_benzene_and_face_ions(tmp_path, desktop_settings):
    from ase.collections import s22
    from rdkit import Chem
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from time import monotonic
    from lqcviw.gui import Window
    from lqcviw.analysis.interactions import geometric_contacts
    atoms = s22["Benzene_dimer_parallel_displaced"]
    carbons = np.flatnonzero(atoms.numbers == 6)
    xyz = atoms.positions[carbons]
    # Use the known cyclic benzene graph for each monomer; ASE stores Cartesian coordinates.
    graph = Chem.RWMol()
    for _ in xyz:
        graph.AddAtom(Chem.Atom(6))
    edges = []
    for start in (0,6):
        for i in range(start,start+6):
            for j in range(i+1,start+6):
                if np.linalg.norm(xyz[i]-xyz[j]) < 1.6:
                    graph.AddBond(i,j,Chem.BondType.AROMATIC)
                    edges.append((i,j,4))
    assert len(edges) == 12
    conf = Chem.Conformer(12)
    for i, pt in enumerate(xyz):
        conf.SetAtomPosition(i, tuple(pt))
    graph.AddConformer(conf)
    file = tmp_path/"s22.mol"
    file.write_text(Chem.MolToMolBlock(graph,kekulize=False))
    app = QApplication.instance() or QApplication([])
    w = Window()
    def wait():
        end=monotonic()+15
        while w.jobs and monotonic()<end:
            QTest.qWait(10)
        assert not w.jobs
    try:
        w.show()
        w.show_file(file)
        wait()
        w.contacts_action.trigger()
        wait()
        assert w.viewer.scene.aromatic_actor.GetMapper().GetInput().GetNumberOfLines() > 12
        assert len(w.contacts["stack"]) == 1
        w.show_bonds()
        p = w.bond_panel
        p.sources.setCurrentIndex(p.sources.findData("stack"))
        p.pick(p.model.index(0,0))
        assert p.preview_actor.GetMapper().GetInput().GetNumberOfLines() > 0
        p.export_to(tmp_path/"stack.csv")
        assert "π(" in (tmp_path/"stack.csv").read_text()
    finally:
        w.close()
        app.processEvents()
    ring = xyz[:6]
    center = ring.mean(axis=0)
    normal = np.linalg.svd(ring-center)[2][-1]
    sites = np.vstack((ring, center+3*normal, center-3*normal))
    hit = geometric_contacts([6]*6+[11,17], sites, edges[:6], formal_charges=[0]*6+[1,-1], mdl_aromatic=True)
    assert len(hit["cation_pi"]) == len(hit["anion_pi"]) == 1


def test_ccd_reference_is_preserved_and_distance_benchmark_is_reproducible():
    from collections import Counter
    from lqcviw.model.abp import pair_report
    base = Path(__file__).resolve().parents[2] / "benchmarks/data/ccd"
    for names, expected in ((("HEM","HEC","B12","CNC","FES","SF4"), (561,8,5)),
                            (("ATP","NAD","FAD","GSH","SAM","PLP"), (328,0,0))):
        totals = Counter()
        for name in names:
            calc = load(base / f"{name}_ideal.sdf")
            reference = {tuple(sorted((a,b))) for a,b,_ in calc.bonds}
            assert pair_report(calc, 0)["method"] == "explicit"
            assert len(perceive(calc,0).pairs) == len(reference)
            inferred = set(map(tuple,adaptive_pairs(calc.atomic_numbers,calc.coords_angstrom[0],
                                                    include_prior=True).connected()))
            totals.update(tp=len(reference & inferred), fp=len(inferred-reference), fn=len(reference-inferred))
        assert (totals["tp"],totals["fp"],totals["fn"]) == expected


def test_inorganic_bridge_in_default_scene_and_export(tmp_path, desktop_settings):
    from pathlib import Path
    from time import monotonic
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from lqcviw.gui import Window
    from lqcviw.io.registry import load
    from lqcviw.io.input_writer import write_xyz
    from lqcviw.model.abp import perceive, pair_report

    source = Path(__file__).parents[2] / "benchmarks/data/ccd/external/OEX_ideal.sdf"
    explicit = load(source)
    assert perceive(explicit, 0).method == "explicit"
    xyz = tmp_path / "apenas-coordenadas.xyz"
    write_xyz(xyz, explicit, 0)
    app = QApplication.instance() or QApplication([])
    window = Window()
    window.show()
    try:
        window.show_file(xyz)
        deadline = monotonic() + 15
        while window.jobs and monotonic() < deadline:
            QTest.qWait(15)
        decision = window.perception
        assert decision.shared_ligands and window.viewer.scene.candidate_actor is not None
        reference = {tuple(sorted(row[:2])) for row in explicit.bonds}
        raw = set(map(tuple, perceive(window.calculation, 0, mode="geometry").pairs))
        rendered = set(map(tuple, decision.pairs))
        assert raw - rendered == {(a,b) for a,b,_ in decision.shared_ligands}
        assert not ((raw - rendered) & reference)
        report = pair_report(window.calculation, 0)
        assert all(row["direct_bond"] is None and row["possible_bridge_ids"] for row in report["metal_contacts"])
        window.show_bonds()
        panel = window.bond_panel
        panel.sources.setCurrentIndex(panel.sources.findData("pontes"))
        panel.pick(panel.model.index(0, 0))
        assert "ponte" in panel.note.text() and len(window.selected) == 2
        csv = tmp_path / "centros.csv"
        panel.export_to(csv)
        assert "ligantes em ponte" in csv.read_text()
        window.bridge_button.click()
        assert panel.model.kind == "vias" and len(window.selected) == 3
        path_csv = tmp_path / "vias.csv"
        panel.export_to(path_csv)
        from csv import DictReader
        with path_csv.open() as file:
            row = next(DictReader(file))
        a,x,b = (int(row[key])-1 for key in ("centro_A","sitio_X","centro_B"))
        coords = window.calculation.coords_angstrom[0]
        assert float(row["AX_Angstrom"]) == pytest.approx(np.linalg.norm(coords[a]-coords[x]))
        assert float(row["XB_Angstrom"]) == pytest.approx(np.linalg.norm(coords[b]-coords[x]))
        assert 0 < float(row["AXB_graus"]) <= 180
    finally:
        window.close()
        app.processEvents()


def test_polar_bridges_are_paths_even_for_separated_centers():
    from lqcviw.model.abp import bridged_centers, polar_paths
    # Topological controls independent of the distance cutoff. Atomic numbers are in X–D–X order.
    open_path = np.array([(0,1),(1,2)])
    triangle = np.array([(0,1),(0,2),(1,2)])
    for center, donor in ((13,8),(11,8),(14,8),(26,8),(78,17)):
        numbers = np.array([center,donor,center])
        assert polar_paths(numbers,open_path) == ((0,2,(1,)),)
        direct, ambiguous = bridged_centers(numbers,triangle)
        assert direct.tolist() == open_path.tolist()
        assert ambiguous == ((0,2,(1,)),)
        preserved, _ = bridged_centers(numbers,triangle,{(center,center):(0,4)})
        assert len(preserved) == 3
    assert not polar_paths([6,8,6], triangle)  # Epoxide: retain the carbon ring.
    assert not polar_paths([118,8,118], triangle)  # Missing atomic electronegativities.
