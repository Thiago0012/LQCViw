"""Save the current VTK view to a PNG."""
from vtkmodules.vtkIOImage import vtkPNGWriter
from vtkmodules.vtkRenderingCore import vtkWindowToImageFilter


def write_png(path, render_window):
    capture = vtkWindowToImageFilter()
    capture.SetInput(render_window)
    capture.ReadFrontBufferOff()
    capture.Update()
    writer = vtkPNGWriter()
    writer.SetFileName(str(path))
    writer.SetInputConnection(capture.GetOutputPort())
    writer.Write()
    if writer.GetErrorCode():
        raise OSError(f"VTK não conseguiu gravar o PNG (erro {writer.GetErrorCode()})")
