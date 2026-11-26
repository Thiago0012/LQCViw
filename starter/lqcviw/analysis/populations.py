"""Read population schemes reported by a computational engine."""

def atomic_charges(calculation, scheme):
    values = calculation.properties.get("atomcharges", {}).get("value", {})
    if scheme not in values:
        raise ValueError(f"esquema de cargas indisponível: {scheme}")
    if len(values[scheme]) != len(calculation.atom_ids):
        raise ValueError("cargas não correspondem à geometria")
    return dict(zip(map(int, calculation.atom_ids), values[scheme]))
