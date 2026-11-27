"""Read Cartesian force constants and isotope masses explicitly stored in an FCHK."""

from dataclasses import dataclass
from pathlib import Path
import re

import numpy as np

from .wavefunction import BOHR_ANGSTROM

# The dense eigensolver also needs several matrices the size of the Hessian.
MAX_CARTESIAN = 1500
_FIELDS = {
    "Atomic numbers",
    "Current cartesian coordinates",
    "Real atomic weights",
    "Vib-AtMass",
    "Cartesian Force Constants",
}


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
            limit = (
                MAX_CARTESIAN * (MAX_CARTESIAN + 1) // 2
                if name == "Cartesian Force Constants"
                else MAX_CARTESIAN
            )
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
                array[filled : filled + len(row)] = row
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
    if (
        dim > MAX_CARTESIAN
        or len(coords) != dim
        or len(packed) != dim * (dim + 1) // 2
        or not np.all((numbers > 0) & (numbers <= 118))
    ):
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

    orca = Path(path).suffix.lower() == ".hess"
    reported = None
    if orca:
        field, reported = read_orca_hessian(path, cancel)
    else:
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
    matrix = field.matrix
    skew = float(np.linalg.norm(matrix - matrix.T) / max(np.linalg.norm(matrix), 1.0e-30))
    if orca:
        if skew > 1.0e-3:
            raise ValueError("Hessiana ORCA excede a tolerância de assimetria relativa de 0,001")
        matrix = (matrix + matrix.T) / 2
    nu, modes, rigid = harmonic_modes(matrix, field.geometry_angstrom, masses)
    if cancel:
        cancel.check()
    formula = (
        "ORCA:$hessian" if orca else "FCHK:Cartesian Force Constants"
    ) + " · projeção de corpo rígido e diagonalização"
    props = {
        "vibfreqs": {"value": nu.tolist(), "unit": "cm^-1", "origin": formula},
        "vibdisps": {
            "value": modes.tolist(),
            "unit": "1",
            "origin": "direções cartesianas normalizadas por modo",
        },
        "atommasses": {"value": masses.tolist(), "unit": "u", "origin": origin},
    }
    if reported is not None:
        props["reported_frequencies"] = {
            "value": reported,
            "unit": "cm^-1",
            "origin": "ORCA:$vibrational_frequencies (inclui modos rígidos)",
        }
    spectral_issue = None
    if orca and not supplied:
        from .hessian_spectra import hessian_ir

        intensities, spectral_issue = hessian_ir(Path(path), reported, nu, modes, cancel)
        if intensities is not None:
            props["vibirs"] = {
                "value": intensities, "unit": "km/mol",
                "origin": "ORCA:$ir_spectrum, conferido com $normal_modes e $vibrational_frequencies",
            }
    elif orca:
        spectral_issue = "Intensidades IR nativas indisponíveis com massas alteradas."
    return Calculation(
        str(path),
        "ORCA .hess" if orca else "FCHK · Hessiana",
        field.numbers,
        [field.geometry_angstrom],
        props,
        metadata={
            "hessian_masses": supplied,
            "projected_rigid_modes": rigid,
            "vibration_frame": 0,
            "vibration_frame_origin": "geometria cartesiana da própria Hessiana",
            "force_constant_unit": "Eh/bohr²",
            "frequency_scale": 1.0,
            "relative_hessian_asymmetry": skew,
            "hessian_spectral_issue": spectral_issue,
        },
    )


def read_orca_hessian(path, cancel=None):
    """ORCA $hessian in Eh/bohr², $atoms in u and bohr, column-block matrices."""
    from .xyz import ELEMENTS

    matrix = atoms = masses = points = reported = None
    signature = False
    with Path(path).open(encoding="ascii", errors="replace") as stream:

        def fields():
            for line in stream:
                if cancel:
                    cancel.check()
                if line.strip() and not line.lstrip().startswith("#"):
                    return line.split()
            raise ValueError("bloco ORCA .hess truncado")

        def dimension():
            (size,) = fields()
            size = int(size)
            if not 1 <= size <= MAX_CARTESIAN:
                raise ValueError("dimensão ORCA .hess fora do limite")
            return size

        for line in stream:
            if cancel:
                cancel.check()
            tag = line.strip().lower()
            if tag == "$orca_hessian_file":
                signature = True
            elif tag == "$hessian":
                if matrix is not None:
                    raise ValueError("Hessiana ORCA repetida")
                n = dimension()
                matrix = np.empty((n, n))
                start = 0
                while start < n:
                    columns = list(map(int, fields()))
                    if columns != list(range(start, start + len(columns))) or columns[-1] >= n:
                        raise ValueError("colunas fora de ordem na Hessiana ORCA")
                    for row in range(n):
                        index, *values = fields()
                        if int(index) != row or len(values) != len(columns):
                            raise ValueError("linha inválida na Hessiana ORCA")
                        matrix[row, start : start + len(columns)] = [
                            float(x.replace("D", "E")) for x in values
                        ]
                    start += len(columns)
            elif tag == "$atoms":
                if atoms is not None:
                    raise ValueError("bloco ORCA $atoms repetido")
                n = dimension()
                atoms, masses, points = [], [], []
                for _ in range(n):
                    element, mass, x, y, z = fields()
                    atoms.append(ELEMENTS.index(element.capitalize()))
                    masses.append(float(mass))
                    points.append([float(x), float(y), float(z)])
            elif tag == "$vibrational_frequencies":
                n = dimension()
                reported = []
                for i in range(n):
                    index, value = fields()
                    if int(index) != i:
                        raise ValueError("índice de frequência ORCA inconsistente")
                    reported.append(float(value))
    if not signature or atoms is None or matrix is None or matrix.shape != (3 * len(atoms),) * 2:
        raise ValueError("geometria, massas ou Hessiana ORCA ausentes ou incompatíveis")
    field = ForceConstants(
        np.asarray(atoms), np.asarray(points) * BOHR_ANGSTROM, matrix, np.asarray(masses), "ORCA:$atoms"
    )
    return field, reported
