import os

import numpy as np
import pytest

from lqcviw.analysis.reaction import cartesian_path


def test_path_preserves_direction_order():
    coordinates = np.zeros((3, 1, 3))
    coordinates[:, 0, 0] = [0, 2, -1]
    np.testing.assert_array_equal(cartesian_path(coordinates), [0, 2, 5])


def test_gaussian_scan_profile(corpus):
    from cclib.parser.utils import convertor
    from lqcviw.io.registry import load

    calc = load(corpus / "Gaussian/basicGaussian09/dvb_scan.log")
    profile = calc.properties["scanenergies"]
    assert profile["unit"] == "eV"
    energies = convertor(np.array(profile["value"]), "eV", "hartree")
    assert len(energies) == 13
    np.testing.assert_allclose(
        energies[[0, -1]], [-382.30827, -382.30826], atol=1e-6, rtol=0
    )
    assert len(calc.properties["scanparm"]["value"][0]) == len(energies)


def test_scan_links_converged_geometries_only(corpus):
    from lqcviw.io.registry import load
    from cclib.parser import ccData

    c = load(corpus / "Gaussian/basicGaussian09/dvb_scan.log")
    frames = c.metadata["scan_frames"]
    assert len(frames) == 13 and len(c.coords_angstrom) == 61
    assert frames[:3] == [0, 5, 10] and frames[-1] == 60
    assert all(c.properties["optstatus"]["value"][i] & ccData.OPT_DONE for i in frames)


def test_ase_neb_band_and_barrier_from_stored_energies(tmp_path):
    from ase import Atoms
    from ase.calculators.emt import EMT
    from ase.io.trajectory import Trajectory
    from ase.mep import NEBTools
    from lqcviw.core import load
    from lqcviw.project.store import save_project, read_project
    import pytest

    path = tmp_path / "band.traj"
    images = []
    with Trajectory(str(path), "w") as out:
        for r in (2.35, 1.95, 2.6):
            atoms = Atoms("Cu2", positions=[[0, 0, 0], [r, 0, 0]])
            atoms.calc = EMT()
            atoms.get_potential_energy()
            atoms.get_forces()
            images.append(atoms)
            out.write(atoms)
    calc = load(path, neb_images=3)
    measured, _ = NEBTools(images).get_barrier(fit=False)
    assert calc.properties["neb_barrier"]["value"] == pytest.approx(measured)
    assert (
        len(calc.coords_angstrom) == 3
        and calc.properties["nebenergies"]["unit"] == "eV"
    )
    with pytest.raises(ValueError, match="incompleta"):
        load(path, neb_images=4)
    save_project(tmp_path / "neb.json", path, 1, neb_images=3)
    _, frame, reader = read_project(tmp_path / "neb.json", include_reader=True)
    assert frame == 1 and load(path, **reader).metadata["neb_images"] == 3


def test_gaussian_irc_corrector_retains_its_geometry():
    from pathlib import Path
    from types import SimpleNamespace

    from lqcviw.io.reaction_paths import read_steps

    path = Path(__file__).with_name("data") / "arc/gaussian_irc_corrector.txt"
    lines = path.read_text().splitlines()
    orientations = [
        i for i, line in enumerate(lines) if line.strip() == "Input orientation:"
    ]
    data = SimpleNamespace(
        atomnos=[8, 6, 6, 8, 8, 1, 1, 1],
        atomcoords=np.array(
            [np.loadtxt(lines[i + 5 : i + 13], usecols=(3, 4, 5)) for i in orientations]
        ),
    )
    steps, coords = read_steps(path, data, orca=False, standard=False)
    assert len(coords) == 3 and steps[0]["irc"]["point"] == 0
    assert "irc" not in steps[1]
    assert steps[2]["irc"] == {
        "point": 1,
        "path": 1,
        "direction": "forward",
        "coordinate_printed": 0.07236,
    }
    np.testing.assert_allclose(coords[2, 5], [0.169548, 0.824357, -0.718189], atol=1e-6)
    assert steps[2]["irc_energy_Eh"] == -303.578211
    assert "Corrected End Point Energy" in steps[2]["irc_energy_origin"]


