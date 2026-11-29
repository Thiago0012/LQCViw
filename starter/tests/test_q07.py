import numpy as np
import pytest

from lqcviw.io.wavefunction import read_cube
from lqcviw.render.volumes import isosurface


def test_oblique_grid_and_isosurface(tmp_path):
    file = tmp_path / "field.cube"
    file.write_text("analytic\nf=i\n0 1 2 3\n-2 2 0 0\n-2 0.5 1 0\n-2 0 0 1\n0 0 0 0 1 1 1 1\n")
    grid = read_cube(file)
    assert np.array_equal(grid.values[1], np.ones((2, 2)))
    assert isosurface(grid, 0.5).GetBounds() == pytest.approx((2, 2.5, 2, 3, 3, 4))


def test_molden_water_orbital_and_spin(tmp_path):
    from pathlib import Path
    from lqcviw.__main__ import main

    source = Path(__file__).parents[2] / "vendor/cclib/test/io/data/molden5.7_water_mp2.molden"
    out = tmp_path / "mo5.cube"
    assert main([str(source), "--molden-orbital", "5", "--grid-points", "24", "--output", str(out)]) == 0
    grid = read_cube(out)
    assert grid.values.shape == (24, 24, 24)
    assert len(grid.atoms) == 3
    # The occupied B1 orbital has opposite lobes on either side of the molecular plane.
    assert grid.values.max() == pytest.approx(-grid.values.min(), rel=1e-4)
    assert grid.values.max() > 0.4
    with pytest.raises(SystemExit):
        main(
            [
                str(source),
                "--molden-orbital",
                "5",
                "--spin",
                "beta",
                "--output",
                str(tmp_path / "invalid.cube"),
            ]
        )
    assert not (tmp_path / "invalid.cube").exists()


def test_unrestricted_molden_beta(tmp_path):
    from pathlib import Path
    from lqcviw.analysis.electronic import molden_orbital

    source = Path(__file__).parents[2] / "vendor/cclib/test/io/data/molden5.7_dvb_un_sp.molden"
    output = tmp_path / "beta.cube"
    assert molden_orbital(source, output, 1, spin="beta", points=12) == pytest.approx(1, abs=1e-5)
    assert np.ptp(read_cube(output).values) > 0.1


def test_molden_density_electron_count(tmp_path):
    from pathlib import Path
    from lqcviw.analysis.electronic import integrate_density, molden_density

    source = Path(__file__).parents[2] / "vendor/cclib/test/io/data/molden5.7_water_mp2.molden"
    output = tmp_path / "rho.cube"
    electrons, trace = molden_density(source, output, points=96)
    assert electrons == 10
    assert trace == pytest.approx(10, abs=1e-6)
    assert integrate_density(read_cube(output)) == pytest.approx(10, abs=0.02)


def test_spin_density_of_unrestricted_dvb(tmp_path):
    from pathlib import Path
    from lqcviw.analysis.electronic import molden_density, integrate_density
    from lqcviw.io.wavefunction import read_cube

    source = Path(__file__).parents[2] / "vendor/cclib/test/io/data/molden5.7_dvb_un_sp.molden"
    dest = tmp_path / "spin.cube"
    count, trace = molden_density(source, dest, 80, spin_density=True)
    grid = read_cube(dest)
    assert count == 1 and trace == pytest.approx(1, abs=1.0e-5)
    assert grid.values.min() < 0 < grid.values.max() and "Spin density" in grid.comments[0]
    assert integrate_density(grid, signed=True) == pytest.approx(1, abs=0.025)


def test_molden_mep_matches_nuclear_and_electronic_integrals(tmp_path, capsys):
    from pathlib import Path

    from pyscf.tools import molden

    from lqcviw.__main__ import main
    from lqcviw.io.wavefunction import BOHR_ANGSTROM, read_cube_calculation

    source = Path(__file__).parents[2] / "vendor/cclib/test/io/data/molden5.7_water_mp2.molden"
    dest = tmp_path / "water-mep.cube"
    with pytest.raises(SystemExit) as error:
        main([str(source), "--molden-mep", "1", "--grid-points", "16", "--output", str(dest)])
    assert error.value.code == 2 and not dest.exists()
    assert "carga informada" in capsys.readouterr().err
    assert main([str(source), "--molden-mep", "0", "--grid-points", "16", "--output", str(dest)]) == 0
    field = read_cube_calculation(dest)
    assert field.properties["scalar_quantity"]["unit"] == "Eh/e"
    cube = field.volume
    assert cube.values.shape == (16, 16, 16)
    assert cube.values.min() < 0 < cube.values.max()
    molecule, _, orbitals, occupancies, _, _ = molden.load(str(source), verbose=0)
    for index in ((0, 0, 0), (7, 7, 7), (10, 3, 11)):
        point = (cube.origin_angstrom + np.array(index) @ cube.axes_angstrom) / BOHR_ANGSTROM
        nuclear = np.sum(molecule.atom_charges() / np.linalg.norm(molecule.atom_coords() - point, axis=1))
        with molecule.with_rinv_origin(point):
            one_electron = molecule.intor("int1e_rinv")
        electronic = np.dot(occupancies, np.diag(orbitals.T @ one_electron @ orbitals))
        # The CUBE stores axes rounded to six decimals and values to five significant digits.
        assert cube.values[index] == pytest.approx(nuclear - electronic, abs=7e-5)
    with pytest.raises(SystemExit) as error:
        main([str(dest), "--nci-density", "--output", str(tmp_path / "invalid.csv")])
    assert error.value.code == 2 and "densidade eletrônica total" in capsys.readouterr().err


