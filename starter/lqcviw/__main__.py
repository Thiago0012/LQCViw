"""Command-line readers, analyses and exports."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

from .analysis.crystals import plane_spacing
from .analysis.dynamics import mean_square_displacement
from .analysis.optimization import convergence_series
from .analysis.populations import atomic_charges
from .analysis.reaction import cartesian_path
from .analysis.thermo import relative_eh
from .io.registry import load


def main(argv=None):
    parser = argparse.ArgumentParser(description="LQCViw · análise local de química computacional")
    parser.add_argument("path", type=Path)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--perceive-bonds", type=int, metavar="CARGA", help="inferir ordens e cargas formais no último quadro de molécula isolada de camada fechada com H explícitos")
    actions.add_argument("--hkl", nargs=3, type=int, help="espaçamento interplanar em Å (POSCAR)")
    actions.add_argument("--charges", metavar="ESQUEMA", help="cargas atômicas extraídas")
    actions.add_argument("--msd-unwrapped", action="store_true", help="MSD em Å² relativo ao primeiro quadro; requer trajetória já desembrulhada")
    actions.add_argument("--path-length", action="store_true", help="comprimento cartesiano cumulativo em Å")
    actions.add_argument("--cube-iso", type=float, metavar="ISOVALOR", help="exportar isosuperfície CUBE em VTP")
    actions.add_argument("--nci-density", action="store_true", help="CSV de NCI para densidade CUBE em e/bohr³")
    actions.add_argument("--formchk", metavar="EXECUTÁVEL", help="converter CHK local para FCHK")
    actions.add_argument("--molden-orbital", type=int, metavar="N", help="orbital Molden a exportar em CUBE (índice a partir de 1)")
    parser.add_argument("--spin", choices=("alpha", "beta"), help="canal do orbital Molden (padrão alpha)")
    parser.add_argument("--grid-points", type=int, metavar="N", help="pontos por eixo do CUBE orbital (padrão 64)")
    parser.add_argument("--output", type=Path, help="arquivo de saída para as opções de exportação")
    options = parser.parse_args(argv)
    if options.molden_orbital is None and (options.spin is not None or options.grid_points is not None):
        parser.error("--spin e --grid-points requerem --molden-orbital")
    export = options.molden_orbital is not None or options.cube_iso is not None or options.nci_density or options.formchk is not None
    if export != (options.output is not None):
        parser.error("use --output junto com --cube-iso, --nci-density, --molden-orbital ou --formchk")
    try:
        if export:
            return export_file(options)
        calculation = load(options.path)
        result = {
            "source": calculation.source, "engine": calculation.engine,
            "atoms": len(calculation.atomic_numbers), "frames": len(calculation.coords_angstrom),
            "status": calculation.status, "properties": calculation.properties,
            "metadata": calculation.metadata,
        }
        if options.perceive_bonds is not None:
            from .model.connectivity import perceive_bond_orders
            result["bond_perception"] = perceive_bond_orders(calculation, len(calculation.coords_angstrom)-1, options.perceive_bonds)
        if options.hkl:
            result["spacing_angstrom"] = plane_spacing(calculation.metadata["cell_angstrom"], options.hkl)
        if options.charges:
            result["charges_e"] = atomic_charges(calculation, options.charges)
        if options.msd_unwrapped:
            result["msd_angstrom2"] = mean_square_displacement(calculation.coords_angstrom).tolist()
        if options.path_length:
            result["cartesian_path_angstrom"] = cartesian_path(calculation.coords_angstrom).tolist()
        if "conformerenergies" in calculation.properties:
            values = calculation.properties["conformerenergies"]["value"]
            result["relative_energy_kcal_mol"] = relative_eh(values, int(np.argmin(values))).tolist()
        if convergence_series(calculation):
            result["convergence_criteria"] = len(calculation.properties["geotargets"]["value"])
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    except (ImportError, OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        parser.exit(2, f"LQCViw: {error}\n")
    return 0


def export_file(options):
    from tempfile import TemporaryDirectory
    import os
    from .io.wavefunction import read_cube

    if options.output.exists():
        raise FileExistsError(options.output)
    if options.formchk is not None:
        from .integrations.process import convert_checkpoint
        convert_checkpoint(options.formchk, options.path, options.output)
        return 0
    with TemporaryDirectory(dir=options.output.parent) as scratch:
        output = Path(scratch) / "result"
        if options.molden_orbital is not None:
            from .analysis.electronic import molden_orbital
            points = 64 if options.grid_points is None else options.grid_points
            norm = molden_orbital(options.path, output, options.molden_orbital, options.spin or "alpha", points)
            os.link(output, options.output)
            print(f"Orbital {options.molden_orbital} ({options.spin or 'alpha'}), CᵀSC = {norm:.8f}")
            return 0
        grid = read_cube(options.path)
        if options.nci_density:
            from .analysis.topology import nci_samples
            x, y = nci_samples(grid)
            np.savetxt(output, np.column_stack((x, y)), delimiter=",",
                       header="sign_lambda2_rho_e_per_bohr3,reduced_density_gradient", comments="")
        else:
            from vtkmodules.vtkIOXML import vtkXMLPolyDataWriter
            from .render.volumes import isosurface
            mesh = isosurface(grid, options.cube_iso)
            if not mesh.GetNumberOfPoints():
                raise ValueError("o isovalor solicitado não cruza o campo")
            writer = vtkXMLPolyDataWriter()
            writer.SetFileName(str(output))
            writer.SetInputData(mesh)
            if not writer.Write() or writer.GetErrorCode():
                raise OSError("falha ao exportar a malha")
        os.link(output, options.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
