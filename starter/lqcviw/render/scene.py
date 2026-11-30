"""A VTK scene consuming geometry and topology supplied by the application."""

import numpy as np
from vtkmodules.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy
from vtkmodules.vtkCommonCore import VTK_UNSIGNED_SHORT, vtkIdTypeArray, vtkPoints
from vtkmodules.vtkCommonDataModel import (
    vtkCellArray,
    vtkDataObject,
    vtkDataSetAttributes,
    vtkMolecule,
    vtkPolyData,
)
from vtkmodules.vtkDomainsChemistry import vtkPeriodicTable
from vtkmodules.vtkDomainsChemistryOpenGL2 import vtkOpenGLMoleculeMapper
from vtkmodules.vtkRenderingCore import vtkActor, vtkPolyDataMapper, vtkRenderer
from vtkmodules.vtkRenderingOpenGL2 import vtkOpenGLHardwareSelector

from .camera import frame_all
from .styles import STYLES


class Scene:
    def __init__(self, window):
        self.window = window
        self.window.SetMultiSamples(0)
        self.window.SetAlphaBitPlanes(1)
        self.renderer = vtkRenderer()
        self.renderer.SetBackground(1, 1, 1)
        self.renderer.UseFXAAOn()
        window.AddRenderer(self.renderer)
        self.mapper = vtkOpenGLMoleculeMapper()
        self.actor = vtkActor()
        self.actor.SetMapper(self.mapper)
        self.renderer.AddActor(self.actor)
        material = self.actor.GetProperty()
        material.SetInterpolationToPhong()
        material.SetAmbient(0.22)
        material.SetDiffuse(0.73)
        material.SetSpecular(0.30)
        material.SetSpecularPower(32)
        self.lighting = "Frontal"
        self.atom_scale = 1.0
        self.bond_scale = 1.0
        self.multiple = True
        self.restore_fxaa = None
        self.element_colors = {}
        self.atom_notes = {}
        self.all_labels = False
        self.extras = []
        self.mode_marks = {}
        self.positions = self.numbers = None
        self.surface_opacity = 0.55
        self.surfaces = []
        self.potential_legend = None
        self.mapped_surface = None
        self.cell = self.cell_actor = self.plane_actor = None
        self.fast_actor = vtkActor()
        self.fast_actor.GetProperty().SetPointSize(3)
        self.fast_actor.PickableOff()
        self.fast_actor.VisibilityOff()
        self.renderer.AddActor(self.fast_actor)
        self.mdl_aromatic = False
        self.aromatic_actor = None
        self.periodic_neighbors_actor = None
        self.transition_actor = None
        self.candidate_actor = None
        self.molecule = None
        self.atom_ids = ()
        self.style = next(iter(STYLES))

    def show(self, numbers, positions, bonds, atom_ids, *, reset=True, render=True):
        if self.candidate_actor is not None:
            self.renderer.RemoveActor(self.candidate_actor)
            self.candidate_actor = None
        if self.aromatic_actor is not None:
            self.renderer.RemoveActor(self.aromatic_actor)
            self.aromatic_actor = None
        if self.periodic_neighbors_actor is not None:
            self.renderer.RemoveActor(self.periodic_neighbors_actor)
            self.periodic_neighbors_actor = None
        if self.transition_actor is not None:
            self.renderer.RemoveActor(self.transition_actor)
            self.transition_actor = None
        self.positions, self.numbers = np.asarray(positions), np.asarray(numbers)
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
        if self.mdl_aromatic:
            from .annotations import aromatic_marks

            self.aromatic_actor = aromatic_marks(self.positions, bonds)
            if self.aromatic_actor is not None:
                self.renderer.AddActor(self.aromatic_actor)
        self.molecule = molecule
        self.atom_ids = tuple(map(int, atom_ids))
        self.fast_actor.VisibilityOff()
        self.actor.VisibilityOn()
        if len(numbers) >= 1000:
            poly = vtkPolyData()
            poly.SetPoints(points)
            poly.GetPointData().SetScalars(number_array)
            vertices = vtkCellArray()
            vertices.SetData(1, numpy_to_vtkIdTypeArray(np.arange(len(numbers), dtype=np.int64), deep=True))
            poly.SetVerts(vertices)
            if len(numbers) < 5000 and len(bonds):
                edges = np.asarray(bonds, dtype=np.int64)[:, :2].flatten()
                lines = vtkCellArray()
                lines.SetData(2, numpy_to_vtkIdTypeArray(edges, deep=True))
                poly.SetLines(lines)
            mapper = vtkPolyDataMapper()
            mapper.SetInputData(poly)
            mapper.SetLookupTable(self.mapper.GetLookupTable())
            mapper.SetScalarRange(0, self.mapper.GetLookupTable().GetNumberOfTableValues() - 1)
            mapper.SetColorModeToMapScalars()
            self.fast_actor.SetMapper(mapper)
        else:
            self.fast_actor.SetMapper(None)
        self.mapper.SetInputData(self.molecule)
        self.apply_style()
        if reset:
            self.fit()
        if render:
            self.window.Render()

    def show_candidates(self, candidates):
        if candidates:
            from .annotations import segments

            self.candidate_actor = segments(((self.positions[i], self.positions[j]) for i,j in candidates),
                                            (0.38, 0.46, 0.52), dashed=True)
            self.renderer.AddActor(self.candidate_actor)

    def move_positions(self, positions):
        """Update the active molecule while retaining the topology, mapper and camera."""
        if self.molecule is None or np.shape(positions) != np.shape(self.positions):
            raise ValueError("coordenadas incompatíveis com a cena")
        points = self.molecule.GetPoints()
        array = points.GetData()
        np.copyto(vtk_to_numpy(array), positions, casting="unsafe")
        array.Modified()
        points.Modified()
        self.molecule.Modified()
        self.positions = np.asarray(positions)

    def show_mode_positions(self, positions, selection):
        from .annotations import label, selection_ring
        from ..io.xyz import ELEMENTS

        self.move_positions(positions)
        if self.candidate_actor is not None:
            self.candidate_actor.VisibilityOff()
        for actor in self.extras:
            actor.VisibilityOff()
        if tuple(self.mode_marks) != tuple(selection):
            self.clear_mode_marks()
            for atom in selection:
                index = atom - 1
                number = self.numbers[index]
                point = positions[index]
                caption = label(point, f"{ELEMENTS[number]}{atom}", True)
                ring = selection_ring(point, self.atom_radius(number), self.renderer.GetActiveCamera())
                self.mode_marks[atom] = caption, ring
                self.renderer.AddActor(caption)
                self.renderer.AddActor(ring)
        for atom, (caption, ring) in self.mode_marks.items():
            point = positions[atom - 1]
            caption.GetPositionCoordinate().GetReferenceCoordinate().SetValue(*point)
            ring.SetPosition(*point)
        self.window.Render()

    def clear_mode_marks(self):
        for markers in self.mode_marks.values():
            for actor in markers:
                self.renderer.RemoveActor(actor)
        self.mode_marks.clear()

    def atom_radius(self, element):
        table = vtkPeriodicTable()
        kind = self.mapper.GetAtomicRadiusType()
        if kind == self.mapper.VDWRadius:
            radius = table.GetVDWRadius(int(element))
        elif kind == self.mapper.CovalentRadius:
            radius = table.GetCovalentRadius(int(element))
        else:
            radius = 1.0
        return max(0.06, radius * self.mapper.GetAtomicRadiusScaleFactor())

    def fit(self):
        if self.positions is None:
            return
        radius = max(self.atom_radius(z) for z in np.unique(self.numbers))
        lower = self.positions.min(axis=0) - radius
        upper = self.positions.max(axis=0) + radius
        for surface in [*self.surfaces, *([self.cell_actor] if self.cell_actor else [])]:
            box = surface.GetBounds()
            lower = np.minimum(lower, box[::2])
            upper = np.maximum(upper, box[1::2])
        frame_all(self.renderer, tuple(np.column_stack((lower, upper)).ravel()))

    def set_cell(self, cell, origin=(0, 0, 0)):
        from itertools import product
        from .annotations import periodic_actor

        if np.array_equal(cell, self.cell) and np.array_equal(origin, getattr(self, "cell_origin", None)):
            return
        self.set_plane(None)
        if self.cell_actor is not None:
            self.renderer.RemoveActor(self.cell_actor)
            self.cell_actor = None
        self.cell = cell
        self.cell_origin = np.asarray(origin)
        if cell is not None:
            corners = np.array(list(product((0, 1), repeat=3)))
            edges = [(i, i ^ bit) for i in range(8) for bit in (1, 2, 4) if not i & bit]
            self.cell_actor = periodic_actor(corners @ cell + self.cell_origin, edges)
            self.renderer.AddActor(self.cell_actor)

    def set_plane(self, xyz):
        from .annotations import periodic_actor

        if self.plane_actor is not None:
            self.renderer.RemoveActor(self.plane_actor)
            self.plane_actor = None
        if xyz is not None:
            self.plane_actor = periodic_actor(xyz, [range(len(xyz))], surface=True)
            self.renderer.AddActor(self.plane_actor)

    def set_surfaces(self, meshes):
        if self.potential_legend is not None:
            self.renderer.RemoveViewProp(self.potential_legend)
            self.potential_legend = None
        self.mapped_surface = None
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
            surface = actor.GetProperty()
            surface.SetInterpolationToPhong()
            surface.SetSpecular(0.22)
            surface.SetSpecularPower(30)
            surface.SetOpacity(self.surface_opacity)
            self.renderer.AddActor(actor)
            self.surfaces.append(actor)
        self.renderer.ResetCameraClippingRange()
        self.window.Render()

    def set_mapped_surface(self, mesh, density_path, potential_path, level):
        from vtkmodules.vtkRenderingCore import vtkColorTransferFunction
        from vtkmodules.vtkRenderingAnnotation import vtkScalarBarActor

        self.set_surfaces([(level, mesh)])
        low, high = mesh.GetPointData().GetScalars().GetRange()
        limit = max(abs(low), abs(high))
        colors = vtkColorTransferFunction()
        if limit > 0:
            colors.AddRGBPoint(-limit, 0.72, 0.10, 0.10)
        colors.AddRGBPoint(0, 0.96, 0.96, 0.94)
        if limit > 0:
            colors.AddRGBPoint(limit, 0.14, 0.30, 0.76)
        actor = self.surfaces[0]
        actor.GetProperty().SetOpacity(1.0)
        mapper = actor.GetMapper()
        mapper.SetLookupTable(colors)
        mapper.UseLookupTableScalarRangeOn()
        mapper.ScalarVisibilityOn()
        legend = vtkScalarBarActor()
        legend.SetLookupTable(colors)
        legend.SetTitle("V (Eh/e)")
        legend.SetPosition(0.84, 0.12)
        legend.SetWidth(0.14)
        legend.SetHeight(0.58)
        legend.SetLabelFormat("%.3g")
        for label in (legend.GetTitleTextProperty(), legend.GetLabelTextProperty()):
            label.SetColor(0.18, 0.20, 0.24)
            label.ShadowOff()
        self.renderer.AddViewProp(legend)
        self.potential_legend = legend
        self.mapped_surface = (mesh, density_path, potential_path, level)
        self.window.Render()

    def interaction(self, active):
        if active and self.restore_fxaa is None:
            self.restore_fxaa = self.renderer.GetUseFXAA()
            self.renderer.UseFXAAOff()
        elif not active and self.restore_fxaa is not None:
            self.renderer.SetUseFXAA(self.restore_fxaa)
            self.restore_fxaa = None
        if self.fast_actor.GetMapper() is not None:
            self.actor.SetVisibility(not active)
            for actor in self.extras:
                actor.SetVisibility(not active)
            self.fast_actor.SetVisibility(active)
        if not active:
            self.window.Render()

    def set_lighting(self, preset):
        from vtkmodules.vtkRenderingCore import vtkLight

        lights = {
            "Frontal": [((0, 0, 1), 1.0)],
            "Estúdio": [((-0.7, 0.9, 1.4), 0.85), ((0.8, -0.25, 1), 0.35)],
            "Lateral": [((1, 0.45, 0.65), 1.0), ((-0.6, 0, 0.4), 0.18)],
        }
        configs = lights[preset]
        self.renderer.AutomaticLightCreationOff()
        self.renderer.RemoveAllLights()
        for position, intensity in configs:
            light = vtkLight()
            light.SetLightTypeToCameraLight()
            light.SetPosition(*position)
            light.SetFocalPoint(0, 0, 0)
            light.SetIntensity(intensity)
            self.renderer.AddLight(light)
        self.lighting = preset

    def apply_style(self):
        getattr(self.mapper, STYLES[self.style])()
        self.mapper.SetAtomicRadiusScaleFactor(self.mapper.GetAtomicRadiusScaleFactor() * self.atom_scale)
        self.mapper.SetBondRadius(self.mapper.GetBondRadius() * self.bond_scale)
        self.mapper.SetUseMultiCylindersForBonds(self.multiple)
        if self.aromatic_actor is not None:
            self.aromatic_actor.SetVisibility(self.multiple and self.style != "Esferas vdW")

    def annotate(self, selection, contacts=None):
        self.last_annotation = (list(selection), contacts)
        from .annotations import annotations

        for actor in self.extras:
            self.renderer.RemoveActor(actor)
        self.extras = []
        if self.positions is not None:
            self.extras = annotations(self.numbers, self.positions, selection, self.all_labels, contacts, self.atom_notes)
            from .annotations import selection_ring

            for atom in selection:
                i = atom - 1
                self.extras.append(
                    selection_ring(
                        self.positions[i], self.atom_radius(self.numbers[i]), self.renderer.GetActiveCamera()
                    )
                )
        for actor in self.extras:
            self.renderer.AddActor(actor)
        self.window.Render()

    def set_style(self, style):
        self.style = style
        self.apply_style()
        self.annotate(*getattr(self, "last_annotation", ([], None)))

    def pick(self, x, y):
        return self.pick_part(x, y)[0]

    def pick_part(self, x, y, radius=0):
        if self.molecule is None:
            return None, None
        selector = vtkOpenGLHardwareSelector()
        selector.SetRenderer(self.renderer)
        selector.SetFieldAssociation(vtkDataObject.FIELD_ASSOCIATION_POINTS)
        width, height = self.window.GetSize()
        selector.SetArea(max(0, x-radius), max(0, y-radius), min(width-1, x+radius), min(height-1, y+radius))
        selection = selector.Select()
        atom_ids = vtkIdTypeArray()
        self.mapper.GetSelectedAtoms(selection, atom_ids)
        if atom_ids.GetNumberOfValues():
            return self.atom_ids[atom_ids.GetValue(0)], None
        ids = vtkIdTypeArray()
        self.mapper.GetSelectedBonds(selection, ids)
        if ids.GetNumberOfValues():
            bond = self.molecule.GetBond(ids.GetValue(0))
            return None, (bond.GetBeginAtomId(), bond.GetEndAtomId())
        return None, None