def test_orbital_dos_spin_selection_and_export(corpus, tmp_path, desktop_settings, monkeypatch):
    import csv
    from time import monotonic, sleep
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QFileDialog
    from lqcviw.gui import Window

    app = QApplication.instance() or QApplication([])
    window = Window()
    source = corpus / "Gaussian/basicGaussian09/dvb_un_sp.log"
    window.show()
    try:
        window.show_file(source)
        end = monotonic() + 60
        while window.jobs and monotonic() < end:
            app.processEvents()
            sleep(.01)
        assert window.calculation and not window.jobs, window.statusBar().currentMessage()
        window.show_orbitals()
        panel = window.results.currentWidget()
        panel.tabs.setCurrentIndex(1)
        panel.width.setValue(.8)
        assert len(panel.curves) == 2
        for values, levels in zip(panel.density, panel.energies):
            integral = np.sum(np.diff(panel.grid) * (values[1:] + values[:-1]) / 2)
            assert integral == pytest.approx(len(levels), abs=1e-7)
        beta = panel.energies[1]
        homo = window.calculation.properties["homos"]["value"][1]
        panel.select(1, homo)
        assert "HOMO" in panel.note.text()
        assert panel.cursor.value() == pytest.approx(beta[homo])
        assert panel.table.currentIndex().row() == len(panel.energies[0]) + homo

        target = homo+1
        energy = beta[target]
        view = panel.dos_plot.getViewBox()
        # Narrow the actual plot to the frontier so adjacent eigenvalues are screen-resolved.
        panel.dos_plot.setXRange(energy-.4, energy+.4, padding=0)
        panel.dos_plot.setYRange(0,3,padding=0)
        window.analysis_dock.resize(1000,340)
        QTest.qWait(80)
        from PySide6.QtCore import QPointF
        pixel = panel.dos_plot.mapFromScene(view.mapViewToScene(QPointF(energy, 1)))
        QTest.mouseClick(panel.dos_plot.viewport(), Qt.MouseButton.LeftButton, pos=pixel)
        assert panel.selection == (1,target)
        assert "LUMO" in panel.note.text()
        path = tmp_path / "orbital-dos.csv"
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(path),""))
        panel.export.click()
        with path.open() as stream:
            first = next(csv.DictReader(stream))
        assert first["arquivo"] == source.name
        assert first["origem"] == "cclib:moenergies" and float(first["FWHM_eV"]) == .8
        assert float(first["DOS_β_orbitais_por_eV"]) == pytest.approx(panel.density[1,0])
    finally:
        window.close()
        app.processEvents()


def test_potential_interpolation_on_displaced_skew_grids():
    from dataclasses import replace
    from vtkmodules.util.numpy_support import vtk_to_numpy
    from lqcviw.io.wavefunction import DENSITY_HEADER, MEP_HEADER, ScalarGrid
    from lqcviw.render.volumes import map_electrostatic_potential

    axes = np.array([[0.5, 0, 0], [0.15, 0.7, 0], [0, 0.25, 0.4]])
    atoms = ((8, np.array([0., 0., 0.])),)
    rho = ScalarGrid(np.zeros(3), axes, np.indices((3, 3, 3))[0].astype(float),
                     (DENSITY_HEADER, ""), atoms)
    pot_axes = axes / 2
    origin = -pot_axes.sum(axis=0)
    xyz = np.moveaxis(np.indices((7, 7, 7)), 0, -1) @ pot_axes + origin
    gradient = np.array([2., -3., 0.6])
    pot = ScalarGrid(origin, pot_axes, xyz @ gradient + 0.2, (MEP_HEADER, ""), atoms)
    mesh = map_electrostatic_potential(rho, pot, 0.5)
    expected = vtk_to_numpy(mesh.GetPoints().GetData()) @ gradient + 0.2
    assert vtk_to_numpy(mesh.GetPointData().GetScalars()) == pytest.approx(expected, abs=1e-6)
    with pytest.raises(ValueError, match="cobre"):
        map_electrostatic_potential(rho, replace(pot, origin_angstrom=origin + 3), 0.5)
    with pytest.raises(ValueError, match="geometria"):
        map_electrostatic_potential(rho, replace(pot, atoms=((8, np.ones(3)),)), 0.5)
    tagged_rho = replace(rho, comments=(DENSITY_HEADER, "Molden SHA256 " + "a" * 64))
    tagged_pot = replace(pot, comments=(MEP_HEADER, "Molden SHA256 " + "b" * 64))
    with pytest.raises(ValueError, match="Molden diferentes"):
        map_electrostatic_potential(tagged_rho, tagged_pot, 0.5)
    with pytest.raises(ValueError, match="cabeçalhos"):
        map_electrostatic_potential(pot, rho, 0.5)


