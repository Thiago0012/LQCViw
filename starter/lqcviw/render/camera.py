"""Frame the visible molecular bounds with a margin in both viewport axes."""

from itertools import product
from math import radians, tan

import numpy as np


def frame_all(renderer, bounds=None):
    if bounds is None:
        renderer.ResetCamera()
    else:
        renderer.ResetCamera(bounds)
        camera = renderer.GetActiveCamera()
        center = np.asarray(camera.GetFocalPoint())
        forward = np.asarray(camera.GetDirectionOfProjection())
        right = np.cross(forward, camera.GetViewUp())
        right /= np.linalg.norm(right)
        up = np.cross(right, forward)
        offsets = np.array(list(product(bounds[:2], bounds[2:4], bounds[4:]))) - center
        aspect = max(0.01, renderer.GetTiledAspectRatio())
        half_height = np.maximum(np.abs(offsets @ up), np.abs(offsets @ right) / aspect)
        scale = max(0.1, max(half_height) * 1.12)
        distance = max(
            1.0, max(half_height * 1.12 / tan(radians(camera.GetViewAngle() / 2)) - offsets @ forward)
        )
        camera.SetPosition(*(center - distance * forward))
        camera.SetParallelScale(scale)
    renderer.ResetCameraClippingRange()


def set_orthographic(renderer, enabled):
    renderer.GetActiveCamera().SetParallelProjection(enabled)
    renderer.ResetCameraClippingRange()


def molecular_plane(renderer, positions):
    """Orient along the least-squares plane normal, keeping the longest axis horizontal."""
    points = np.asarray(positions)
    if len(points) < 3:
        raise ValueError("O plano médio requer pelo menos três átomos não colineares.")
    centered = points - points.mean(axis=0)
    values, axes = np.linalg.eigh(centered.T @ centered)
    if values[1] <= 1e-12 or values[1] - values[0] <= 1e-8 * values[2]:
        raise ValueError("A geometria não define uma normal única para o plano médio.")
    camera = renderer.GetActiveCamera()
    normal, up = axes[:, 0], axes[:, 1]
    if np.dot(normal, camera.GetDirectionOfProjection()) > 0:
        normal = -normal
    if np.dot(up, camera.GetViewUp()) < 0:
        up = -up
    center = points.mean(axis=0)
    camera.SetFocalPoint(*center)
    camera.SetPosition(*(center + normal * max(camera.GetDistance(), 1)))
    camera.SetViewUp(*up)
