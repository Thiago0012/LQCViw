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
