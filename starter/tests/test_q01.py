from pathlib import Path
import re

import pytest
from cclib.parser.utils import convertor

from lqcviw.core import load


@pytest.mark.parametrize(("name", "attribute", "pattern"), [
    ("Gaussian/basicGaussian16/water_mp2.log", "scfenergies", r"SCF Done:.*?=\s+(-[\d.]+)"),
    ("ORCA/basicORCA5.0/water_mp2.out", "mpenergies", r"FINAL SINGLE POINT ENERGY\s+(-[\d.]+)"),
])
def test_energy_matches_program_output(corpus, name, attribute, pattern):
    path = corpus / name
    expected_eh = float(re.findall(pattern, path.read_text(errors="replace"))[-1])
    calc = load(path)
    value = calc.properties[attribute]["value"][-1]
    if isinstance(value, list):
        value = value[-1]
    assert convertor(value, "eV", "hartree") == pytest.approx(expected_eh, abs=1e-6)
    assert calc.metadata["cclib_version"]
    assert len(calc.atom_ids) == 3


def test_concatenated_gaussian_runs_are_rejected(corpus, tmp_path):
    raw = (corpus / "Gaussian/basicGaussian16/water_mp2.log").read_bytes()
    path = tmp_path / "concatenated.log"
    path.write_bytes(raw + b"\n" + raw)
    with pytest.raises(ValueError, match="concatenados"):
        load(path)


def test_select_independent_job_retains_source_and_range(corpus, tmp_path):
    from lqcviw.io.registry import load as read
    from lqcviw.project.store import save_project, read_project

    gaussian = (corpus / "Gaussian/basicGaussian16/water_mp2.log").read_bytes()
    orca = (corpus / "ORCA/basicORCA5.0/water_mp2.out").read_bytes()
    path = tmp_path / "independent.out"
    path.write_bytes(gaussian + b"\n" + orca)
    assert read(path, source_job=1).engine == "Gaussian"
    calc = read(path, source_job=2)
    assert calc.engine == "ORCA"
    assert Path(calc.source) == path
    start, end = calc.metadata["source_byte_range"]
    assert path.read_bytes()[start:end].lstrip().startswith(b"* O   R   C   A *")
    with pytest.raises(ValueError, match="execução 3"):
        read(path, source_job=3)
    project = tmp_path / "saved.json"
    save_project(project, path, 0, source_job=2)
    assert read_project(project, include_job=True) == (path, 0, 2)
