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
        charges = []
        explicit_charges = {}
        has_charge_record = False
        for _ in range(n):
            if cancel:
                cancel.check()
            row = source.readline()
            positions.append([float(row[i:i+10]) for i in (0, 10, 20)])
            code = int(row[36:39].strip() or 0)
            if not 0 <= code <= 7:
                raise ValueError("código de carga V2000 inválido")
            charges.append({1: 3, 2: 2, 3: 1, 5: -1, 6: -2, 7: -3}.get(code, 0))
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
            if not ended and line.startswith("M  CHG"):
                fields = line.split()[2:]
                if not fields or len(fields) != 1 + 2 * int(fields[0]):
                    raise ValueError("registro M CHG incompleto")
                has_charge_record = True
                for atom, value in zip(fields[1::2], fields[2::2]):
                    index = int(atom) - 1
                    if not 0 <= index < n or index in explicit_charges:
                        raise ValueError("átomo inválido ou duplicado no registro M CHG")
                    explicit_charges[index] = int(value)
            if line.startswith("M  END"):
                ended = True
            if line.rstrip() == "$$$$":
                if any(rest.strip() for rest in source):
                    raise ValueError("SDF com múltiplas moléculas exige seleção prévia")
                break
        if not ended:
            raise ValueError("arquivo MOL incompleto")
    if has_charge_record:
        charges = [explicit_charges.get(i, 0) for i in range(n)]
    return Calculation(str(path), "MDL V2000", numbers, [positions],
                       metadata={"title": title, "parser": "lqcviw.mol", "formal_charges_e": charges}, bonds=tuple(bonds))
