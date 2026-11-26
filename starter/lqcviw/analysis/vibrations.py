"""Mode data in the Cartesian convention exported by cclib."""
import numpy as np


def mode_geometry(calculation, index, amplitude, phase_radians, *, frame=None):
    frequencies = calculation.properties["vibfreqs"]["value"]
    displacements = np.asarray(calculation.properties["vibdisps"]["value"], dtype=float)
    if displacements.shape != (len(frequencies), len(calculation.atom_ids), 3):
        raise ValueError("modos incompatíveis com a geometria")
    if frame is None:
        if len(calculation.coords_angstrom) != 1:
            raise ValueError("indique o quadro de referência da análise vibracional")
        frame = 0
    if not 0 <= index < len(frequencies):
        raise IndexError("modo fora da faixa")
    if not np.isfinite(displacements[index]).all() or not np.isfinite([amplitude, phase_radians]).all():
        raise ValueError("deslocamento ou amplitude inválidos")
    return calculation.coords_angstrom[frame] + amplitude * np.cos(phase_radians) * displacements[index]


def harmonic_modes(force_constants, coordinates, masses):
    """Project out rigid translations/rotations, then diagonalize in mass-weighted coordinates.

    Inputs are Cartesian force constants in Eh/bohr², positions in Å, and masses
    in u. Output negative wavenumbers denote imaginary modes. Returned vectors
    are Cartesian directions normalized to unit Euclidean length for display.
    """
    from scipy.constants import c, physical_constants
    from scipy.linalg import eigh, null_space

    points = np.asarray(coordinates, dtype=float)
    mass = np.asarray(masses, dtype=float)
    hessian = np.asarray(force_constants, dtype=float)
    if (mass.ndim != 1 or points.shape != (mass.size, 3) or not mass.size
            or hessian.shape != (3*mass.size, 3*mass.size)
            or not all(np.isfinite(a).all() for a in (points, mass, hessian))
            or np.any(mass <= 0) or not np.allclose(hessian, hessian.T, rtol=1e-7, atol=1e-9)):
        raise ValueError("Hessiana, geometria ou massas inválidas")
    root_mass = np.sqrt(mass)
    center = points - np.average(points, axis=0, weights=mass)
    axes = np.eye(3)
    translations = np.tile(axes, (len(mass), 1)) * np.repeat(root_mass, 3)[:, None]
    rotations = np.stack([(np.cross(axis, center) * root_mass[:, None]).ravel() for axis in axes], axis=1)
    translations /= np.linalg.norm(root_mass)
    rotation_norm = np.linalg.norm(rotations)
    if rotation_norm:
        rotations /= rotation_norm
    basis = null_space(np.column_stack((translations, rotations)).T, rcond=1e-9)
    inverse_mass = np.repeat(1 / root_mass, 3)
    weighted = hessian * inverse_mass[:, None] * inverse_mass
    values, vectors = eigh(basis.T @ weighted @ basis)
    hartree = physical_constants["Hartree energy"][0]
    bohr = physical_constants["Bohr radius"][0]
    dalton = physical_constants["atomic mass constant"][0]
    factor = np.sqrt(hartree / (bohr**2 * dalton)) / (2*np.pi*c*100)
    frequencies = np.sign(values) * np.sqrt(np.abs(values)) * factor
    cartesian = (basis @ vectors) * inverse_mass[:, None]
    cartesian /= np.linalg.norm(cartesian, axis=0)
    return frequencies, cartesian.T.reshape(len(values), len(mass), 3), len(hessian) - len(values)
