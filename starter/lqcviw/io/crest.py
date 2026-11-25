"""CREST ensembles with one energy (Eh) per XYZ frame."""
import numpy as np

from .xyz import read_xyz


def read_crest(path, *, cancel=None, progress=None):
    calculation = read_xyz(path, cancel=cancel, progress=progress)
    energies = []
    for comment in calculation.frame_comments:
        parts = comment.split()
        if not parts:
            raise ValueError("energia CREST ausente no comentário XYZ")
        if parts[0].lower() == "energy:":
            parts = parts[1:]
        if not parts:
            raise ValueError("energia CREST ausente")
        energy = float(parts[0])
        if not np.isfinite(energy):
            raise ValueError("energia CREST inválida")
        energies.append(energy)
    calculation.engine = "CREST ensemble"
    calculation.metadata["parser"] = "lqcviw.crest"
    calculation.properties["conformerenergies"] = {
        "value": energies, "unit": "Eh", "origin": "CREST:XYZ frame comment"
    }
    return calculation
