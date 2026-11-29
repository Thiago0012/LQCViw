"""Non-pickable labels, distance guides and geometric contact lines."""

import numpy as np
from vtkmodules.vtkCommonCore import vtkPoints
from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPolyData
from vtkmodules.vtkRenderingCore import vtkActor, vtkCoordinate, vtkPolyDataMapper, vtkTextActor

from ..analysis.geometry import angle, dihedral, distance
from ..io.xyz import ELEMENTS


def segments(pairs, color, dashed=False):
    points, lines = vtkPoints(), vtkCellArray()
    for a, b in pairs:
        count = min(80, max(2, round(np.linalg.norm(b - a) / 0.2))) if dashed else 1
        for step in range(count):
            i = points.InsertNextPoint(*(a + (b - a) * step / count))
            j = points.InsertNextPoint(*(a + (b - a) * (step + (0.55 if dashed else 1)) / count))
            lines.InsertNextCell(2)
            lines.InsertCellPoint(i)
            lines.InsertCellPoint(j)
    data = vtkPolyData()
    data.SetPoints(points)
    data.SetLines(lines)
    mapper = vtkPolyDataMapper()
    mapper.SetInputData(data)
    actor = vtkActor()
    actor.SetMapper(mapper)
    actor.GetProperty().SetColor(*color)
    actor.GetProperty().SetLineWidth(2.0)
    actor.PickableOff()
    actor.UseBoundsOff()
    return actor


def label(point, text, selected=False, offset=(10, 16)):
    anchor = vtkCoordinate()
    anchor.SetCoordinateSystemToWorld()
    anchor.SetValue(*point)
    actor = vtkTextActor()
    position = actor.GetPositionCoordinate()
    position.SetCoordinateSystemToDisplay()
    position.SetReferenceCoordinate(anchor)
    position.SetValue(*offset, 0)
    actor.SetInput(text)
    prop = actor.GetTextProperty()
    prop.SetFontSize(16 if selected else 13)
    prop.SetBold(selected)
    prop.SetColor(0.09, 0.23, 0.45)
    prop.SetBackgroundColor(1, 1, 1)
    prop.SetBackgroundOpacity(0.86)
    actor.PickableOff()
    actor.UseBoundsOff()
    return actor


def annotations(numbers, points, selected, all_labels, contacts, atom_notes=None):
    actors = []
    selection = {i - 1 for i in selected}
    indices = range(len(points)) if all_labels and len(points) <= 300 else sorted(selection)
    for i in indices:
        text = f"{ELEMENTS[numbers[i]]}{i + 1}"
        if atom_notes and i+1 in atom_notes:
            text += "  " + atom_notes[i+1]
        actors.append(label(points[i], text, i in selection))
    if len(selected) >= 2:
        anchors = points[np.array(selected) - 1]
        actors.append(segments(zip(anchors, anchors[1:]), (0.12, 0.35, 0.85), True))
        fn, unit = {2: (distance, "Å"), 3: (angle, "°"), 4: (dihedral, "°")}[len(selected)]
        try:
            actors.append(label(anchors.mean(axis=0), f"{fn(*anchors):.3f} {unit}", True, offset=(-12, -27)))
        except ValueError:
            pass
    if contacts:
        from ..analysis.interactions import DISPLAY_LIMIT, contact_point

        for key, color in (("contact", (0.62, 0.34, 0.71)), ("hydrogen", (0.05, 0.48, 0.64)),
                           ("halogen", (0.24, 0.55, 0.33)), ("chalcogen", (0.75, 0.48, 0.08)),
                           ("stack", (0.26, 0.36, 0.69)), ("cation_pi", (0.73, 0.29, 0.40)),
                           ("anion_pi", (0.10, 0.53, 0.57)), ("salt", (0.77, 0.24, 0.31))):
            if contacts.get(key):
                actors.append(
                    segments(((contact_point(points,i), contact_point(points,j)) for i,j in contacts[key][:DISPLAY_LIMIT]), color, True)
                )
    return actors


def selection_ring(point, radius, camera):
    from vtkmodules.vtkFiltersSources import vtkRegularPolygonSource
    from vtkmodules.vtkRenderingCore import vtkFollower

    circle = vtkRegularPolygonSource()
    circle.SetNumberOfSides(80)
    circle.SetRadius(max(0.08, radius) * 1.12)
    circle.GeneratePolygonOff()
    mapper = vtkPolyDataMapper()
    mapper.SetInputConnection(circle.GetOutputPort())
    ring = vtkFollower()
    ring.SetMapper(mapper)
    ring.SetCamera(camera)
    ring.SetPosition(*point)
    ring.GetProperty().SetColor(0.05, 0.38, 0.86)
    ring.GetProperty().SetLineWidth(2.5)
    ring.GetProperty().LightingOff()
    ring.PickableOff()
    ring.UseBoundsOff()
    return ring