@pytest.mark.skipif(
    not os.environ.get("DISPLAY"), reason="requer uma janela Qt/VTK real"
)
def test_orca_neb_profile_and_tree(tmp_path, desktop_settings):
    from pathlib import Path
    from time import monotonic

    import pytest
    from PySide6.QtWidgets import QApplication
    from PySide6.QtTest import QTest

    from lqcviw.gui import Window

    path = tmp_path / "neb.out"
    path.write_bytes(
        (Path(__file__).with_name("data") / "arc/orca_neb_summary.txt").read_bytes()
    )
    app = QApplication.instance() or QApplication([])
    window = Window()
    window.show()
    try:
        window.show_file(path)
        end = monotonic() + 10
        while window.jobs and monotonic() < end:
            QTest.qWait(15)
        assert not window.jobs and window.calculation is not None, (
            window.statusBar().currentMessage()
        )
        calc = window.calculation
        assert calc.properties["neb_barrier"]["value"] == pytest.approx(64.86)
        assert calc.properties["neb_reverse_barrier"]["value"] == pytest.approx(59.66)
        assert calc.properties["neb_ts_relative"]["value"] == pytest.approx(63.72)
        document = window.explorer.groups["ORCA"].child(0)
        node = next(
            document.child(i)
            for i in range(document.childCount())
            if document.child(i).text(0) == "Perfil NEB · ORCA"
        )
        assert node.childCount() == 18 and "sem geometria" in node.child(5).text(0)
        window.explorer.open_item(node.child(6), 0)
        end = monotonic() + 10
        while window.jobs and monotonic() < end:
            QTest.qWait(15)
        assert not window.jobs
        assert window.frame == 1
        plot = window.results.currentWidget()
        assert plot.points[6] == (6, 64.86, 1)
        assert calc.metadata["orca_neb_profile"][6][
            "distance_angstrom"
        ] == pytest.approx(1.849)
        window.explorer.open_item(node.child(5), 0)
        assert (
            window.frame == 1
            and "geometria indisponível" in window.results.currentWidget().note.text()
        )
        window.explorer.open_item(node.child(17), 0)
        row = window.results.currentWidget().table.currentItem()
        assert row.text(1) == "63.72" and row.text(2) == "kcal/mol"
    finally:
        window.close()
        app.processEvents()


def _orca_irc_fixture(path):
    path.write_text("""CARTESIAN COORDINATES (ANGSTROEM)
---------------------------------
H 0.0 0.0 0.0
H 0.8 0.0 0.0

FINAL SINGLE POINT ENERGY -1.000000
Intrinsic Reaction Coordinate Calculation
Storing full IRC trajectory in .... demo_IRC_Full_trj.xyz
Storing forward trajectory in .... demo_IRC_F_trj.xyz
Storing backward trajectory in .... demo_IRC_B_trj.xyz
* FORWARD IRC *
Iteration E(Eh) dE(kcal/mol) max(|G|) RMS(G) B(H 0,H 1)
0 -1.010000 -6.275095 0.003 0.001 0.85
*** THE IRC HAS CONVERGED ***
* BACKWARD IRC *
Iteration E(Eh) dE(kcal/mol) max(|G|) RMS(G) B(H 0,H 1)
0 -1.020000 -12.550189 0.003 0.001 0.75
1 -1.030000 -18.825284 0.002 0.001 0.70
*** THE IRC HAS CONVERGED ***
IRC PATH SUMMARY
Step E(Eh) dE(kcal/mol) max(|G|) RMS(G) B(H 0,H 1)
1 -1.030000 -18.825284 0.002 0.001 0.70
2 -1.020000 -12.550189 0.003 0.001 0.75
3 -1.000000 0.000000 0.001 0.000 0.80 <= TS
4 -1.010000 -6.275095 0.003 0.001 0.85
---------------------------------
""")
    return np.array([[[0., 0., 0.], [0.8, 0., 0.]]])


