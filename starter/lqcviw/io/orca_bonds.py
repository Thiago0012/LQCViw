"""Read thresholded ORCA Mayer indices only for uniquely identified geometries."""
from hashlib import sha256
import re
import numpy as np

from .reaction_paths import _NUMBER, number
from .vibration_reference import _coordinates
from .xyz import ELEMENTS

_HEADER = re.compile(r"\s*Mayer bond orders larger than\s+(" + _NUMBER + r")\s*")
_PAIR = re.compile(r"B\(\s*(\d+)\s*-\s*([A-Za-z]+)\s*,\s*(\d+)\s*-\s*([A-Za-z]+)\s*\)\s*:\s*(" + _NUMBER + r")")


def _key(coords):
    # The imported ORCA frames and printed table use the same decimal coordinates.
    return sha256((np.asarray(coords, dtype="<f8") + 0.).tobytes()).digest()


def _table(lines, numbers):
    pairs = {}
    for line in lines:
        if not line.strip():
            return [(a, b, v) for (a, b), v in sorted(pairs.items())] if pairs else None
        if not _PAIR.search(line) or _PAIR.sub("", line).strip():
            return None
        for first, symbol_a, second, symbol_b, raw in _PAIR.findall(line):
            a, b, value = int(first), int(second), number(raw)
            key = tuple(sorted((a, b)))
            if (max(a, b) >= len(numbers) or a == b or key in pairs or not np.isfinite(value)
                    or [symbol_a, symbol_b] != [ELEMENTS[numbers[a]], ELEMENTS[numbers[b]]]):
                return None
            pairs[key] = value
    return None  # No terminator in a truncated output.


def read_mayer(path, numbers, frames, cancel=None):
    lookup = {}
    for i, xyz in enumerate(frames):
        key = _key(xyz)
        lookup[key] = i if key not in lookup else None
    result, ambiguous = {}, set()
    with path.open(encoding="utf8", errors="replace") as stream:
        def checked():
            for idx, line in enumerate(stream):
                if cancel and idx % 1024 == 0:
                    cancel.check()
                yield line
        lines = checked()
        frame = None
        for line in lines:
            if line.strip() == "CARTESIAN COORDINATES (ANGSTROEM)":
                try:
                    frame = lookup.get(_key(_coordinates(lines, numbers, True)))
                except (ValueError, IndexError, StopIteration):
                    frame = None
            elif frame is not None and (header := _HEADER.fullmatch(line)):
                threshold = number(header[1])
                pairs = _table(lines, numbers)
                record = {"threshold": threshold, "pairs": pairs}
                if not pairs or not np.isfinite(threshold) or (frame in result and result[frame] != record):
                    ambiguous.add(frame)
                else:
                    result[frame] = record
    return {i: record for i, record in result.items() if i not in ambiguous}
