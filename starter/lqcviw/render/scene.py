"""A VTK scene consuming geometry and topology supplied by the application."""
import numpy as np
from vtkmodules.util.numpy_support import numpy_to_vtk
from vtkmodules.vtkCommonCore import VTK_UNSIGNED_SHORT, vtkIdTypeArray, vtkPoints
from vtkmodules.vtkCommonDataModel import vtkDataObject, vtkDataSetAttributes, vtkMolecule
from vtkmodules.vtkDomainsChemistryOpenGL2 import vtkOpenGLMoleculeMapper
from vtkmodules.vtkRenderingCore import vtkActor, vtkRenderer
from vtkmodules.vtkRenderingOpenGL2 import vtkOpenGLHardwareSelector
from vtkmodules.vtkInteractionStyle import vtkInteractorStyleTrackballCamera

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
        self.mapper.SetInputData(self.molecule)
        getattr(self.mapper, STYLES[self.style])()
        if reset:
            frame_all(self.renderer)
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
