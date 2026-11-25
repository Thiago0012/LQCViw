import numpy as np

from lqcviw.analysis.topology import nci_samples
from lqcviw.io.wavefunction import ScalarGrid, BOHR_ANGSTROM


def test_oblique_quadratic_density():
    axes = np.array([[1., 0.2, 0], [0, 1, 0.1], [0, 0, 1.]])
    coords = np.moveaxis(np.indices((7, 7, 7)), 0, -1) @ axes
    rho = 1 + (coords ** 2).sum(axis=-1)
    grid = ScalarGrid(np.zeros(3), axes * BOHR_ANGSTROM, rho, ("", ""))
    signed, gradient = nci_samples(grid)
    inner = coords[2:-2, 2:-2, 2:-2].reshape(-1, 3)
    np.testing.assert_allclose(signed, 1 + (inner ** 2).sum(axis=1))
    np.testing.assert_allclose(gradient, np.linalg.norm(inner, axis=1) / ((3*np.pi**2)**(1/3)*signed**(4/3)))
