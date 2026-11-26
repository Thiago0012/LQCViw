"""Relative electronic energies in kcal/mol from a common Eh reference."""

import numpy as np

KCAL_PER_EH = 627.509474063


def relative_eh(values, reference=0):
    energies = np.asarray(values, dtype=float)
    return (energies - energies[reference]) * KCAL_PER_EH


def vibrational_thermo(frequencies, temperature):
    """Harmonic vibrational contribution per mole for strictly positive wavenumbers."""
    from scipy.constants import R, h, c, k

    wavenumbers = np.asarray(frequencies, dtype=float)
    if (
        wavenumbers.ndim != 1
        or not wavenumbers.size
        or not np.isfinite(wavenumbers).all()
        or (wavenumbers <= 0).any()
        or not np.isfinite(temperature)
        or temperature <= 0
    ):
        raise ValueError("a termoquímica vibracional requer modos positivos e temperatura em K > 0")
    theta = h * c * 100 / k * wavenumbers
    x = theta / temperature
    decay = np.exp(-x)
    denominator = -np.expm1(-x)
    mean_quanta = decay / denominator
    zpe = R * theta.sum() / 2
    internal = zpe + R * (theta * mean_quanta).sum()
    entropy = R * (x * mean_quanta - np.log(denominator)).sum()
    cv = R * np.sum((x / denominator) ** 2 * decay)
    return {
        "temperature_K": float(temperature),
        "modes": int(wavenumbers.size),
        "zpe_kJ_mol": float(zpe / 1000),
        "U_vib_kJ_mol": float(internal / 1000),
        "A_vib_kJ_mol": float((internal - temperature * entropy) / 1000),
        "S_vib_J_mol_K": float(entropy),
        "Cv_vib_J_mol_K": float(cv),
    }


def relative_profile(calculations, key, reference, same_protocol):
    """Compare single species under a user-reviewed solvent, ECP and standard-state protocol."""
    from collections import Counter
    from scipy.constants import physical_constants

    if not same_protocol or not 0 <= reference < len(calculations) or len(calculations) < 2:
        raise ValueError("confirme o protocolo e escolha pelo menos dois cálculos com uma referência")
    values, signatures = [], []
    for calc in calculations:
        p, m = calc.properties, calc.metadata
        if calc.status != "normal termination" or m.get("gaussian_internal_steps"):
            raise ValueError("a comparação exige cálculos concluídos de uma única etapa")
        methods = m.get("methods", [])
        if not methods or not m.get("basis_set") or ("DFT" in methods and not m.get("functional")):
            raise ValueError("método, funcional ou base indisponível para comparar")
        identity = [
            Counter(map(int, calc.atomic_numbers)),
            tuple(methods),
            m.get("functional"),
            m["basis_set"],
        ]
        for field in ("solvent_model", "solvent_params", "unrestricted", "ecp"):
            identity.append(m.get(field))
        for field in ("charge", "mult") + (
            ("temperature", "pressure") if key in ("freeenergy", "enthalpy") else ()
        ):
            value = p.get(field, {}).get("value")
            if value is None:
                raise ValueError(f"propriedade necessária para comparação ausente: {field}")
            identity.append(value)
        signatures.append(identity)
        energy = p.get(key, {})
        if (
            key == "scfenergies"
            and energy.get("unit") == "eV"
            and energy.get("value")
            and energy["value"][-1] is not None
        ):
            value = energy["value"][-1] / physical_constants["Hartree energy in eV"][0]
        elif key in ("freeenergy", "enthalpy") and energy.get("unit") == "Eh":
            value = energy.get("value")
        else:
            value = None
        if value is None or not np.isfinite(value):
            raise ValueError("energia requerida indisponível ou com unidade incompatível")
        values.append(value)
    if any(item != signatures[reference] for item in signatures):
        raise ValueError("composição, nível de teoria, carga, spin ou condições termodinâmicas incompatíveis")
    return relative_eh(values, reference)
