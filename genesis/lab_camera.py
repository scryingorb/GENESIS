"""Picking and tracking share the camera and presented positions with the field."""
from dataclasses import dataclass
from math import dist


def pick_pose(point, marks):
    hits = []
    for i, (x, y, radius, _) in marks.items():
        distance = dist(point, (x, y))
        if distance <= max(12, radius+3):
            hits.append((distance, i))
    return [i for _, i in sorted(hits)]


@dataclass
class Picker:
    point: tuple | None = None
    when: float = 0
    hits: tuple = ()
    index: int = 0

    def cycle_hits(self, point, now_ms, marks):
        if (self.hits and self.point and dist(self.point, point) <= 4
                and 0 <= now_ms - self.when <= 500):
            for offset in range(1, len(self.hits)+1):
                index = (self.index + offset) % len(self.hits)
                if self.hits[index] in marks:
                    self.index = index
                    self.when = now_ms
                    return self.hits[index]
        self.point, self.when = point, now_ms
        self.index = 0
        self.hits = tuple(pick_pose(point, marks))
        return self.hits[0] if self.hits else None


def center(camera, x, y):
    camera.x, camera.y = x, y
    camera.clamp()


def follow(camera, pose, seconds, *, reduced=False, engage=False):
    x, y = pose[:2]
    if engage:
        if camera.zoom == 1:
            camera.zoom = min(camera.max_zoom, 1.728)
        center(camera, x, y)
    elif reduced:
        _, _, w, h = camera.viewport
        if abs(camera.x-x)*camera.scale > .3*w or abs(camera.y-y)*camera.scale > .3*h:
            center(camera, x, y)
    else:
        camera.follow(x, y, seconds)
