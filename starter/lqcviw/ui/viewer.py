"""Qt widget that forwards an unmodified click to the scene's hardware selector."""

from PySide6.QtCore import Qt, Signal
from vtkmodules.qt.QVTKRenderWindowInteractor import QVTKRenderWindowInteractor

from vtkmodules.vtkInteractionStyle import vtkInteractorStyleTrackballCamera

from ..render.scene import Scene


class Viewer(QVTKRenderWindowInteractor):
    picked = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.scene = Scene(self.GetRenderWindow())
        style = vtkInteractorStyleTrackballCamera()
        style.AddObserver("StartInteractionEvent", lambda *_: self.scene.interaction(True))
        style.AddObserver("EndInteractionEvent", lambda *_: self.scene.interaction(False))
        self.SetInteractorStyle(style)
        from vtkmodules.vtkRenderingAnnotation import vtkAxesActor
        from vtkmodules.vtkInteractionWidgets import vtkOrientationMarkerWidget

        self.axes = vtkOrientationMarkerWidget()
        marker = vtkAxesActor()
        for caption, color in (
            (marker.GetXAxisCaptionActor2D(), (0.72, 0.13, 0.18)),
            (marker.GetYAxisCaptionActor2D(), (0.12, 0.48, 0.25)),
            (marker.GetZAxisCaptionActor2D(), (0.12, 0.29, 0.75)),
        ):
            caption.GetCaptionTextProperty().SetColor(*color)
            caption.GetCaptionTextProperty().ShadowOff()
        self.axes.SetOrientationMarker(marker)
        self.axes.SetInteractor(self.GetRenderWindow().GetInteractor())
        self.axes.SetViewport(0, 0, 0.16, 0.19)
        self.axes.EnabledOn()
        self.axes.InteractiveOff()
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
