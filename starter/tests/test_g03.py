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

        w.open_builder()
        assert isinstance(w.builder, Builder) and w.workspace.currentWidget() is w.builder
        interact(w.builder)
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


def test_draw_bond_drag_fragment_export_in_main_window(tmp_path, desktop_settings, monkeypatch):
    from time import monotonic
    import numpy as np
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QFileDialog
    from lqcviw.gui import Window

    app = QApplication.instance() or QApplication([])
    w = Window()
    w.show()
    w.open_builder()
    editor = w.builder
    view = editor.preview
    scene = view.scene
    left = Qt.MouseButton.LeftButton

    def tool(name):
        editor.mode_actions[name].trigger()
        QTest.qWait(30)

    def screen(xyz):
        scene.renderer.SetWorldPoint(*xyz, 1)
        scene.renderer.WorldToDisplay()
        x, y, _ = scene.renderer.GetDisplayPoint()
        scale = view.devicePixelRatioF()
        return QPoint(round(x / scale), round((scene.window.GetSize()[1] - 1 - y) / scale))

    def click_atom(index, modifier=Qt.KeyboardModifier.NoModifier):
        QTest.mouseClick(view, left, modifier, screen(editor.draft.positions[index]))

    try:
        QTest.qWait(100)
        assert w.workspace.currentWidget() is editor and not editor.isWindow()
        tool("atom")
        for x in (-1., 1.):
            QTest.mouseClick(view, left, pos=screen((x, 0, 0)))
        assert editor.draft.numbers == (6, 6)
        tool("bond")
        editor.order.setCurrentIndex(editor.order.findData(2))
        click_atom(0)
        click_atom(1)
        assert editor.draft.bonds == ((0, 1, 2),)
        editor.order.setCurrentIndex(editor.order.findData(1))
        center = np.mean(editor.draft.positions, axis=0)
        QTest.mouseClick(view, left, pos=screen(center))
        assert editor.draft.bonds == ((0, 1, 1),)
        tool("select")
        click_atom(0, Qt.KeyboardModifier.ShiftModifier)
        assert editor.selected() == [0, 1]
        tool("move")
        before = np.array(editor.draft.positions)
        begin = screen(before[0])
        end = begin + QPoint(26, -20)
        QTest.mousePress(view, left, pos=begin)
        QTest.mouseMove(view, end)
        QTest.mouseRelease(view, left, pos=end)
        change = np.array(editor.draft.positions) - before
        assert np.linalg.norm(change[0]) > 0.1
        np.testing.assert_allclose(change[0], change[1], atol=1e-8)
        editor.undo()
        np.testing.assert_allclose(editor.draft.positions, before)
        editor.redo()
        tool("fragment")
        QTest.mouseClick(view, left, pos=screen((0., -1.8, 0.)))
        assert editor.draft.numbers[2:] == (8, 1, 1)
        tool("delete")
        click_atom(4)
        assert len(editor.draft.numbers) == 4
        editor.undo()
        dest = tmp_path / "na-cena.mol"
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(dest), ""))
        editor.export("MOL")
        restored = load(dest)
        assert len(restored.atom_ids) == 5 and len(restored.bonds) == 3
        np.testing.assert_allclose(restored.coords_angstrom[0], editor.draft.positions, atol=6e-5)
        editor.apply()
        deadline = monotonic() + 15
        while w.jobs and monotonic() < deadline:
            QTest.qWait(15)
        assert w.builder is None and w.workspace.currentIndex() == 0
        assert w.viewer.scene.molecule.GetNumberOfAtoms() == 5
        w.open_builder()
        w.builder.reject()
        assert len(w.calculation.atom_ids) == 5
    finally:
        w.close()
        app.processEvents()


def test_editor_mirror_on_selected_plane_preserves_source_and_can_undo(tmp_path, desktop_settings):
    from time import monotonic
    import numpy as np
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from lqcviw.gui import Window
    app = QApplication.instance() or QApplication([])
    path = tmp_path / "plane.xyz"
    path.write_text("4\ncontrole cartesiano\nC 0 0 0\nH 1 0 0\nH 0 1 0\nF 0 0 1.4\n")
    w = Window()
    try:
        w.show()
        w.show_file(path)
        end = monotonic()+20
        while w.jobs and monotonic()<end:
            QTest.qWait(15)
        w.open_builder()
        b = w.builder
        b.select_rows([0,1,2])
        b.capture_plane()
        assert b.preview.scene.plane_actor is not None
        b.select_rows([3])
        b.reflect_selection()
        assert b.preview.scene.positions[3,2] == -1.4
        assert w.calculation.coords_angstrom[0,3,2] == 1.4
        b.undo()
        np.testing.assert_allclose(b.preview.scene.positions, w.calculation.coords_angstrom[0])
        b.select_rows([1])
        b.select_element()
        assert sorted(b.selected()) == [1,2]
    finally:
        w.close()
        app.processEvents()
