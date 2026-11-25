from pathlib import Path
import numpy as np
import pytest
from lqcviw.core import *
EX=Path(__file__).parents[1]/'examples/water.xyz'
def test_xyz():
    c=read_xyz(EX); assert c.atomic_numbers.tolist()==[8,1,1]; assert c.coords_angstrom.shape==(1,3,3); assert c.properties=={}
def test_measures():
    r=read_xyz(EX).coords_angstrom[0]; assert distance(r[0],r[1])==pytest.approx(.9572); assert angle(r[1],r[0],r[2])==pytest.approx(104.52,abs=.03)
def test_relative(): assert relative_eh([-1,-.99])[1]==pytest.approx(6.27509474063)
def test_boltzmann():
    p=boltzmann([0,1],298.15); assert p.sum()==pytest.approx(1); assert p[0]>p[1]; assert np.allclose(boltzmann([1000,1001],298.15),p)
def test_spectrum():
    x = np.linspace(-100, 100, 10001)
    y = gaussian_spectrum(x, [0], [2], 10)
    integrate = np.trapezoid if hasattr(np, "trapezoid") else np.trapz
    assert x[y.argmax()] == 0
    assert integrate(y, x) == pytest.approx(2)
def test_truncated(tmp_path):
    p=tmp_path/'bad.xyz'; p.write_text('2\ncomment\nH 0 0 0\n');
    with pytest.raises(ValueError): read_xyz(p)
def test_unknown_atom(tmp_path):
    p=tmp_path/'bad.xyz'; p.write_text('1\ncomment\nX 0 0 0\n');
    with pytest.raises(ValueError): read_xyz(p)
def test_undefined_angle():
    with pytest.raises(ValueError): angle([0,0,0],[0,0,0],[1,0,0])
def test_bad_temperature():
    with pytest.raises(ValueError): boltzmann([0,1],0)
