"""Compatibility facade for the initial starter API."""
from .analysis.geometry import angle, distance
from .io.cclib_adapter import read_cclib
from .io.registry import load
from .io.xyz import ELEMENTS, read_xyz
from .model.records import Calculation

from .analysis.conformers import R_KCAL, boltzmann
from .analysis.spectra import gaussian_spectrum
from .analysis.thermo import KCAL_PER_EH, relative_eh

EV_PER_EH = 27.211386245988
