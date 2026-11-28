"""Read the thresholded WBO listing of an xTB final single-point calculation."""
import math
import re
from .xyz import ELEMENTS

_CUTOFF = re.compile(rb"largest \(>([0-9.]+)\) Wiberg bond orders for each atom")


def final_wbo(stream, numbers, cancel=None):
    match = _CUTOFF.fullmatch(stream.readline().strip())
    if not match:
        return None
    if stream.readline().strip() or not re.fullmatch(rb"-+", stream.readline().strip()):
        return None
    if b"#   Z sym" not in stream.readline() or not re.fullmatch(rb"-+", stream.readline().strip()):
        return None
    pairs = {}
    n = len(numbers)
    try:
        for i, z in enumerate(numbers):
            if cancel:
                cancel.check()
            line = stream.readline().split()
            if (len(line) < 5 or line[4] != b"--" or (len(line)-5) % 3
                    or int(line[0]) != i+1 or int(line[1]) != z or line[2].decode() != ELEMENTS[z]):
                return None
            seen = set()
            for k in range(5, len(line), 3):
                j = int(line[k]) - 1
                if not 0 <= j < n or i == j or j in seen or line[k+1].decode() != ELEMENTS[numbers[j]]:
                    return None
                seen.add(j)
                value = float(line[k+2])
                key = tuple(sorted((i, j)))
                if not math.isfinite(value) or pairs.get(key, value) != value:
                    return None
                pairs[key] = value
        ending = stream.readline().strip()
        if not ending or ending.strip(b"-"):
            return None
        return {"pairs": [(i, j, v) for (i, j), v in sorted(pairs.items())], "threshold": float(match[1])}
    except (ValueError, UnicodeError):
        return None
