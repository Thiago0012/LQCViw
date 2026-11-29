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


def map_electrostatic_potential(density, potential, level, *, cancel=None):
    """Interpolate Eh/e at the vertices of a total-density contour in Cartesian Å."""
    from re import fullmatch
    from vtkmodules.vtkCommonCore import vtkStringArray
    from scipy.ndimage import map_coordinates
    from ..io.wavefunction import DENSITY_HEADER, MEP_HEADER

    if density.comments[0] != DENSITY_HEADER or potential.comments[0] != MEP_HEADER:
        raise ValueError("Os cabeçalhos devem identificar densidade total em e/bohr³ e potencial em Eh/e.")
    fingerprint_pattern = r"Molden SHA256 ([0-9a-f]{64})"
    sources = [fullmatch(fingerprint_pattern, grid.comments[1]) for grid in (density, potential)]
    provenance = "Origem eletrônica sem verificação comum"
    if all(sources):
        if sources[0][1] != sources[1][1]:
            raise ValueError("Os campos foram gerados a partir de arquivos Molden diferentes.")
        provenance = "Molden SHA256 " + sources[0][1]
    if not np.isfinite(level) or level <= 0 or np.min(density.values) < -1e-12:
        raise ValueError("Use densidade total não negativa e isovalor positivo.")
    if not density.atoms or len(density.atoms) != len(potential.atoms):
        raise ValueError("Os campos devem descrever os mesmos átomos.")
    for (z1, p1), (z2, p2) in zip(density.atoms, potential.atoms):
        if z1 != z2 or not np.allclose(p1, p2, atol=1e-5, rtol=0):
            raise ValueError("Espécie, ordem ou geometria dos átomos diverge entre os CUBEs.")
    if min(potential.values.shape) < 2:
        raise ValueError("O potencial exige ao menos dois nós por eixo.")
    if cancel:
        cancel.check()
    mesh = isosurface(density, level)
    if not mesh.GetNumberOfPoints():
        raise ValueError("O isovalor não cruza a densidade.")
    points = vtk_to_numpy(mesh.GetPoints().GetData())
    inverse = np.linalg.inv(potential.axes_angstrom)
    upper = np.asarray(potential.values.shape) - 1
    samples = np.empty(len(points))
    for start in range(0, len(points), 65536):
        if cancel:
            cancel.check()
        piece = slice(start, start + 65536)
        xyz = points[piece]
        indices = (xyz - potential.origin_angstrom) @ inverse
        # VTK emits float32 vertices. Allow their rounding error at grid faces only.
        tol = 4 * np.finfo(xyz.dtype).eps * np.maximum(1, abs(xyz).max(axis=1, keepdims=True)) * np.abs(inverse).sum(axis=0)
        if np.any(indices < -tol) or np.any(indices > upper + tol):
            raise ValueError("O CUBE de potencial não cobre toda a superfície de densidade.")
        samples[piece] = map_coordinates(potential.values, np.clip(indices, 0, upper).T,
                                         order=1, prefilter=False)
    scalars = numpy_to_vtk(samples, deep=True)
    scalars.SetName("MEP_Eh_per_e")
    mesh.GetPointData().SetScalars(scalars)
    source_id = vtkStringArray()
    source_id.SetName("electronic_source")
    source_id.InsertNextValue(provenance)
    mesh.GetFieldData().AddArray(source_id)
    return mesh


def export_mapped_surface(path, mesh, density_path, potential_path, level):
    """Write the Cartesian mesh, mapped potential and input provenance together."""
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from vtkmodules.vtkCommonCore import vtkStringArray
    from vtkmodules.vtkIOXML import vtkXMLPolyDataWriter

    target = Path(path)
    if target.resolve() in (Path(density_path).resolve(), Path(potential_path).resolve()):
        raise ValueError("Escolha um destino diferente dos arquivos CUBE.")
    fields = mesh.GetFieldData()
    for key, value in (("density_file", Path(density_path).name), ("potential_file", Path(potential_path).name),
                       ("density_isovalue_e_per_bohr3", str(level)), ("coordinate_unit", "angstrom")):
        entry = vtkStringArray()
        entry.SetName(key)
        entry.InsertNextValue(value)
        fields.AddArray(entry)
    with TemporaryDirectory(dir=target.parent) as directory:
        tmp = Path(directory) / "surface.vtp"
        writer = vtkXMLPolyDataWriter()
        writer.SetInputData(mesh)
        writer.SetFileName(str(tmp))
        if not writer.Write() or writer.GetErrorCode():
            raise OSError("Falha ao gravar a superfície mapeada.")
        tmp.replace(target)
