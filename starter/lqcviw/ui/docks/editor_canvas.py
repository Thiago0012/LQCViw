"""Mouse editing on a plane parallel to the camera at the picked atom's depth."""
import numpy as np
from PySide6.QtCore import Qt
from ..viewer import Viewer


class EditorCanvas(Viewer):
    def __init__(self, parent, editor):
        super().__init__(parent)
        self.editor = editor
        self.halo = None
        self.drag = None
        self.consumed = False

    def mark_selection(self, ids, *, render=True):
        from vtkmodules.util.numpy_support import numpy_to_vtk
        from vtkmodules.vtkCommonCore import vtkPoints
        from vtkmodules.vtkCommonDataModel import vtkPolyData
        from vtkmodules.vtkFiltersSources import vtkSphereSource
        from vtkmodules.vtkRenderingCore import vtkActor, vtkGlyph3DMapper

        if self.halo is not None:
            self.scene.renderer.RemoveActor(self.halo)
            self.halo = None
        if len(ids):
            indices = np.asarray(ids) - 1
            positions = vtkPoints()
            positions.SetData(numpy_to_vtk(np.ascontiguousarray(self.scene.positions[indices]), deep=True))
            data = vtkPolyData()
            data.SetPoints(positions)
            numbers = self.scene.numbers[indices]
            radii = {z: self.scene.atom_radius(z) for z in np.unique(numbers)}
            scale = numpy_to_vtk(np.array([radii[z] * 1.10 for z in numbers]), deep=True)
            scale.SetName("radius")
            data.GetPointData().SetScalars(scale)
            sphere = vtkSphereSource()
            sphere.SetRadius(1)
            sphere.SetThetaResolution(32)
            sphere.SetPhiResolution(24)
            mapper = vtkGlyph3DMapper()
            mapper.SetSourceConnection(sphere.GetOutputPort())
            mapper.SetInputData(data)
            mapper.SetScaleArray("radius")
            mapper.SetScaleModeToScaleByMagnitude()
            mapper.ScalarVisibilityOff()
            self.halo = vtkActor()
            self.halo.SetMapper(mapper)
            self.halo.PickableOff()
            self.halo.GetProperty().FrontfaceCullingOn()
            self.halo.GetProperty().LightingOff()
            self.halo.GetProperty().SetColor(.12, .42, .72)
            self.scene.renderer.AddActor(self.halo)
        if render:
            self.scene.window.Render()

    def display_xy(self, event):
        scale = self.devicePixelRatioF()
        point = event.position()
        return round(point.x() * scale), self.scene.window.GetSize()[1] - round(point.y() * scale) - 1

    def world(self, pixels, anchor):
        renderer = self.scene.renderer
        renderer.SetWorldPoint(*anchor, 1)
        renderer.WorldToDisplay()
        renderer.SetDisplayPoint(*pixels, renderer.GetDisplayPoint()[2])
        renderer.DisplayToWorld()
        homogeneous = np.asarray(renderer.GetWorldPoint())
        return homogeneous[:3] / homogeneous[3]

    def mousePressEvent(self, event):
        editor = self.editor
        mode = editor.mode_group.checkedAction().data()
        if event.button() != Qt.MouseButton.LeftButton or mode == "view":
            return super().mousePressEvent(event)
        self.consumed = True
        pixels = self.display_xy(event)
        atom_id, bond = self.scene.pick_part(*pixels)
        if atom_id is None and bond is None and mode in ("bond", "delete"):
            # The centerline of a double or triple bond may lie between cylinders.
            for radius in (3, 7, 12):
                _, bond = self.scene.pick_part(*pixels, radius=round(radius * self.devicePixelRatioF()))
                if bond is not None:
                    break
        index = atom_id - 1 if atom_id is not None else None
        rows = editor.selected()
        anchor = (editor.draft.positions[rows[-1]] if rows else
                  self.scene.renderer.GetActiveCamera().GetFocalPoint())
        try:
            if mode == "move" and index is not None:
                if index not in rows:
                    editor.select_rows([index])
                anchor = editor.draft.positions[index]
                self.drag = (anchor, self.world(pixels, anchor), editor.selected())
            elif mode in ("atom", "fragment") and index is None and bond is None:
                pos = self.world(pixels, anchor)
                if mode == "atom":
                    editor.change(editor.draft.with_atom(editor.element_number, pos))
                    editor.select_rows([len(editor.draft.numbers)-1])
                else:
                    first = len(editor.draft.numbers)
                    editor.change(editor.draft.with_fragment(editor.fragment_kind.currentData(), center=pos))
                    editor.select_rows(range(first, len(editor.draft.numbers)))
            elif mode == "bond":
                if bond is not None:
                    editor.set_pair(*bond)
                elif index is not None:
                    if editor.first_bond_atom is None:
                        editor.first_bond_atom = index
                        editor.select_rows([index])
                        editor.message.setText("Clique no segundo átomo.")
                    else:
                        editor.set_pair(editor.first_bond_atom, index)
            elif mode == "delete":
                if index is not None:
                    editor.change(editor.draft.without_atoms([index]))
                elif bond is not None:
                    editor.change(editor.draft.with_bond(*bond, None))
            elif mode == "select":
                if index is None:
                    editor.select_rows([])
                elif event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                    editor.select_rows(editor.draft.connected_fragment(index))
                elif event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                    editor.select_rows(sorted(set(rows) ^ {index}))
                else:
                    editor.select_rows([index])
        except (ValueError, RuntimeError) as error:
            editor.message.setText(str(error))
        event.accept()

    def mouseMoveEvent(self, event):
        if self.drag:
            anchor, start, rows = self.drag
            points = np.array(self.editor.draft.positions)
            points[rows] += self.world(self.display_xy(event), anchor) - start
            self.scene.move_positions(points)
            self.mark_selection([r + 1 for r in rows])
        elif not self.consumed:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if not self.consumed or event.button() != Qt.MouseButton.LeftButton:
            return super().mouseReleaseEvent(event)
        self.consumed = False
        if self.drag:
            anchor, start, rows = self.drag
            self.drag = None
            offset = self.world(self.display_xy(event), anchor) - start
            if np.linalg.norm(offset) > 1e-9:
                self.editor.change(self.editor.draft.translated(rows, offset))
                self.editor.select_rows(rows)
        event.accept()
