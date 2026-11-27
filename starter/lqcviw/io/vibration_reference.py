"""Verify the frame and atom order of the normal modes returned by cclib."""

import re

import numpy as np

from .reaction_paths import number
from .xyz import ELEMENTS


_GAUSSIAN_FREQ = re.compile(r"^\s*Frequencies\s+(---?)\s+(.*)$")
_ORCA_FREQ = re.compile(r"^\s*(\d+):\s+(\S+)\s+cm\*\*-1\b")


def frame_for_modes(path, data, *, orca, standard, cancel=None):
    """Return the frame printed with a matching frequency and displacement block."""
    expected = np.asarray(data.vibdisps)
    if expected.shape != (len(data.vibfreqs), len(data.atomnos), 3) or not expected.size:
        return None, "Quantidade de vetores incompatível com as frequências ou com a ordem atômica."
    with path.open(encoding="utf8", errors="replace") as source:

        def lines():
            for i, line in enumerate(source):
                if cancel and i % 1024 == 0:
                    cancel.check()
                yield line

        try:
            matches = (
                _orca_blocks(lines(), data, expected)
                if orca
                else _gaussian_blocks(lines(), data, expected, standard)
            )
        except (ValueError, StopIteration, IndexError):
            return None, "Tabela de modos truncada ou ordem atômica incompatível."
    if not matches:
        return None, "O arquivo não confirma a geometria e os vetores da mesma etapa vibracional."
    if any(not np.allclose(matches[0], other, rtol=0, atol=1.1e-5) for other in matches[1:]):
        return None, "Os mesmos modos correspondem a mais de uma geometria; abra a etapa vibracional isolada."
    for i in range(len(data.atomcoords) - 1, -1, -1):
        if np.allclose(data.atomcoords[i], matches[0], rtol=0, atol=1.1e-5):
            return i, None
    return None, "A geometria impressa com os modos não corresponde aos quadros importados."


def _coordinates(lines, numbers, orca):
    for _ in range(1 if orca else 4):
        next(lines)
    coords = []
    for index, z in enumerate(numbers, 1):
        row = next(lines).split()
        if orca:
            if len(row) != 4 or row[0] != ELEMENTS[z]:
                raise ValueError("atom order")
        elif len(row) != 6 or int(row[0]) != index or int(row[1]) != z:
            raise ValueError("atom order")
        coords.append(list(map(number, row[-3:])))
    return np.asarray(coords)


def _gaussian_vectors(lines, numbers, width, high_precision):
    rows = []
    for index, z in enumerate(numbers, 1):
        if high_precision:
            for axis in range(1, 4):
                row = next(lines).split()
                if len(row) != width + 3 or list(map(int, row[:3])) != [axis, index, z]:
                    raise ValueError("mode order")
                rows.append(list(map(number, row[3:])))
        else:
            row = next(lines).split()
            if len(row) != width * 3 + 2 or list(map(int, row[:2])) != [index, z]:
                raise ValueError("mode order")
            rows.extend(np.asarray(list(map(number, row[2:]))).reshape(width, 3).T)
    return np.asarray(rows).T.reshape(width, len(numbers), 3)


def _gaussian_blocks(lines, data, expected, standard):
    header = "Standard orientation:" if standard else "Input orientation:"
    geometry = reference = frequencies = None
    matches = []
    count = 0
    valid = True
    high_precision = False

    def complete_block():
        if reference is not None and valid and count == len(expected):
            matches.append(reference)

    for line in lines:
        content = line.strip()
        if "Proceeding to internal job step" in line or line.lstrip().startswith(
            "Entering Gaussian System, Link 0="
        ):
            complete_block()
            geometry = reference = frequencies = None
            count = 0
        elif content == header:
            complete_block()
            geometry = _coordinates(lines, data.atomnos, False)
            reference = frequencies = None
            count = 0
        elif content.startswith("Harmonic frequencies (cm**-1)"):
            complete_block()
            reference, frequencies, count, valid = geometry, None, 0, True
        elif reference is not None:
            freq = _GAUSSIAN_FREQ.match(line)
            if freq:
                high_precision = freq[1] == "---"
                frequencies = list(map(number, freq[2].split()))
            elif frequencies is not None and content.split()[:3] in (
                ["Atom", "AN", "X"],
                ["Coord", "Atom", "Element:"],
            ):
                length = len(frequencies)
                vectors = _gaussian_vectors(lines, data.atomnos, length, high_precision)
                if count + length > len(expected) or not (
                    np.allclose(data.vibfreqs[count : count + length], frequencies, rtol=0, atol=0.0006)
                    and np.allclose(expected[count : count + length], vectors, rtol=0, atol=1e-7)
                ):
                    valid = False
                count += length
                frequencies = None
    complete_block()
    return matches


def _orca_modes(lines, size, expected):
    line = next(lines)
    while line.split() != [str(i) for i in range(min(size, 6))]:
        if line.strip() in {"IR SPECTRUM", "VIBRATIONAL FREQUENCIES", "CARTESIAN COORDINATES (ANGSTROEM)"}:
            raise ValueError("mode header")
        line = next(lines)
    skip = size - len(expected)
    for i in range(0, size, 6):
        width = min(6, size - i)
        if i and list(map(int, next(lines).split())) != list(range(i, i + width)):
            raise ValueError("mode order")
        columns = []
        for row_id in range(size):
            row = next(lines).split()
            if len(row) != width + 1 or int(row[0]) != row_id:
                raise ValueError("mode order")
            columns.append(list(map(number, row[1:])))
        first = max(0, skip - i)
        if first < width:
            block = np.asarray(columns).T[first:].reshape(-1, size // 3, 3)
            if not np.allclose(block, expected[i + first - skip : i + width - skip], rtol=0, atol=1e-7):
                return False
    return True


def _orca_blocks(lines, data, expected):
    geometry = reference = None
    frequencies = []
    matches = []
    size = 3 * len(data.atomnos)
    for line in lines:
        content = line.strip()
        if content == "CARTESIAN COORDINATES (ANGSTROEM)":
            geometry = _coordinates(lines, data.atomnos, True)
            reference = None
        elif content == "VIBRATIONAL FREQUENCIES":
            reference, frequencies = geometry, []
        elif reference is not None:
            match = _ORCA_FREQ.match(line)
            if match and int(match[1]) == len(frequencies):
                frequencies.append(number(match[2]))
            elif content == "NORMAL MODES":
                if (
                    len(frequencies) == size
                    and np.allclose(frequencies[-len(expected) :], data.vibfreqs, rtol=0, atol=1e-8)
                    and _orca_modes(lines, size, expected)
                ):
                    matches.append(reference)
                reference = None
    return matches
