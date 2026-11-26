import numpy as np

from lqcviw.analysis.thermo import relative_eh


def test_reference_offset_invariant():
    np.testing.assert_allclose(relative_eh([-3.0, -2.99], 1), [-6.27509474063, 0])


def test_vibrational_thermo_matches_gaussian_printout(corpus):
    import re
    import pytest
    from lqcviw.io.registry import load
    from lqcviw.analysis.thermo import vibrational_thermo

    path = corpus / "Gaussian/basicGaussian16/dvb_ir.log"
    if not path.exists():
        path = corpus / "Gaussian/basicGaussian16/dvb_ir.out"
    raw = path.read_text()
    calc = load(path)
    result = vibrational_thermo(calc.properties["vibfreqs"]["value"], calc.properties["temperature"]["value"])
    expected = list(
        map(float, re.search(r"^ Vibrational\s+([.\d]+)\s+([.\d]+)\s+([.\d]+)\s*$", raw, re.M).groups())
    )
    actual = [result["U_vib_kJ_mol"], result["Cv_vib_J_mol_K"], result["S_vib_J_mol_K"]]
    np.testing.assert_allclose(np.array(actual) / 4.184, expected, rtol=0, atol=0.001)
    with pytest.raises(ValueError, match="positivos"):
        vibrational_thermo([-110, 500], 298.15)


def test_thermo_profile_checks_compatible_outputs(corpus):
    from copy import deepcopy
    import pytest
    from lqcviw.io.registry import load
    from lqcviw.analysis.thermo import relative_profile

    a, b = [load(corpus / f"Gaussian/basicGaussian09/dvb_{name}.out") for name in ("ir", "raman")]
    diff = relative_profile([a, b], "freeenergy", 0, True)
    assert diff[1] == pytest.approx(
        (b.properties["freeenergy"]["value"] - a.properties["freeenergy"]["value"]) * 627.509474063
    )
    with pytest.raises(ValueError, match="confirme"):
        relative_profile([a, b], "freeenergy", 0, False)
    b = deepcopy(b)
    b.properties["temperature"]["value"] = 500
    with pytest.raises(ValueError, match="incompatíveis"):
        relative_profile([a, b], "freeenergy", 0, True)
