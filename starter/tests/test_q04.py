import numpy as np

from lqcviw.analysis.reaction import cartesian_path


def test_path_preserves_direction_order():
    coordinates = np.zeros((3, 1, 3))
    coordinates[:, 0, 0] = [0, 2, -1]
    np.testing.assert_array_equal(cartesian_path(coordinates), [0, 2, 5])


def test_gaussian_scan_profile(corpus):
    from cclib.parser.utils import convertor
    from lqcviw.io.registry import load

    calc = load(corpus / "Gaussian/basicGaussian09/dvb_scan.log")
    profile = calc.properties["scanenergies"]
    assert profile["unit"] == "eV"
    energies = convertor(np.array(profile["value"]), "eV", "hartree")
    assert len(energies) == 13
    np.testing.assert_allclose(energies[[0, -1]], [-382.30827, -382.30826], atol=1e-6, rtol=0)
    assert len(calc.properties["scanparm"]["value"][0]) == len(energies)


def test_scan_links_converged_geometries_only(corpus):
    from lqcviw.io.registry import load
    from cclib.parser import ccData
    c=load(corpus/"Gaussian/basicGaussian09/dvb_scan.log")
    frames=c.metadata["scan_frames"]
    assert len(frames)==13 and len(c.coords_angstrom)==61
    assert frames[:3] == [0,5,10] and frames[-1] == 60
    assert all(c.properties["optstatus"]["value"][i] & ccData.OPT_DONE for i in frames)


def test_ase_neb_band_and_barrier_from_stored_energies(tmp_path):
    from ase import Atoms
    from ase.calculators.emt import EMT
    from ase.io.trajectory import Trajectory
    from ase.mep import NEBTools
    from lqcviw.core import load
    from lqcviw.project.store import save_project,read_project
    import pytest

    path=tmp_path/"band.traj"
    images=[]
    with Trajectory(str(path),"w") as out:
        for r in (2.35,1.95,2.6):
            atoms=Atoms("Cu2",positions=[[0,0,0],[r,0,0]])
            atoms.calc=EMT()
            atoms.get_potential_energy()
            atoms.get_forces()
            images.append(atoms)
            out.write(atoms)
    calc=load(path,neb_images=3)
    measured,_=NEBTools(images).get_barrier(fit=False)
    assert calc.properties["neb_barrier"]["value"]==pytest.approx(measured)
    assert len(calc.coords_angstrom)==3 and calc.properties["nebenergies"]["unit"]=="eV"
    with pytest.raises(ValueError,match="incompleta"):
        load(path,neb_images=4)
    save_project(tmp_path/"neb.json",path,1,neb_images=3)
    _,frame,reader=read_project(tmp_path/"neb.json",include_reader=True)
    assert frame==1 and load(path,**reader).metadata["neb_images"]==3
