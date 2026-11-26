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
