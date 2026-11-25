"""Qt widget that forwards an unmodified click to the scene's hardware selector."""
from PySide6.QtCore import Qt, Signal
from vtkmodules.qt.QVTKRenderWindowInteractor import QVTKRenderWindowInteractor

from ..render.scene import Scene, vtkInteractorStyleTrackballCamera


class Viewer(QVTKRenderWindowInteractor):
    picked = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.scene = Scene(self.GetRenderWindow())
        self.SetInteractorStyle(vtkInteractorStyleTrackballCamera())
        self.press = None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.press = event.position()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        if event.button() != Qt.MouseButton.LeftButton or self.press is None:
            return
        point = event.position()
        if (point - self.press).manhattanLength() < 4:
            scale = self.devicePixelRatioF()
            x = round(point.x() * scale)
            y = self.scene.window.GetSize()[1] - round(point.y() * scale) - 1
            atom_id = self.scene.pick(x, y)
            if atom_id is not None:
                self.picked.emit(atom_id)
        self.press = None
