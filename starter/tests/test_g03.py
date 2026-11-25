from lqcviw.editor.commands import move_atom
from lqcviw.io.input_writer import write_xyz
from lqcviw.core import load


def test_edited_copy_invalidates_and_roundtrips(water, tmp_path):
    water.properties["energy"] = {"value": 1, "unit": "Eh"}
    edited = move_atom(water, 0, 2, [3, 0, 0])
    assert edited.properties == {} and water.properties
    assert water.coords_angstrom[0, 1, 0] != 3
    path = tmp_path / "edited.xyz"
    write_xyz(path, edited, 0)
    assert load(path).coords_angstrom[0, 1, 0] == 3
