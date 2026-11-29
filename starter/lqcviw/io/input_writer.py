"""Write a standalone Cartesian XYZ file for an edited structure."""

from .xyz import ELEMENTS


def write_xyz(path, calculation, frame):
    with open(path, "w", encoding="ascii") as stream:
        stream.write(
            f"{len(calculation.atom_ids)}\nLQCViw | Cartesian coordinates in angstrom\n"
        )
        for number, xyz in zip(
            calculation.atomic_numbers, calculation.coords_angstrom[frame]
        ):
            stream.write(
                f"{ELEMENTS[number]:2s} " + " ".join(f"{v:.12g}" for v in xyz) + "\n"
            )


def write_input(path, draft, engine, method=""):
    """Write molecular single-point inputs. The method line is explicitly supplied by the user."""
    from pathlib import Path

    if not draft.numbers or draft.charge is None or draft.multiplicity is None:
        raise ValueError(
            "Defina a estrutura, carga e multiplicidade antes da exportação."
        )
    draft.with_state(draft.charge, draft.multiplicity)
    method = method.strip()
    if engine in ("Gaussian", "ORCA") and (
        not method or any(c in method for c in "\r\n")
    ):
        raise ValueError("Informe uma linha de método e base.")
    coords = "\n".join(
        f"{ELEMENTS[z]:2s} {x: .10f} {y: .10f} {v: .10f}"
        for z, (x, y, v) in zip(draft.numbers, draft.positions)
    )
    if engine == "Gaussian":
        out = (
            f"# {method}\n\nLQCViw\n\n{draft.charge} {draft.multiplicity}\n{coords}\n\n"
        )
    elif engine == "ORCA":
        out = f"! {method}\n\n* xyz {draft.charge} {draft.multiplicity}\n{coords}\n*\n"
    elif engine == "xTB":
        # Native Turbomole coord format accepted by xTB. $coord uses Bohr by default.
        from ase.units import Bohr

        lines = [
            f"{x / Bohr:.12f} {y / Bohr:.12f} {v / Bohr:.12f} {ELEMENTS[z].lower()}"
            for z, (x, y, v) in zip(draft.numbers, draft.positions)
        ]
        out = f"$coord\n" + "\n".join(lines) + f"\n$end\n"
        # xTB takes total charge and unpaired electrons through the command line.
    else:
        raise ValueError("Programa de cálculo desconhecido.")
    Path(path).write_text(out, encoding="ascii")


def write_mol(path, draft):
    from pathlib import Path

    if not draft.numbers or max(len(draft.numbers), len(draft.bonds)) > 999:
        raise ValueError("V2000 requer 1 a 999 átomos e até 999 ligações.")
    if any(order not in (1, 2, 3, 4) for a, b, order in draft.bonds):
        raise ValueError(
            "Defina as ordens formais para salvar em MOL. XYZ conserva a geometria."
        )
    lines = [
        "LQCViw",
        "  LQCViw          3D",
        "",
        f"{len(draft.numbers):3}{len(draft.bonds):3}  0  0  0  0            999 V2000",
    ]
    for z, xyz in zip(draft.numbers, draft.positions):
        fields = [f"{v:10.4f}" for v in xyz]
        if any(len(field) != 10 for field in fields):
            raise ValueError("Coordenada fora da largura suportada pelo V2000.")
        lines.append("".join(fields) + f" {ELEMENTS[z]:<3} 0  0")
    lines.extend(f"{a + 1:3}{b + 1:3}{int(order):3}  0" for a, b, order in draft.bonds)
    charges = [(i + 1, q) for i, q in enumerate(draft.charges) if q]
    for k in range(0, len(charges), 8):
        group = charges[k : k + 8]
        lines.append(f"M  CHG{len(group):3}" + "".join(f"{i:4}{q:4}" for i, q in group))
    Path(path).write_text("\n".join(lines + ["M  END", ""]), encoding="ascii")