def _write_orca_xyz(path, energies, distances, job="demo"):
    path.write_text("".join(
        f"2\nCoordinates from ORCA-job {job} E {e:.10f}\nH 0 0 0\nH {d} 0 0\n"
        for e, d in zip(energies, distances)
    ))


def test_orca_irc_preserves_summary_and_verifies_full_or_separate_trajectories(tmp_path):
    from lqcviw.io.orca_irc import read_orca_irc

    path = tmp_path / "test.out"
    base = _orca_irc_fixture(path)
    nums = np.array([1, 1])
    info, frames = read_orca_irc(path, nums, base)
    assert info["ts"] == 2
    assert info["convergence"] == {"forward": "convergido", "backward": "convergido"}
    assert info["monitors"] == [{"label": "B(H 0,H 1)", "unit": "Å"}]
    assert [p["frame"] for p in info["points"]] == [None, None, 0, None]
    assert [p.get("direction") for p in info["points"]] == ["backward", "backward", None, "forward"]
    assert info["points"][0]["max_gradient"] == 0.002
    assert info["points"][0]["relative_kcal_mol"] == -18.825284
    full = tmp_path / "demo_IRC_Full_trj.xyz"
    _write_orca_xyz(full, [-1.09, -1.02, -1, -1.01], [.7, .75, .8, .85])
    info, frames = read_orca_irc(path, nums, base)
    assert len(frames) == 1 and any("sem vínculo" in note for note in info["notes"])
    _write_orca_xyz(full, [-1.03, -1.02, -1, -1.01], [.7, .75, .9, .85])
    info, frames = read_orca_irc(path, nums, base)
    assert len(frames) == 1 and any("geometria conflita" in note for note in info["notes"])
    _write_orca_xyz(full, [-1.03, -1.02, -1, -1.01], [.7, .75, .8, .85])
    info, frames = read_orca_irc(path, nums, base)
    assert [p["frame"] for p in info["points"]] == [1, 2, 0, 3]
    np.testing.assert_allclose(frames[:, 1, 0], [0.8, 0.7, 0.75, 0.85])
    full.unlink()
    _write_orca_xyz(tmp_path / "demo_IRC_F_trj.xyz", [-1.01, -1], [.85, .8])
    _write_orca_xyz(tmp_path / "demo_IRC_B_trj.xyz", [-1.02, -1.03], [.75, .7])
    info, frames = read_orca_irc(path, nums, base)
    assert [p["frame"] for p in info["points"]] == [1, 2, 0, 3]


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="requer uma janela Qt/VTK real")
def test_reaction_graph_click_and_playback_follow_verified_frames(tmp_path, desktop_settings):
    from time import monotonic

    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication

    from lqcviw.gui import Window
    from lqcviw.io.orca_irc import read_orca_irc
    from lqcviw.model.records import Calculation

    source = tmp_path / "demo.out"
    ts = _orca_irc_fixture(source)
    _write_orca_xyz(tmp_path / "demo_IRC_Full_trj.xyz", [-1.03, -1.02, -1, -1.01], [.7, .75, .8, .85])
    profile, frames = read_orca_irc(source, [1, 1], ts)
    calc = Calculation(str(source), "ORCA", [1, 1], frames,
                       metadata={"orca_irc_profile": profile, "package": "ORCA"})
    app = QApplication.instance() or QApplication([])
    window = Window()
    window.resize(1280, 800)
    window.show()

    def wait(predicate):
        end = monotonic() + 8
        while not predicate() and monotonic() < end:
            QTest.qWait(10)
        assert predicate(), window.statusBar().currentMessage()

    try:
        window.start_job(source, calculation=calc)
        wait(lambda: not window.jobs and window.calculation is calc)
        panel = window.results.currentWidget()
        assert panel.profile["ts"] == 2
        spot = panel.scatter.points()[1]
        app.processEvents()
        pos = panel.plot.mapFromScene(panel.scatter.mapToScene(spot.pos()))
        QTest.mouseClick(panel.plot.viewport(), Qt.MouseButton.LeftButton, pos=pos)
        wait(lambda: not window.jobs and window.frame == 2)
        assert panel.index == 1 and panel.marker.points()[0].pos().x() == 2
        np.testing.assert_allclose(window.viewer.scene.positions, frames[2])
        window.go_frame(3)
        wait(lambda: not window.jobs and panel.index == 3)
        panel.rate.setValue(2)
        panel.toggle_play()
        wait(lambda: not window.jobs and panel.index == 0)
        for expected, frame in enumerate([1, 2, 0, 3]):
            wait(lambda: not window.jobs and panel.index == expected)
            assert panel.marker.points()[0].pos().x() == expected + 1
            np.testing.assert_allclose(window.viewer.scene.positions, frames[frame])
        wait(lambda: not panel.timer.isActive())
        window.pick_atom(1)
        window.pick_atom(2)
        panel.add_measure()
        name = panel.observable.currentText()
        assert name == "Distância 1–2"
        np.testing.assert_allclose(panel.series[name][1], [.7, .75, .8, .85])
        panel.export_to(tmp_path / "path.csv")
        assert "Energia eletrônica absoluta (Eh)" in (tmp_path / "path.csv").read_text()
    finally:
        window.close()
        app.processEvents()


