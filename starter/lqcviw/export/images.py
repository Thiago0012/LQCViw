"""Export a tiled VTK render with physical resolution metadata."""
from PIL import Image
from vtkmodules.util.numpy_support import vtk_to_numpy
from vtkmodules.vtkRenderingCore import vtkWindowToImageFilter


def write_png(path, render_window, *, scale=1, dpi=300, transparent=False):
    if not 1 <= scale <= 4 or not 72 <= dpi <= 1200:
        raise ValueError("escala ou resolução de exportação inválida")
    width, height = render_window.GetSize()
    if width * height * scale**2 > 64_000_000:
        raise ValueError("exportação limitada a 64 milhões de pixels")
    capture = vtkWindowToImageFilter()
    capture.SetInput(render_window)
    capture.SetScale(scale)
    if transparent:
        capture.SetInputBufferTypeToRGBA()
    capture.ReadFrontBufferOff()
    capture.Update()
    frame = capture.GetOutput()
    w, h, _ = frame.GetDimensions()
    pixels = vtk_to_numpy(frame.GetPointData().GetScalars())
    # VTK's framebuffer starts at the bottom left; PNG starts at the top left.
    Image.fromarray(pixels.reshape(h, w, -1)[::-1]).save(path, format="PNG", dpi=(dpi, dpi), compress_level=4)
