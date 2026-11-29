"""Run Critic2 on a molecular density in an isolated local directory."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic

import numpy as np

from ..io.wavefunction import BOHR_ANGSTROM, DENSITY_HEADER, read_cube


def critical_points(report, calc):
    """Translate the Critic2 molecular cell coordinates into the original Cartesian frame."""
    structure = report["structure"]
    if report["units"] != "bohr" or structure["is_molecule"] is not True or report["field"]["type"] != "grid":
        raise ValueError("É necessário um relatório molecular Critic2 em bohr para um campo em grade.")
    shift = np.asarray(structure["molecule_centering_vector"], dtype=float)
    species = {s["id"]: s["atomic_number"] for s in structure["species"]}
    atoms = sorted(structure["cell_atoms"], key=lambda a: a["id"])
    if not np.array_equal([species[a["species"]] for a in atoms], calc.atomic_numbers):
        raise ValueError("A lista de átomos do Critic2 diverge da densidade.")
    xyz = (np.array([a["cartesian_coordinates"] for a in atoms]) + shift) * BOHR_ANGSTROM
    if not np.allclose(xyz, calc.coords_angstrom[0], atol=2e-5, rtol=0):
        raise ValueError("Não foi possível reconciliar as coordenadas do Critic2 com a molécula.")
    points = report["critical_points"]
    unique = {p["id"]: p for p in points["nonequivalent_cps"]}
    rows = []
    for site in points["cell_cps"]:
        cp = unique[site["nonequivalent_id"]]
        loc = (np.asarray(site["cartesian_coordinates"]) + shift) * BOHR_ANGSTROM
        if not np.isfinite([*loc, cp["field"], cp["laplacian"], cp["gradient_norm"]]).all():
            raise ValueError("Relatório com valores não finitos.")
        rows.append((site["id"], site["rank"], site["signature"], *loc,
                     cp["field"], cp["laplacian"], cp["gradient_norm"]))
    if not rows:
        raise ValueError("O Critic2 não relatou pontos críticos.")
    return rows


def run_critic2(executable, calc, *, cancel=None, timeout=180):
    from hashlib import sha256

    binary = Path(executable).resolve(strict=True)
    grid = calc.volume
    if grid is None or grid.comments[0] != DENSITY_HEADER or np.min(grid.values) < 0:
        raise ValueError("Abra uma densidade eletrônica molecular total identificada em e/bohr³.")
    if grid.values.size > 2_000_000:
        raise ValueError("Limite validado de dois milhões de nós para o Critic2.")
    if not binary.is_file() or not os.access(binary, os.X_OK):
        raise ValueError("Selecione um executável local do Critic2.")
    with TemporaryDirectory(prefix="lqcviw-critic2-") as tmp:
        root = Path(tmp)
        source = root / "density.cube"
        shutil.copyfile(calc.source, source)
        checked = read_cube(source, cancel=cancel)
        if (checked.comments != grid.comments or not np.array_equal(checked.values, grid.values)
                or not np.array_equal(checked.origin_angstrom, grid.origin_angstrom)
                or not np.array_equal(checked.axes_angstrom, grid.axes_angstrom)
                or [z for z, _ in checked.atoms] != calc.atomic_numbers.tolist()
                or not np.array_equal([pt for _, pt in checked.atoms], calc.coords_angstrom[0])):
            raise ValueError("O arquivo da densidade mudou. Reabra o CUBE.")
        del checked
        with source.open("rb") as stream:
            digest = sha256()
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        (root / "run.cri").write_text("molecule density.cube\nload density.cube\nreference 1\nauto\ncpreport result.json\nend\n")
        env = {**os.environ, "OMP_NUM_THREADS": "1"}
        if cancel:
            cancel.check()
        with subprocess.Popen([str(binary), "run.cri", "out.txt"], cwd=root, env=env,
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as proc:
            deadline = monotonic() + timeout
            try:
                while proc.poll() is None:
                    if cancel:
                        cancel.check()
                    if monotonic() >= deadline:
                        raise ValueError("Critic2 excedeu o tempo máximo.")
                    try:
                        proc.wait(.15)
                    except subprocess.TimeoutExpired:
                        pass
            finally:
                if proc.poll() is None:
                    proc.kill()
        output = root / "out.txt"
        result = root / "result.json"
        if proc.returncode or not result.is_file() or not output.is_file():
            raise ValueError("Critic2 terminou sem um relatório de pontos críticos.")
        if result.stat().st_size > 32_000_000 or output.stat().st_size > 32_000_000:
            raise ValueError("Relatório do Critic2 excede 32 MB.")
        log = output.read_text(errors="replace")
        version = re.search(r"critic2[^\n]*?, version ([\w.\-]+)", log, re.I)
        if not version or "CRITIC2 ended successfully" not in log:
            raise ValueError("O relatório não confirma o término e a versão do Critic2.")
        report = json.loads(result.read_text())
        rows = critical_points(report, calc)
        return {"rows": rows, "report": report, "version": version.group(1), "sha256": digest.hexdigest(),
                "file": Path(calc.source).name, "log": log}
