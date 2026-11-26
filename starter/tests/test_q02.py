from lqcviw.analysis.optimization import convergence_series
from lqcviw.core import load


def test_real_optimization(corpus):
    calc = load(corpus / "ORCA/basicORCA5.0/dvb_gopt.out")
    history, targets = convergence_series(calc)
    assert len(history) > 1
    assert len(history[0]) == len(targets)


def test_orca_energy_and_thresholds_belong_to_printed_geometry(corpus):
    import re
    import pytest
    f = corpus / "ORCA/basicORCA5.0/dvb_gopt.out"
    calc = load(f)
    rows = calc.metadata["geometry_steps"]
    assert [r["energy_Eh"] for r in rows] == [float(x) for x in re.findall(r"FINAL SINGLE POINT ENERGY\s+([-\d.]+)", f.read_text())]
    assert len(rows) == len(calc.coords_angstrom) == 4
    assert rows[0]["criteria"]["RMS gradient"] == [pytest.approx(.0003325601), .0001, False]
    assert rows[-1]["criteria"] == {}
