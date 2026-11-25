"""Read one MDL V2000 connection table, retaining explicit bond orders."""
from pathlib import Path

from .xyz import ELEMENTS
from ..model.records import Calculation


def read_mol(path, *, cancel=None, progress=None):
    with Path(path).open(encoding="utf-8", errors="replace") as source:
        title = source.readline().strip()
        source.readline()
        source.readline()
        counts = source.readline()
        if "V2000" not in counts:
            raise ValueError("formato esperado: MOL/SDF V2000")
        n, m = int(counts[:3]), int(counts[3:6])
        if n < 1 or m < 0:
            raise ValueError("contagens MOL inválidas")
        numbers, positions, bonds = [], [], []
        for _ in range(n):
            if cancel:
                cancel.check()
            row = source.readline()
            positions.append([float(row[i:i+10]) for i in (0, 10, 20)])
            numbers.append(ELEMENTS.index(row[31:34].strip().capitalize()))
        for _ in range(m):
            if cancel:
                cancel.check()
            row = source.readline()
            a, b, order = (int(row[i:i+3]) for i in (0, 3, 6))
            if not (1 <= a <= n and 1 <= b <= n and a != b and 1 <= order <= 4):
                raise ValueError("ligação V2000 inválida ou de consulta")
            bonds.append((a - 1, b - 1, order))
        ended = False
        for line in source:
            if cancel:
                cancel.check()
            if line.startswith("M  END"):
                ended = True
            if line.rstrip() == "$$$$":
                if any(rest.strip() for rest in source):
                    raise ValueError("SDF com múltiplas moléculas exige seleção prévia")
                break
        if not ended:
            raise ValueError("arquivo MOL incompleto")
    return Calculation(str(path), "MDL V2000", numbers, [positions],
                       metadata={"title": title, "parser": "lqcviw.mol"}, bonds=tuple(bonds))