def test_mapped_water_surface_desktop_vtp(corpus, tmp_path, desktop_settings, monkeypatch):
    from time import monotonic
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QFileDialog, QInputDialog
    from vtkmodules.vtkIOXML import vtkXMLPolyDataReader
    from vtkmodules.util.numpy_support import vtk_to_numpy
    from lqcviw.analysis.electronic import molden_density, molden_mep
    from lqcviw.gui import Window

    source = corpus.parent / "test/io/data/molden5.7_water_mp2.molden"
    density, potential, dest = (tmp_path / key for key in ("rho.cube", "MEP.cube", "water.vtp"))
    molden_density(source, density, points=40)
    molden_mep(source, potential, charge=0, points=32)
    app = QApplication.instance() or QApplication([])
    window = Window()
    window.show()

    def wait():
        deadline = monotonic() + 20
        while window.jobs and monotonic() < deadline:
            QTest.qWait(15)
        assert not window.jobs

    try:
        window.show_file(density)
        wait()
        monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_: (str(potential), ""))
        monkeypatch.setattr(QInputDialog, "getDouble", lambda *_: (0.001, True))
        window.map_potential()
        wait()
        scene = window.viewer.scene
        assert scene.mapped_surface is not None, window.statusBar().currentMessage()
        mesh = scene.mapped_surface[0]
        assert scene.potential_legend.GetTitle() == "V (Eh/e)"
        assert scene.surfaces[0].GetMapper().GetScalarVisibility()
        assert mesh.GetPointData().GetScalars().GetRange()[0] < 0 < mesh.GetPointData().GetScalars().GetRange()[1]
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(dest), ""))
        window.export_mapped_surface()
        reader = vtkXMLPolyDataReader()
        reader.SetFileName(str(dest))
        reader.Update()
        result = reader.GetOutput()
        assert np.array_equal(vtk_to_numpy(result.GetPointData().GetArray("MEP_Eh_per_e")),
                              vtk_to_numpy(mesh.GetPointData().GetScalars()))
        assert result.GetFieldData().GetAbstractArray("electronic_source").GetValue(0).startswith("Molden SHA256 ")
        assert result.GetFieldData().GetAbstractArray("density_file").GetValue(0) == density.name
        window.show_file(potential)
        wait()
        assert scene.mapped_surface is None and scene.potential_legend is None
    finally:
        window.close()
        app.processEvents()


def test_lowdin_pdos_partition_and_desktop_export(corpus, tmp_path, desktop_settings):
    from time import monotonic
    import csv
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from lqcviw.gui import Window
    from lqcviw.io.wavefunction import read_molden_calculation
    from lqcviw.analysis.electronic import molecular_dos

    directory = corpus.parent / "test/io/data"
    spin_file = directory / "molden5.7_dvb_un_sp.molden"
    calc, carbon = read_molden_calculation(spin_file, projected_atoms=[1])
    _, rest = read_molden_calculation(spin_file, projected_atoms=list(calc.atom_ids[1:]))
    for a, b in zip(carbon, rest, strict=True):
        np.testing.assert_allclose(a + b, 1., rtol=0, atol=2e-4)
    energies = calc.properties["moenergies"]["value"]
    grid, pdos = molecular_dos(energies, .5, weights=carbon)
    assert np.trapezoid(pdos, grid, axis=1) == pytest.approx([sum(x) for x in carbon], abs=1e-5)

    app = QApplication.instance() or QApplication([])
    w = Window()
    w.show()

    def wait():
        end = monotonic() + 15
        while w.jobs and monotonic() < end:
            QTest.qWait(15)
        assert not w.jobs, w.statusBar().currentMessage()

    try:
        w.show_file(directory / "molden5.7_water_mp2.molden")
        wait()
        w.pick_atom(1)
        w.show_orbitals()
        panel = w.results.currentWidget()
        panel.tabs.setCurrentIndex(1)
        panel.request_projection()
        wait()
        assert panel.projection[0] == (1,)
        panel.select(0, 4)
        assert "ocupação" in panel.note.text() and "Löwdin" in panel.note.text()
        dest = tmp_path / "pdos.csv"
        panel.export_to(dest)
        with dest.open() as stream:
            rows = csv.DictReader(stream)
            key = next(k for k in rows.fieldnames if k.startswith("PDOS_Lowdin_atomos_1_"))
            exported = np.array([float(r[key]) for r in rows])
        assert np.trapezoid(exported, panel.grid) == pytest.approx(5., abs=1e-4)
        assert np.all(exported <= panel.density[0] + 1e-5)
    finally:
        w.close()
        app.processEvents()
