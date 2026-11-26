import csv

from lqcviw.export.tables import write_coordinates


def test_export_carries_units_and_atom_identity(tmp_path, water):
    path = tmp_path / "water.csv"
    write_coordinates(path, water, 0)
    with path.open() as stream:
        rows = list(csv.DictReader(stream))
    assert rows[1]["atom_id"] == "2" and float(rows[1]["x_angstrom"]) == 0.9572
