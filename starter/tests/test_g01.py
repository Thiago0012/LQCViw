from concurrent.futures import CancelledError

import numpy as np
import pytest

from lqcviw.analysis.geometry import dihedral, kabsch_rmsd
from lqcviw.model.connectivity import infer_bonds
from lqcviw.services.tasks import Cancellation


def test_bonds_for_water_and_chlorine(water):
    assert infer_bonds(water.atomic_numbers, water.coords_angstrom[0]).tolist() == [[0, 1], [0, 2]]
    assert infer_bonds([17, 17], [[0, 0, 0], [1.98, 0, 0]]).tolist() == [[0, 1]]


def test_kabsch_and_dihedral():
    a = np.array([[0., 0., 0.], [1, 0, 0], [1, 1, 0], [1, 1, 1]])
    assert abs(dihedral(*a)) == pytest.approx(90)
    assert kabsch_rmsd(a, np.roll(a, 1, axis=1) + 3) == pytest.approx(0, abs=1e-12)


def test_large_system_and_cancellation():
    p = np.zeros((10000, 3))
    p[:, 0] = 1.5 * np.arange(len(p))
    cancel = Cancellation()
    bonds = infer_bonds(np.full(len(p), 6), p)
    assert bonds.shape == (9999, 2)
    with pytest.raises(CancelledError):
        infer_bonds(np.full(len(p), 6), p, cancel=cancel, progress=lambda _: cancel.cancel())
