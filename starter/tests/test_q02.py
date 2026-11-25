from lqcviw.analysis.optimization import convergence_series
from lqcviw.core import load


def test_real_optimization(corpus):
    calc = load(corpus / "ORCA/basicORCA5.0/dvb_gopt.out")
    history, targets = convergence_series(calc)
    assert len(history) > 1
    assert len(history[0]) == len(targets)