def displacement_arrows(points, vectors):
    from vtkmodules.util.numpy_support import numpy_to_vtk
    from vtkmodules.vtkFiltersSources import vtkArrowSource
    from vtkmodules.vtkRenderingCore import vtkGlyph3DMapper

    anchors = vtkPoints()
    anchors.SetData(numpy_to_vtk(np.ascontiguousarray(points), deep=True))
    data = vtkPolyData()
    data.SetPoints(anchors)
    array = numpy_to_vtk(np.ascontiguousarray(vectors), deep=True)
    array.SetName("displacement")
    data.GetPointData().SetVectors(array)
    arrow = vtkArrowSource()
    mapper = vtkGlyph3DMapper()
    mapper.SetInputData(data)
    mapper.SetSourceConnection(arrow.GetOutputPort())
    mapper.SetOrientationArray("displacement")
    mapper.SetScaleArray("displacement")
    mapper.SetScaleModeToScaleByMagnitude()
    mapper.ScalarVisibilityOff()
    actor = vtkActor()
    actor.SetMapper(mapper)
    actor.GetProperty().SetColor(0.12, 0.42, 0.77)
    actor.PickableOff()
    actor.UseBoundsOff()
    return actor


def comparison_actor(positions, bonds):
    from vtkmodules.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray

    pts = vtkPoints()
    pts.SetData(numpy_to_vtk(np.ascontiguousarray(positions), deep=True))
    mesh = vtkPolyData()
    mesh.SetPoints(pts)
    vertices = vtkCellArray()
    vertices.SetData(1, numpy_to_vtkIdTypeArray(np.arange(len(positions), dtype=np.int64), deep=True))
    mesh.SetVerts(vertices)
    if len(bonds):
        lines = vtkCellArray()
        lines.SetData(
            2, numpy_to_vtkIdTypeArray(np.asarray(bonds, dtype=np.int64)[:, :2].flatten(), deep=True)
        )
        mesh.SetLines(lines)
    mapper = vtkPolyDataMapper()
    mapper.SetInputData(mesh)
    actor = vtkActor()
    actor.SetMapper(mapper)
    actor.GetProperty().SetColor(0.04, 0.61, 0.59)
    actor.GetProperty().SetLineWidth(3)
    actor.GetProperty().SetPointSize(6)
    actor.GetProperty().LightingOff()
    actor.PickableOff()
    return actor


def periodic_actor(points, cells, *, surface=False):
    from vtkmodules.vtkCommonCore import vtkPoints
    from vtkmodules.vtkCommonDataModel import vtkPolyData, vtkCellArray
    from vtkmodules.vtkRenderingCore import vtkActor, vtkPolyDataMapper

    vertices = vtkPoints()
    for xyz in points:
        vertices.InsertNextPoint(*xyz)
    connectivity = vtkCellArray()
    for ids in cells:
        connectivity.InsertNextCell(len(ids))
        for vertex in ids:
            connectivity.InsertCellPoint(int(vertex))
    data = vtkPolyData()
    data.SetPoints(vertices)
    if surface:
        data.SetPolys(connectivity)
    else:
        data.SetLines(connectivity)
    mapper = vtkPolyDataMapper()
    mapper.SetInputData(data)
    actor = vtkActor()
    actor.SetMapper(mapper)
    actor.PickableOff()
    material = actor.GetProperty()
    material.SetColor(*((0.20, 0.54, 0.76) if surface else (0.26, 0.36, 0.48)))
    material.SetOpacity(0.30 if surface else 0.85)
    material.SetLineWidth(1.5)
    return actor


def transition_lines(coords, pairs, strengths):
    """One VTK actor with independent RGBA per calibrated pair."""
    from vtkmodules.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray

    points = vtkPoints()
    points.SetData(numpy_to_vtk(np.asarray(coords, dtype=np.float32), deep=True))
    lines = vtkCellArray()
    lines.SetData(2, numpy_to_vtkIdTypeArray(np.asarray(pairs, dtype=np.int64).ravel(), deep=True))
    data = vtkPolyData()
    data.SetPoints(points)
    data.SetLines(lines)
    rgba = np.empty((len(pairs), 4), dtype=np.uint8)
    rgba[:, :3] = (28, 116, 124)
    rgba[:, 3] = np.rint(255 * np.clip((strengths - 0.1) / 0.8, 0, 1))
    data.GetCellData().SetScalars(numpy_to_vtk(rgba, deep=True))
    mapper = vtkPolyDataMapper()
    mapper.SetInputData(data)
    mapper.SetScalarModeToUseCellData()
    mapper.SetColorModeToDirectScalars()
    actor = vtkActor()
    actor.SetMapper(mapper)
    actor.GetProperty().SetLineWidth(3)
    actor.GetProperty().LightingOff()
    actor.ForceTranslucentOn()
    actor.PickableOff()
    return actor

def aromatic_marks(points, bonds):
    """Offset dashed marks towards the aromatic network in an explicit MDL table."""
    edges = [(int(row[0]), int(row[1])) for row in bonds if len(row) == 3 and row[2] == 4]
    if not edges:
        return None
    from collections import defaultdict

    adjacent = defaultdict(set)
    for i, j in edges:
        adjacent[i].add(j)
        adjacent[j].add(i)
    marks = []
    for i, j in edges:
        others = (adjacent[i] | adjacent[j]) - {i,j}
        direction = points[j] - points[i]
        length = np.linalg.norm(direction)
        if not others or length < 1e-6:
            continue
        axis = direction / length
        inward = points[list(others)].mean(axis=0) - (points[i] + points[j])/2
        inward -= (inward @ axis) * axis
        norm = np.linalg.norm(inward)
        if norm > 1e-6:
            offset = 0.18 * inward / norm
            marks.append((points[i] + 0.12 * direction + offset, points[j] - 0.12 * direction + offset))
    return segments(marks, (0.25, 0.34, 0.42), dashed=True) if marks else None
