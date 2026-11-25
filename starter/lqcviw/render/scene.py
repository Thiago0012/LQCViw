"""A VTK scene consuming geometry and topology supplied by the application."""
import numpy as np
from vtkmodules.util.numpy_support import numpy_to_vtk
from vtkmodules.vtkCommonCore import VTK_UNSIGNED_SHORT, vtkIdTypeArray, vtkPoints
from vtkmodules.vtkCommonDataModel import vtkDataObject, vtkDataSetAttributes, vtkMolecule, vtkPolyData
from vtkmodules.vtkDomainsChemistry import vtkPeriodicTable
from vtkmodules.vtkFiltersGeneral import vtkVertexGlyphFilter
from vtkmodules.vtkDomainsChemistryOpenGL2 import vtkOpenGLMoleculeMapper
from vtkmodules.vtkRenderingCore import vtkActor, vtkPolyDataMapper, vtkRenderer
from vtkmodules.vtkRenderingOpenGL2 import vtkOpenGLHardwareSelector

from .camera import frame_all
from .styles import STYLES


class Scene:
    def __init__(self, window):
        self.window = window
        self.window.SetMultiSamples(0)
        self.renderer = vtkRenderer()
        self.renderer.SetBackground(1, 1, 1)
        window.AddRenderer(self.renderer)
        self.mapper = vtkOpenGLMoleculeMapper()
        self.actor = vtkActor()
        self.actor.SetMapper(self.mapper)
        self.renderer.AddActor(self.actor)
        self.surfaces = []
        self.fast_actor = vtkActor()
        self.fast_actor.GetProperty().SetPointSize(3)
        self.fast_actor.PickableOff()
        self.fast_actor.VisibilityOff()
        self.renderer.AddActor(self.fast_actor)
        self.molecule = None
        self.atom_ids = ()
        self.style = next(iter(STYLES))

    def show(self, numbers, positions, bonds, atom_ids, *, reset=True):
        points = vtkPoints()
        # Rendering works in float32. Original coordinates remain in the record.
        points.SetData(numpy_to_vtk(np.ascontiguousarray(positions, dtype=np.float32), deep=True))
        number_array = numpy_to_vtk(numbers, deep=True, array_type=VTK_UNSIGNED_SHORT)
        number_array.SetName("Atomic Numbers")
        attributes = vtkDataSetAttributes()
        attributes.AddArray(number_array)
        molecule = vtkMolecule()
        if not molecule.Initialize(points, number_array, attributes):
            raise ValueError("VTK não conseguiu criar a estrutura")
        for bond in bonds:
            left, right = bond[:2]
            # Aromaticity stays in the connection table; draw a single cylinder.
            order = int(bond[2]) if len(bond) == 3 and bond[2] in (2, 3) else 1
            molecule.AppendBond(int(left), int(right), order)
        self.molecule = molecule
        self.atom_ids = tuple(map(int, atom_ids))
        self.fast_actor.VisibilityOff()
        self.actor.VisibilityOn()
        if len(numbers) >= 5000:
            poly = vtkPolyData()
            poly.SetPoints(points)
            table = vtkPeriodicTable()
            colors = np.zeros((119, 3), dtype=np.uint8)
            for z in np.unique(numbers):
                colors[z] = np.rint(np.array(table.GetDefaultRGBTuple(int(z))) * 255)
            poly.GetPointData().SetScalars(numpy_to_vtk(colors[numbers], deep=True))
            glyph = vtkVertexGlyphFilter()
            glyph.SetInputData(poly)
            mapper = vtkPolyDataMapper()
            mapper.SetInputConnection(glyph.GetOutputPort())
            self.fast_actor.SetMapper(mapper)
        else:
            self.fast_actor.SetMapper(None)
        self.mapper.SetInputData(self.molecule)
        getattr(self.mapper, STYLES[self.style])()
        if reset:
            frame_all(self.renderer)
        self.window.Render()

    def set_surfaces(self, meshes):
        for actor in self.surfaces:
            self.renderer.RemoveActor(actor)
        self.surfaces.clear()
        for value, mesh in meshes:
            mapper = vtkPolyDataMapper()
            mapper.SetInputData(mesh)
            mapper.ScalarVisibilityOff()
            actor = vtkActor()
            actor.SetMapper(mapper)
            actor.PickableOff()
            actor.GetProperty().SetColor(*((0.18, 0.38, 0.83) if value > 0 else (0.83, 0.23, 0.2)))
            actor.GetProperty().SetOpacity(0.55)
            self.renderer.AddActor(actor)
            self.surfaces.append(actor)
        self.renderer.ResetCameraClippingRange()
        self.window.Render()

    def interaction(self, active):
        if self.fast_actor.GetMapper() is not None:
            self.actor.SetVisibility(not active)
            self.fast_actor.SetVisibility(active)
            if not active:
                self.window.Render()

    def set_style(self, style):
        self.style = style
        getattr(self.mapper, STYLES[style])()
        self.window.Render()

    def pick(self, x, y):
        if self.molecule is None:
            return None
        selector = vtkOpenGLHardwareSelector()
        selector.SetRenderer(self.renderer)
        selector.SetFieldAssociation(vtkDataObject.FIELD_ASSOCIATION_POINTS)
        selector.SetArea(x, y, x, y)
        selection = selector.Select()
        atom_ids = vtkIdTypeArray()
        self.mapper.GetSelectedAtoms(selection, atom_ids)
        if atom_ids.GetNumberOfValues():
            return self.atom_ids[atom_ids.GetValue(0)]
        return None