def test_join_gaussian_irc_requires_the_same_stationary_structure():
    from lqcviw.analysis.reaction import join_gaussian_irc
    from lqcviw.model.records import Calculation

    def branch(direction, ts_distance=0.8):
        coords = [[[0, 0, 0], [x, 0, 0]] for x in (ts_distance, 0.9)]
        rows = [
            {"frame": i, "irc": {"point": i, "path": 1, "direction": direction},
             "irc_energy_Eh": e}
            for i, e in enumerate((-1., -1.01))
        ]
        return Calculation(f"{direction}.log", "Gaussian", [1, 1], coords,
                           {"charge": {"value": 0}, "mult": {"value": 1}},
                           metadata={"methods": ["HF"], "basis_set": "mock",
                                     "geometry_steps": rows,
                                     "gaussian_irc": {"accepted": 1, "scf_evaluations": 2, "termination": "normal"}})

    joined = join_gaussian_irc(branch("forward"), branch("reverse"))
    profile = joined.metadata["joined_irc_profile"]
    assert profile["ts"] == 1
    assert [p["direction"] for p in profile["points"]] == ["reverse", "reverse", "forward"]
    assert profile["points"][2]["source"] == "forward.log"
    assert len(joined.coords_angstrom) == 3
    with pytest.raises(ValueError, match="mesmo TS"):
        join_gaussian_irc(branch("forward"), branch("reverse", 0.82))


def test_bond_crossings_skip_gaps():
    from lqcviw.analysis.reaction import bond_crossings

    assert bond_crossings([1.3, 0.8, None, 1.4, 1.5, 0.7, 1.2], 1.0) == [
        (1, "Aproximação abaixo do limiar"),
        (5, "Aproximação abaixo do limiar"),
        (6, "Afastamento acima do limiar"),
    ]


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="requer uma janela Qt/VTK real")
def test_comparison_opens_the_selected_mechanism_geometry(corpus, desktop_settings):
    from time import monotonic

    import pyqtgraph as pg
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication

    from lqcviw.gui import Window

    path = corpus / "Gaussian/basicGaussian09/dvb_scan.log"
    app = QApplication.instance() or QApplication([])
    window = Window()
    window.show()

    def wait():
        end = monotonic() + 15
        while window.jobs and monotonic() < end:
            QTest.qWait(12)
        assert not window.jobs, window.statusBar().currentMessage()

    try:
        window.start_job(path, mechanism_comparison=[path, path])
        wait()
        comparison = window.results.currentWidget()
        assert len(comparison.calculations) == 2
        graph = comparison.findChild(pg.PlotWidget)
        marks = next(item for item in graph.listDataItems() if isinstance(item, pg.ScatterPlotItem))
        marks.sigClicked.emit(marks, [marks.points()[2]], None)
        wait()
        panel = window.results.currentWidget()
        assert window.frame == 10 and panel.index == 2
    finally:
        window.close()
        app.processEvents()
