from pathlib import Path

import pytest

from lqcviw.core import load


@pytest.fixture
def water():
    return load(Path(__file__).parents[1] / "examples/water.xyz")


@pytest.fixture
def corpus():
    folder = Path(__file__).parents[2] / "vendor/cclib/data"
    assert folder.is_dir(), "Inicialize o submódulo cclib antes da suíte completa."
    return folder
