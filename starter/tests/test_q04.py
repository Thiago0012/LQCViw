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
