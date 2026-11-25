"""Export explicit coordinates in Å, with a stable atom ID per row."""
import csv

from ..io.xyz import ELEMENTS


def write_coordinates(path, calculation, frame):
    with open(path, "w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("frame", "atom_id", "element", "x_angstrom", "y_angstrom", "z_angstrom"))
        for atom, number, point in zip(
            calculation.atom_ids, calculation.atomic_numbers, calculation.coords_angstrom[frame],
        ):
            writer.writerow((frame + 1, atom, ELEMENTS[number], *point))
