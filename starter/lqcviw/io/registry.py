"""Dispatch local files to the appropriate reader."""
from pathlib import Path

from .auxiliary import XTB_VERSION, read_xtb
from .cclib_adapter import read_cclib
from .crest import read_crest
from .mol import read_mol
from .crystals import read_poscar
from .xyz import read_xyz


def load(path, *, cancel=None, progress=None, source_job=None, hessian_masses=None, neb_images=None):
    path = Path(path)
    if neb_images is not None:
        if hessian_masses is not None or source_job is not None:
            raise ValueError("opções de leitores incompatíveis")
        from .reaction_paths import read_neb_band
        return read_neb_band(path, neb_images, cancel=cancel, progress=progress)
    if path.suffix.lower() == ".hess" and hessian_masses is None:
        hessian_masses = []
    if hessian_masses is not None:
        if source_job is not None:
            raise ValueError("a Hessiana FCHK corresponde a uma única geometria")
        from .hessian import read_harmonic_calculation
        calc = read_harmonic_calculation(path, hessian_masses, cancel=cancel, progress=progress)
        if path.suffix.lower() != ".hess":
            from .fchk_bonds import attach_fchk_connectivity

            attach_fchk_connectivity(calc, path, cancel)
        return calc
    if source_job is not None:
        from .cclib_adapter import read_selected_job
        return read_selected_job(path, source_job, cancel=cancel, progress=progress)
    if path.suffix.lower() in {".lammpstrj", ".dump"}:
        from .lammps import read_lammps_dump

        return read_lammps_dump(path, cancel=cancel, progress=progress)
    if path.suffix.lower() in {".cif", ".extxyz"}:
        from .trajectories import read_ase_structure
        return read_ase_structure(path, cancel=cancel, progress=progress)
    if path.suffix.lower() in {".molden", ".mold"} or path.name.lower().endswith(".molden.input"):
        from .wavefunction import read_molden_calculation

        return read_molden_calculation(path, cancel=cancel)
    if path.suffix.lower() in {".cube", ".cub"}:
        from .wavefunction import read_cube_calculation
        return read_cube_calculation(path, cancel=cancel, progress=progress)
    if path.name.upper() in {"POSCAR", "CONTCAR"} or path.suffix.lower() == ".vasp":
        return read_poscar(path, cancel=cancel, progress=progress)
    if path.suffix.lower() in {".mol", ".sdf"}:
        return read_mol(path, cancel=cancel, progress=progress)
    if path.name.lower() in {"crest_conformers.xyz", "crest_ensemble.xyz", "crest_rotamers.xyz"}:
        return read_crest(path, cancel=cancel, progress=progress)
    if path.suffix.lower() in {".xyz", ".trj"}:
        return read_xyz(path, cancel=cancel, progress=progress)
    with path.open("rb") as source:
        is_xtb = XTB_VERSION.search(source.read(8192)) is not None
    reader = read_xtb if is_xtb else read_cclib
    return reader(path, cancel=cancel, progress=progress)
