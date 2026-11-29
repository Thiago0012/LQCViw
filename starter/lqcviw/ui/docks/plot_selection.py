"""Resolve overlapping PyQtGraph scatter markers using display coordinates."""


def clicked_point(item, points, event=None):
    if len(points) == 0:
        return None
    if len(points) == 1 or event is None:
        return points[0]
    cursor = event.scenePos()

    def distance_squared(point):
        delta = item.mapToScene(point.pos()) - cursor
        return delta.x() ** 2 + delta.y() ** 2

    return min(points, key=distance_squared)
