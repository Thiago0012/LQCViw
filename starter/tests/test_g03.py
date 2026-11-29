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


def test_builder_from_editor_to_topology_and_input_files(
    tmp_path, desktop_settings, monkeypatch
):
    from time import monotonic
    import numpy as np
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QFileDialog, QInputDialog
    from lqcviw.gui import Window
    from lqcviw.editor.builder import Draft
    from lqcviw.ui.docks.builder import Builder
    from lqcviw.io.xyz import ELEMENTS
    from lqcviw.analysis.geometry import distance

    app = QApplication.instance() or QApplication([])
    w = Window()
    w.show()

    def wait():
        end = monotonic() + 18
        while w.jobs and monotonic() < end:
            QTest.qWait(10)
        assert not w.jobs

    try:
        source = tmp_path / "um_carbono.xyz"
        source.write_text("1\norigem\nC 0 0 0\n")
        w.show_file(source)
        wait()
        original = w.calculation

        def interact(editor):
            editor.show()
            editor.run_organic(False)
            assert list(editor.draft.numbers).count(1) == 4
            editor.run_organic(True)
            assert len(editor.draft.bonds) == 4
            editor.ids.setText("1 2")
            monkeypatch.setattr(QInputDialog, "getDouble", lambda *args: (1.18, True))
            editor.internal()
            assert np.isclose(distance(*editor.draft.positions[:2]), 1.18)
            editor.undo()
            editor.redo()
            charge = iter((0, 1))
            monkeypatch.setattr(
                QInputDialog, "getInt", lambda *args: (next(charge), True)
            )
            editor.state()
            for fmt, ext in [
                ("MOL", "mol"),
                ("ORCA", "inp"),
                ("Gaussian", "gjf"),
                ("xTB", "coord"),
            ]:
                file = tmp_path / f"produto.{ext}"
                monkeypatch.setattr(
                    QFileDialog, "getSaveFileName", lambda *args: (str(file), "")
                )
                monkeypatch.setattr(
                    QInputDialog, "getText", lambda *a, **kw: ("HF STO-3G", True)
                )
                editor.export(fmt)
                assert file.is_file(), editor.message.text()
            editor.apply()
            return True

        monkeypatch.setattr(Builder, "exec", interact)
        w.open_builder()
        wait()
        assert w.viewer.scene.molecule.GetNumberOfAtoms() == 5
        assert (
            w.calculation.metadata["parent"] == original.id
            and len(original.atom_ids) == 1
        )
        assert len(load(tmp_path / "produto.mol").bonds) == 4
        assert "* xyz 0 1" in (tmp_path / "produto.inp").read_text()
        assert "0 1\nC" in (tmp_path / "produto.gjf").read_text()
        from ase.io import read

        atoms = read(tmp_path / "produto.coord", format="turbomole")
        np.testing.assert_allclose(
            atoms.positions, w.calculation.coords_angstrom[0], atol=1e-7
        )
        w.undo_edit()
        wait()
        assert w.calculation is original
        w.redo_edit()
        wait()
        assert len(w.calculation.atom_ids) == 5
        draft = Draft.from_frame(w.calculation, 0, w.current_bonds)
        stripped = draft.without_atoms([1]).with_atom(
            ELEMENTS.index("F"), (2.0, 0.0, 0.0)
        )
        assert stripped.with_bond(0, 4, 1).bonds[-1][:2] == (0, 4)
    finally:
        w.close()
        app.processEvents()
