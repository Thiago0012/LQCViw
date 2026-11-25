import pytest

from lqcviw.core import load, boltzmann


def test_conformer_frame_energies_and_degeneracy(tmp_path):
    path = tmp_path / "crest_ensemble.xyz"
    path.write_text("1\n-1.25\nHe 0 0 0\n1\n-1.2\nHe 1 0 0\n")
    assert load(path).properties["conformerenergies"]["value"] == [-1.25, -1.2]
    assert boltzmann([1, 1], 298, [1, 2]).tolist() == pytest.approx([1/3, 2/3])
