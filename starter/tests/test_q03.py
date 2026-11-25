import numpy as np

from lqcviw.core import load
from lqcviw.analysis.vibrations import mode_geometry


def test_cartesian_mode_on_real_output(corpus):
    calc = load(corpus / "ORCA/basicORCA5.0/dvb_ir.out")
    delta = np.asarray(calc.properties["vibdisps"]["value"][0])
    plus = mode_geometry(calc, 0, 0.5, 0, frame=-1)
    minus = mode_geometry(calc, 0, 0.5, np.pi, frame=-1)
    np.testing.assert_allclose(plus - minus, delta, atol=1e-12)
