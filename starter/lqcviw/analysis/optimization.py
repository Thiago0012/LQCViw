"""Optimization data with explicit attribute and unit semantics."""

def convergence_series(calculation):
    values = calculation.properties.get("geovalues", {}).get("value")
    targets = calculation.properties.get("geotargets", {}).get("value")
    if not values or not targets or any(len(row) != len(targets) for row in values):
        return None
    return values, targets
