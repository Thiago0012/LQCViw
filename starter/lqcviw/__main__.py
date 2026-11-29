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
    parser.add_argument(
        "--job",
        type=int,
        help="execução independente em output Gaussian/ORCA concatenado (índice a partir de 1)",
    )
    parser.add_argument(
        "--normal-modes", action="store_true", help="derivar modos a partir da Hessiana cartesiana do FCHK"
    )
    parser.add_argument(
        "--masses", nargs="+", type=float, metavar="U", help="massas isotópicas em u na ordem atômica do FCHK"
    )
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument(
        "--vib-thermo",
        type=float,
        metavar="K",
        help="contribuição vibracional harmônica a uma temperatura explícita",
    )
    actions.add_argument(
        "--perceive-bonds",
        type=int,
        metavar="CARGA",
        help="inferir ordens e cargas formais no último quadro de molécula isolada de camada fechada com H explícitos",
    )
    actions.add_argument("--abp", choices=("auto", "geometry", "legacy"),
                         help="pares, distâncias e origem da percepção no quadro escolhido")
    parser.add_argument("--frame", type=int, help="quadro de --abp, a partir de 1 (padrão: último)")
    actions.add_argument("--hkl", nargs=3, type=int, help="espaçamento interplanar em Å (POSCAR)")
    actions.add_argument("--charges", metavar="ESQUEMA", help="cargas atômicas extraídas")
    actions.add_argument(
        "--rdf",
        nargs=3,
        metavar=("ESPÉCIE_A", "ESPÉCIE_B", "RAIO_Å"),
        help="g_AB(r) em célula periódica 3D, inclusive triclínica",
    )
    parser.add_argument("--bins", type=int, help="número de intervalos de --rdf (padrão 80)")
    actions.add_argument(
        "--msd-unwrapped",
        action="store_true",
        help="MSD em Å² relativo ao primeiro quadro; requer trajetória já desembrulhada",
    )
    actions.add_argument("--path-length", action="store_true", help="comprimento cartesiano cumulativo em Å")
    actions.add_argument(
        "--cube-iso", type=float, metavar="ISOVALOR", help="exportar isosuperfície CUBE em VTP"
    )
    actions.add_argument(
        "--nci-density", action="store_true", help="CSV de NCI para densidade CUBE em e/bohr³"
    )
    actions.add_argument("--formchk", metavar="EXECUTÁVEL", help="converter CHK local para FCHK")
    actions.add_argument(
        "--spin-density-integral", action="store_true", help="integrar CUBE de densidade de spin em e/bohr³"
    )
    actions.add_argument(
        "--density-integral",
        action="store_true",
        help="integrar densidade eletrônica CUBE (e/bohr³) por trapézios",
    )
    actions.add_argument(
        "--molden-spin-density",
        action="store_true",
        help="exportar densidade de spin α−β de um Molden irrestrito",
    )
    actions.add_argument(
        "--molden-density", action="store_true", help="exportar densidade total a partir das ocupações Molden"
    )
    actions.add_argument(
        "--molden-mep", type=int, metavar="CARGA",
        help="exportar o potencial eletrostático de um Molden de todos os elétrons em Eh/e",
    )
    actions.add_argument(
        "--molden-orbital",
        type=int,
        metavar="N",
        help="orbital Molden a exportar em CUBE (índice a partir de 1)",
    )
    parser.add_argument("--spin", choices=("alpha", "beta"), help="canal do orbital Molden (padrão alpha)")
    parser.add_argument(
        "--grid-points", type=int, metavar="N", help="pontos por eixo do CUBE orbital (padrão 64)"
    )
    parser.add_argument(
        "--neb-images",
        type=int,
        help="ler a última banda ASE .traj com este número de imagens, incluindo extremos",
    )
    parser.add_argument("--output", type=Path, help="arquivo de saída para as opções de exportação")
    options = parser.parse_args(argv)
    if options.bins is not None and options.rdf is None:
        parser.error("--bins requer --rdf")
    if options.molden_orbital is None and options.spin is not None:
        parser.error("--spin requer --molden-orbital")
    density = options.molden_density or options.molden_spin_density
    molden = density or options.molden_orbital is not None or options.molden_mep is not None
    if options.grid_points is not None and not molden:
        parser.error("--grid-points requer exportação Molden")
    export = (
        molden
        or options.cube_iso is not None
        or options.nci_density
        or options.formchk is not None
    )
    if export != (options.output is not None):
        parser.error(
            "use --output junto com --cube-iso, --nci-density, --molden-orbital, --molden-density, "
            "--molden-spin-density, --molden-mep ou --formchk"
        )
    if options.masses is not None and not options.normal_modes:
        parser.error("--masses requer --normal-modes")
    if options.frame is not None and not options.abp:
        parser.error("--frame requer --abp")
    integral = options.density_integral or options.spin_density_integral
    if options.normal_modes and (export or integral or options.job is not None):
        parser.error("--normal-modes requer uma Hessiana FCHK")
    if options.job is not None and (export or integral):
        parser.error("--job aplica-se à leitura de outputs Gaussian/ORCA")
    try:
        if export:
            return export_file(options)
        if integral:
            from .analysis.electronic import integrate_density
            from .io.wavefunction import read_cube

            electrons = integrate_density(read_cube(options.path), signed=options.spin_density_integral)
            print(
                json.dumps(
                    {
                        "source": str(options.path),
                        (
                            "integrated_spin_excess"
                            if options.spin_density_integral
                            else "integrated_electrons"
                        ): electrons,
                        "method": "finite-box trapezoidal integration",
                    }
                )
            )
            return 0
        masses = (options.masses or []) if options.normal_modes else None
        calculation = load(
            options.path, source_job=options.job, hessian_masses=masses, neb_images=options.neb_images
        )
        result = {
            "source": calculation.source,
            "engine": calculation.engine,
            "atoms": len(calculation.atomic_numbers),
            "frames": len(calculation.coords_angstrom),
            "status": calculation.status,
            "properties": calculation.properties,
            "metadata": calculation.metadata,
        }
        if options.vib_thermo is not None:
            from .analysis.thermo import vibrational_thermo

            frequencies = calculation.properties.get("vibfreqs", {}).get("value", [])
            result["harmonic_vibrational_thermo"] = vibrational_thermo(frequencies, options.vib_thermo)
        if options.abp:
            from .model.abp import pair_report

            index = options.frame if options.frame is not None else len(calculation.coords_angstrom)
            if not 1 <= index <= len(calculation.coords_angstrom):
                raise ValueError("quadro fora da trajetória")
            result["abp"] = pair_report(calculation, index - 1, options.abp)
        if options.perceive_bonds is not None:
            from .model.connectivity import perceive_bond_orders

            result["bond_perception"] = perceive_bond_orders(
                calculation, len(calculation.coords_angstrom) - 1, options.perceive_bonds
            )
        if options.hkl:
            result["spacing_angstrom"] = plane_spacing(calculation.metadata["cell_angstrom"], options.hkl)
        if options.charges:
            result["charges_e"] = atomic_charges(calculation, options.charges)
        if options.rdf:
            from .analysis.dynamics import pair_rdf
            from .io.xyz import ELEMENTS

            a, b, radius = options.rdf
            r, g = pair_rdf(
                calculation,
                ELEMENTS.index(a),
                ELEMENTS.index(b),
                float(radius),
                80 if options.bins is None else options.bins,
            )
            result["rdf"] = {
                "species": [a, b],
                "radius_angstrom": r.tolist(),
                "g_ab": g.tolist(),
                "normalization": "eligible ordered pairs, exact spherical shell volume, mean over frames",
            }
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
        if options.molden_density or options.molden_spin_density:
            from .analysis.electronic import molden_density

            points = 96 if options.grid_points is None else options.grid_points
            count, trace = molden_density(
                options.path, output, points, spin_density=options.molden_spin_density
            )
            os.link(output, options.output)
            label = "Nα−Nβ" if options.molden_spin_density else "Nα+Nβ"
            print(f"{label} = {count:g}, tr(PS) = {trace:.8f}")
            return 0
        if options.molden_mep is not None:
            from .analysis.electronic import molden_mep

            points = 64 if options.grid_points is None else options.grid_points
            molden_mep(options.path, output, options.molden_mep, points=points)
            os.link(output, options.output)
            print("Potencial eletrostático molecular em Eh/e")
            return 0
        if options.molden_orbital is not None:
            from .analysis.electronic import molden_orbital

            points = 64 if options.grid_points is None else options.grid_points
            norm = molden_orbital(
                options.path, output, options.molden_orbital, options.spin or "alpha", points
            )
            os.link(output, options.output)
            print(f"Orbital {options.molden_orbital} ({options.spin or 'alpha'}), CᵀSC = {norm:.8f}")
            return 0
        grid = read_cube(options.path)
        if options.nci_density:
            from .analysis.topology import nci_samples
            from .io.wavefunction import DENSITY_HEADER, FIELD_QUANTITIES

            if grid.comments[0] in FIELD_QUANTITIES and grid.comments[0] != DENSITY_HEADER:
                raise ValueError("NCI requer um CUBE de densidade eletrônica total")
            x, y = nci_samples(grid)
            np.savetxt(
                output,
                np.column_stack((x, y)),
                delimiter=",",
                header="sign_lambda2_rho_e_per_bohr3,reduced_density_gradient",
                comments="",
            )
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
