"""Camera settings shared by viewport actions."""

def frame_all(renderer):
    renderer.ResetCamera()
    renderer.ResetCameraClippingRange()


def set_orthographic(renderer, enabled):
    renderer.GetActiveCamera().SetParallelProjection(enabled)
    renderer.ResetCameraClippingRange()
