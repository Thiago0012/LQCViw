"""Write a standalone Cartesian XYZ file for an edited structure."""
from .xyz import ELEMENTS


def write_xyz(path, calculation, frame):
    with open(path, "w", encoding="ascii") as stream:
        stream.write(f"{len(calculation.atom_ids)}\nLQCViw | Cartesian coordinates in angstrom\n")
        for number, xyz in zip(calculation.atomic_numbers, calculation.coords_angstrom[frame]):
            stream.write(f"{ELEMENTS[number]:2s} " + " ".join(f"{v:.12g}" for v in xyz) + "\n")
