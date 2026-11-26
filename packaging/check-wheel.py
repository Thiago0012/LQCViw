"""Verify the committed wheel against the Python sources and declared project metadata."""
from email.parser import BytesParser
from pathlib import Path
from zipfile import ZipFile
import tomllib

from packaging.requirements import Requirement

root = Path(__file__).resolve().parents[1]
package = root / "starter"
spec = tomllib.loads((package / "pyproject.toml").read_text())["project"]
wheel, = (root / "packaging/wheels").glob("lqcviw-*.whl")
with ZipFile(wheel) as archive:
    assert archive.testzip() is None
    names = {name for name in archive.namelist() if name.startswith("lqcviw/")}
    files = {f.relative_to(package).as_posix(): f for f in (package / "lqcviw").rglob("*.py")}
    assert names == files.keys(), "wheel e árvore de fontes têm arquivos diferentes"
    for name in names:
        assert archive.read(name) == files[name].read_bytes(), name
    metadata = BytesParser().parsebytes(archive.read(next(
        name for name in archive.namelist() if name.endswith(".dist-info/METADATA")
    )))
    assert metadata["Version"] == spec["version"]
    assert metadata["Requires-Python"] == spec["requires-python"]
    expected = {Requirement(item) for item in spec["dependencies"]}
    for group, requirements in spec["optional-dependencies"].items():
        expected.update(Requirement(f'{item}; extra == "{group}"') for item in requirements)
    assert expected == {Requirement(item) for item in metadata.get_all("Requires-Dist", [])}
print(f"{wheel.name}: {len(names)} arquivos de código verificados")
