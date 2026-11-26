"""Read Cartesian force constants and isotope masses explicitly stored in an FCHK."""
from dataclasses import dataclass
from pathlib import Path
import re

import numpy as np

from .wavefunction import BOHR_ANGSTROM

# The dense eigensolver also needs several matrices the size of the Hessian.
MAX_CARTESIAN = 1500
_FIELDS = {"Atomic numbers", "Current cartesian coordinates", "Real atomic weights",
           "Vib-AtMass", "Cartesian Force Constants"}


@dataclass(frozen=True)
class ForceConstants:
    numbers: np.ndarray
    geometry_angstrom: np.ndarray
    matrix: np.ndarray
    masses_u: np.ndarray | None
    mass_source: str | None


def read_fchk_hessian(path, cancel=None):
    arrays = {}
    with Path(path).open("r", encoding="ascii", errors="replace") as stream:
        for index, line in enumerate(stream):
            if cancel and index % 256 == 0:
                cancel.check()
            name = line[:40].strip()
            if name not in _FIELDS:
                continue
            match = re.fullmatch(r"\s*[IR]\s+N=\s*(\d+)\s*", line[40:])
            if match is None or name in arrays:
                raise ValueError(f"campo FCHK inválido ou repetido: {name}")
            count = int(match[1])
            limit = MAX_CARTESIAN * (MAX_CARTESIAN + 1) // 2 if name == "Cartesian Force Constants" else MAX_CARTESIAN
            if not 0 < count <= limit:
                raise ValueError(f"dimensão FCHK fora do limite: {name}")
            array = np.empty(count, dtype=np.int64 if name == "Atomic numbers" else float)
            filled = 0
            while filled < count:
                if cancel:
                    cancel.check()
                row = stream.readline().replace("D", "E").split()
                if not row or filled + len(row) > count:
                    raise ValueError(f"bloco FCHK truncado ou excedente: {name}")
                array[filled:filled + len(row)] = row
                filled += len(row)
            if not np.isfinite(array).all():
                raise ValueError(f"valores não finitos: {name}")
            arrays[name] = array
    if not {"Atomic numbers", "Current cartesian coordinates", "Cartesian Force Constants"} <= arrays.keys():
        raise ValueError("FCHK sem geometria ou Hessiana cartesiana")
    numbers = arrays["Atomic numbers"]
    dim = 3 * len(numbers)
    packed = arrays["Cartesian Force Constants"]
    coords = arrays["Current cartesian coordinates"]
    if (dim > MAX_CARTESIAN or len(coords) != dim or len(packed) != dim*(dim+1)//2
            or not np.all((numbers > 0) & (numbers <= 118))):
        raise ValueError("dimensões ou elementos incompatíveis no FCHK")
    mass_source = next((name for name in ("Vib-AtMass", "Real atomic weights") if name in arrays), None)
    masses = arrays.get(mass_source)
    if masses is not None and (len(masses) != len(numbers) or (masses <= 0).any()):
        raise ValueError("massas isotópicas inválidas no FCHK")
    matrix = np.empty((dim, dim))
    row, col = np.tril_indices(dim)
    matrix[row, col] = matrix[col, row] = packed
    return ForceConstants(numbers, coords.reshape(-1, 3) * BOHR_ANGSTROM, matrix, masses, mass_source)


def read_harmonic_calculation(path, supplied_masses, *, cancel=None, progress=None):
    from ..analysis.vibrations import harmonic_modes
    from ..model.records import Calculation

    field = read_fchk_hessian(path, cancel)
    supplied = list(supplied_masses)
    masses = np.asarray(supplied) if supplied else field.masses_u
    origin = "massas fornecidas pelo usuário" if supplied else field.mass_source
    if masses is None:
        raise ValueError("FCHK sem massas isotópicas: forneça a massa de cada átomo em u")
    if cancel:
        cancel.check()
    if progress:
        progress(0.55)
    nu, modes, rigid = harmonic_modes(field.matrix, field.geometry_angstrom, masses)
    if cancel:
        cancel.check()
    formula = "FCHK:Cartesian Force Constants; projeção translação/rotação e diagonalização"
    props = {
        "vibfreqs": {"value": nu.tolist(), "unit": "cm^-1", "origin": formula},
        "vibdisps": {"value": modes.tolist(), "unit": "1", "origin": "direções cartesianas normalizadas por modo"},
        "atommasses": {"value": masses.tolist(), "unit": "u", "origin": origin},
    }
    return Calculation(str(path), "FCHK · Hessiana", field.numbers, [field.geometry_angstrom], props,
                       metadata={"hessian_masses": supplied, "projected_rigid_modes": rigid,
                                 "force_constant_unit": "Eh/bohr²", "frequency_scale": 1.0})
