"""Read the explicit Gaussian FCHK connection table for its current geometry."""
from pathlib import Path

import numpy as np


def _arrays(path, n, cancel):
    fields = {}
    with Path(path).open(encoding="ascii", errors="replace") as stream:
        for index, line in enumerate(stream):
            if cancel and index % 512 == 0:
                cancel.check()
            name = line[:40].strip()
            if name not in {"MxBond", "NBond", "IBond", "RBond"}:
                continue
            tokens = line[40:].split()
            if name in fields or not tokens or tokens[0] != ("R" if name == "RBond" else "I"):
                raise ValueError("cabeçalho inválido ou repetido")
            if name == "MxBond":
                if len(tokens) != 2:
                    raise ValueError("largura ausente")
                fields[name] = int(tokens[1])
                if not 0 <= fields[name] <= n:
                    raise ValueError("largura de conectividade inválida")
                continue
            if len(tokens) != 3 or tokens[1] != "N=" or "MxBond" not in fields:
                raise ValueError("contagem ausente")
            count = int(tokens[2])
            if count != (n if name == "NBond" else n * fields["MxBond"]) or count > 4_000_000:
                raise ValueError("dimensões incompatíveis")
            out = np.empty(count, dtype=float if name == "RBond" else int)
            filled = 0
            while filled < count:
                if cancel:
                    cancel.check()
                values = stream.readline().replace("D", "E").split()
                if not values or filled + len(values) > count:
                    raise ValueError("tabela incompleta")
                out[filled:filled + len(values)] = values
                filled += len(values)
            fields[name] = out
    return fields


def attach_fchk_connectivity(calc, path, cancel=None):
    if len(calc.coords_angstrom) != 1:
        return calc
    n = len(calc.atom_ids)
    try:
        fields = _arrays(path, n, cancel)
        if not fields:
            return calc
        if set(fields) != {"MxBond", "NBond", "IBond", "RBond"}:
            raise ValueError("tabela parcial")
        width = fields["MxBond"]
        ids = fields["IBond"].reshape(n, width)
        orders = fields["RBond"].reshape(n, width)
        pairs = {}
        for i, count in enumerate(fields["NBond"]):
            if cancel and i % 512 == 0:
                cancel.check()
            if not 0 <= count <= width or ids[i, count:].any() or orders[i, count:].any():
                raise ValueError("preenchimento incompatível")
            for j, order in zip(ids[i, :count] - 1, orders[i, :count]):
                if not 0 <= j < n or i == j or (i, j) in pairs or not np.isfinite(order) or order <= 0:
                    raise ValueError("par ou ordem inválidos")
                pairs[i, j] = float(order)
        if any(pairs.get((j, i)) != value for (i, j), value in pairs.items()):
            raise ValueError("vizinhanças ou ordens não recíprocas")
        calc.bonds = tuple((int(i), int(j), val) for (i, j), val in sorted(pairs.items()) if i < j)
        calc.metadata["bond_origin"] = "FCHK · NBond, IBond, RBond · conectividade armazenada"
    except (ValueError, OverflowError) as error:
        calc.metadata["bond_table_issue"] = f"Conectividade FCHK indisponível: {error}."
    return calc
