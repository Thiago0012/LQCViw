"""Extract a CUBE isosurface in Cartesian coordinates, including skewed cells."""
import numpy as np
from vtkmodules.util.numpy_support import numpy_to_vtk, vtk_to_numpy
from vtkmodules.vtkCommonDataModel import vtkImageData
from vtkmodules.vtkFiltersCore import vtkFlyingEdges3D, vtkPolyDataNormals


def isosurface(grid, value):
    if not np.isfinite(value) or any(n < 2 for n in grid.values.shape):
        raise ValueError("a isosuperfície exige um valor finito e três dimensões")
    image = vtkImageData()
    image.SetDimensions(*grid.values.shape)
    image.GetPointData().SetScalars(numpy_to_vtk(grid.values.ravel(order="F"), deep=True))
    extractor = vtkFlyingEdges3D()
    extractor.SetInputData(image)
    extractor.SetValue(0, value)
    extractor.ComputeNormalsOff()
    extractor.Update()
    mesh = extractor.GetOutput()
    if not mesh.GetNumberOfPoints():
        return mesh
    positions = vtk_to_numpy(mesh.GetPoints().GetData())
    positions[:] = grid.origin_angstrom + positions @ grid.axes_angstrom
    mesh.GetPoints().Modified()
    normals = vtkPolyDataNormals()
    normals.SetInputData(mesh)
    normals.ConsistencyOn()
    normals.Update()
    return normals.GetOutput()
