import numpy as np

from lqcviw.core import load
from lqcviw.analysis.vibrations import mode_geometry


def test_cartesian_mode_on_real_output(corpus):
    calc = load(corpus / "ORCA/basicORCA5.0/dvb_ir.out")
    delta = np.asarray(calc.properties["vibdisps"]["value"][0])
    plus = mode_geometry(calc, 0, 0.5, 0, frame=-1)
    minus = mode_geometry(calc, 0, 0.5, np.pi, frame=-1)
    np.testing.assert_allclose(plus - minus, delta, atol=1e-12)


def test_fchk_matches_54_reported_gaussian_modes(corpus):
    from lqcviw.analysis.geometry import distance
    fchk = corpus / "FChk/basicGaussian16/dvb_ir.fchk"
    reported, derived = load(fchk), load(fchk, hessian_masses=[])
    frequencies = derived.properties["vibfreqs"]["value"]
    assert len(frequencies) == 54
    np.testing.assert_allclose(frequencies, reported.properties["vibfreqs"]["value"], atol=1e-5, rtol=0)
    assert derived.metadata["projected_rigid_modes"] == 6
    np.testing.assert_allclose(derived.coords_angstrom, reported.coords_angstrom, atol=3e-7)
    vectors = np.array(derived.properties["vibdisps"]["value"])
    weights = np.array(derived.properties["atommasses"]["value"])
    np.testing.assert_allclose(np.einsum("i,mij->mj", weights, vectors), 0, atol=1e-12)
    assert distance(*mode_geometry(derived, 0, .2, 0)[0:2]) > 0


def test_qchem_fchk_requires_known_isotope_masses(corpus):
    import re
    import pytest
    fchk = corpus / "FChk/basicQChem5.4/water_ir.fchk"
    with pytest.raises(ValueError, match="sem massas"):
        load(fchk, hessian_masses=[])
    raw = (corpus / "QChem/basicQChem5.4/water_ir.out").read_text()
    masses = [float(x) for x in re.findall(r"Has Mass\s+([\d.]+)", raw)]
    calc = load(fchk, hessian_masses=masses)
    expected = [float(x) for x in re.search(r"Frequency:\s+([\d. ]+)", raw)[1].split()]
    np.testing.assert_allclose(calc.properties["vibfreqs"]["value"], expected, atol=.025, rtol=0)


def test_linear_imaginary_mode_and_isotope_shift():
    from lqcviw.analysis.vibrations import harmonic_modes
    matrix = np.zeros((6, 6))
    matrix[0, 0] = matrix[3, 3] = -1
    matrix[0, 3] = matrix[3, 0] = 1
    positions = [[-1, 0, 0], [1, 0, 0]]
    nu, vectors, rank = harmonic_modes(matrix, positions, [1, 1])
    doubled, _, _ = harmonic_modes(matrix, positions, [2, 2])
    assert rank == 5 and len(nu) == 1 and nu[0] < 0
    np.testing.assert_allclose(nu / doubled, np.sqrt(2))
    np.testing.assert_allclose(vectors[0, 0], -vectors[0, 1])


def test_water_orca_hessian_matches_native_frequencies():
    from pathlib import Path
    p=Path(__file__).parent / "data/arc/water.hess"
    c=load(p)
    assert c.metadata["projected_rigid_modes"] == 6
    np.testing.assert_allclose(c.properties["vibfreqs"]["value"],
                               c.properties["reported_frequencies"]["value"][6:], atol=.011, rtol=0)
    assert c.properties["atommasses"]["origin"] == "ORCA:$atoms"


def test_mode_reference_verifies_frequencies_vectors_and_order(corpus):
    from cclib.io import ccread
    from lqcviw.io.vibration_reference import frame_for_modes

    for path, is_orca in (
        (corpus / "Gaussian/basicGaussian09/dvb_ir.out", False),
        (corpus / "ORCA/basicORCA5.0/dvb_ir.out", True),
    ):
        data = ccread(str(path))
        original = frame_for_modes(path, data, orca=is_orca, standard=True)
        assert original == (0, None)
        data.vibdisps = data.vibdisps.copy()
        data.vibdisps[0, 0, 0] += 0.5
        frame, reason = frame_for_modes(path, data, orca=is_orca, standard=True)
        assert frame is None and "mesma etapa vibracional" in reason


def test_orca_hess_ir_follows_the_verified_modes(tmp_path):
    from pathlib import Path

    base = Path(__file__).with_name("data") / "arc/water.hess"
    derived = load(base)
    native = derived.properties["reported_frequencies"]["value"]
    vectors = np.asarray(derived.properties["vibdisps"]["value"]).reshape(3, 9)
    modes = np.column_stack((np.zeros((9, 6)), -vectors.T))
    ir = [0.] * 6 + [3.1, 4.2, 5.3]
    def supplement(path, matrix):
        lines = ["$normal_modes", "9 9", " ".join(map(str, range(9)))]
        lines.extend(f"{i} " + " ".join(map(str, row)) for i, row in enumerate(matrix))
        lines.extend(["$ir_spectrum", "9"])
        lines.extend(f"{freq:.2f} {value:.3f} 0.0 0.0 0.0" for freq, value in zip(native, ir))
        path.write_text(base.read_text().replace("$end", "\n".join(lines) + "\n$end"))
    valid = tmp_path / "verified.hess"
    supplement(valid, modes)
    loaded = load(valid)
    assert loaded.properties["vibirs"]["value"] == [3.1, 4.2, 5.3]
    assert loaded.properties["vibirs"]["unit"] == "km/mol"
    assert loaded.metadata["vibration_frame"] == 0
    masses = loaded.properties["atommasses"]["value"]
    changed = load(valid, hessian_masses=[masses[0], masses[1] * 2, masses[2]])
    assert "vibirs" not in changed.properties and "massas alteradas" in changed.metadata["hessian_spectral_issue"]
    invalid = tmp_path / "transposed.hess"
    wrong = modes.copy()
    wrong[:, [6, 7]] = wrong[:, [7, 6]]
    supplement(invalid, wrong)
    loaded = load(invalid)
    assert "vibirs" not in loaded.properties and "único modo" in loaded.metadata["hessian_spectral_issue"]
    assert len(loaded.properties["vibfreqs"]["value"]) == 3
