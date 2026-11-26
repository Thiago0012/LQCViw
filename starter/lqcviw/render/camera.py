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
