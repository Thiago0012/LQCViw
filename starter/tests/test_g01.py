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


def test_bond_order_and_formal_charge():
    from lqcviw.model.records import Calculation
    from lqcviw.model.connectivity import perceive_bond_orders

    # O=C=O and the tetrahedral ammonium ion have different valence and charge requirements.
    co2 = Calculation("test", "XYZ", [8, 6, 8], [[[-1.16, 0, 0], [0, 0, 0], [1.16, 0, 0]]])
    assert perceive_bond_orders(co2, 0, 0)["bonds"] == [[1, 2, 2.0], [2, 3, 2.0]]
    nh4 = Calculation("test", "XYZ", [7, 1, 1, 1, 1], [[
        [0, 0, 0], [.6, .6, .6], [.6, -.6, -.6], [-.6, .6, -.6], [-.6, -.6, .6]]])
    assert perceive_bond_orders(nh4, 0, 1)["formal_charges_e"] == [1, 0, 0, 0, 0]
    with pytest.raises(ValueError, match="camada fechada"):
        perceive_bond_orders(nh4, 0, 0)


def test_geometric_contacts_require_explicit_h_and_direction():
    from lqcviw.analysis.interactions import geometric_contacts

    numbers = np.array([8, 1, 8, 8])
    coords = np.array([[0., 0., 0.], [.96, 0., 0.], [2.8, 0., 0.], [.96, 2.4, 0.]])
    result = geometric_contacts(numbers, coords, [(0, 1)])
    assert result["hydrogen"] == [(1, 2)]
    assert (0, 2) in result["contact"]
    assert (0, 1) not in result["contact"]
    assert not geometric_contacts(numbers[:3], coords[:3], [(0, 1), (0, 2)])["hydrogen"]


def test_pair_limits_only_change_selected_elements():
    from lqcviw.model.connectivity import infer_bonds
    xyz = [[0, 0, 0], [2.55, 0, 0], [3.50, 0, 0]]
    z = [13, 8, 1]
    default = infer_bonds(z, xyz).tolist()
    assert default == [[1, 2]]
    assert infer_bonds(z, xyz, pair_limits={(8, 13): (2.2, 2.55)}).tolist() == [[0, 1], [1, 2]]
    assert infer_bonds(z, xyz, pair_limits={(8, 13): (2.55, 3.0)}).tolist() == default
