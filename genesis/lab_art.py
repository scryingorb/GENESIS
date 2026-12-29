"""Littoral vector masters. Angles here are clockwise degrees in y-down space.

Art surfaces have premultiplied alpha after the single 2× reduction. Use
sprite_blit for both Surface.blit(*args) and Surface.blits(batches).
"""
from math import ceil, cos, hypot, radians, sin

from .lab_masters import Circle, MASTERS, Path
from .lab_style import COLORS, downsample, small_surface
from .sprite_cache import surface_cache


POSES = ("glide", "reach", "sweep")
PADDLERS = ("paddler", "paddler-reach", "paddler-sweep")
GRAINS = ("grain-a", "grain-b", "grain-c")
MONOCHROME = {"prey": "ink", "rust": "ink", "gold": "ink",
              "jade": "sheet", "clay": "sheet", "grain": "sheet", "sheet": "sheet"}


def pose_index(cell_id):
    return cell_id % 3


def pose_for(cell_id):
    return POSES[pose_index(cell_id)]


def cell_master(predator, pose):
    """Shared by field sprites and the Inspect and family keys."""
    return "hunter" if predator else PADDLERS[pose]


def _within_segment(p, start, end, tolerance):
    x, y = start
    dx, dy = end[0] - x, end[1] - y
    length2 = dx * dx + dy * dy
    t = ((p[0] - x) * dx + (p[1] - y) * dy) / length2 if length2 else 0
    t = max(0, min(1, t))
    return hypot(p[0] - x - t * dx, p[1] - y - t * dy) <= tolerance


def flatten_curve(points, tolerance=0.25):
    """de Casteljau subdivision of a quadratic or cubic in final device pixels."""
    if len(points) not in (3, 4) or tolerance <= 0:
        raise ValueError("Expected a quadratic or cubic with positive tolerance")
    result = [points[0]]

    def subdivide(row):
        if all(_within_segment(p, row[0], row[-1], tolerance) for p in row[1:-1]):
            result.append(row[-1])
            return
        left, right = [row[0]], [row[-1]]
        for _ in range(len(row) - 1):
            row = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(row, row[1:])]
            left.append(row[0])
            right.append(row[-1])
        subdivide(left)
        subdivide(right[::-1])

    subdivide(points)
    return result


def project(shapes, factor, angle=0, monochrome=False):
    """Transform first, then flatten. Retain floats until drawing on the 2× grid."""
    c, s = cos(radians(angle)) * factor, sin(radians(angle)) * factor

    def transform(x, y):
        return x * c - y * s, x * s + y * c

    def paint(token):
        return MONOCHROME[token] if monochrome and token else token

    for shape in shapes:
        fill, stroke = paint(shape.fill), paint(shape.stroke)
        width = shape.width * factor
        if isinstance(shape, Circle):
            yield Circle(transform(*shape.center), shape.radius * factor, fill, stroke, width)
            continue
        vertices = [transform(*shape.segments[0])]
        for segment in shape.segments[1:]:
            points = [transform(x, y) for x, y in zip(segment[::2], segment[1::2])]
            if len(points) == 1:
                vertices.extend(points)
            else:
                vertices.extend(flatten_curve([vertices[-1], *points])[1:])
        yield Path(tuple(vertices), fill, stroke, width, shape.closed)


def _extent(shape):
    if isinstance(shape, Circle):
        return max(map(abs, shape.center)) + shape.radius + shape.width / 2
    return max(abs(v) for pt in shape.segments for v in pt) + shape.width / 2


def _round_stroke(surface, points, closed, color, width):
    """Use normal offsets so a diagonal has the same weight as a horizontal."""
    import pygame

    if width <= 1:
        pygame.draw.lines(surface, color, closed, points)
        return
    r = width / 2
    for x, y in points:
        pygame.draw.circle(surface, color, (x, y), max(1, round(r)))
    for (x, y), (u, v) in zip(points, points[1:] + (points[:1] if closed else [])):
        length = hypot(u - x, v - y)
        if not length:
            continue
        a, b = (y - v) * r / length, (u - x) * r / length
        pygame.draw.polygon(surface, color, [(x + a, y + b), (u + a, v + b),
                                            (u - a, v - b), (x - a, y - b)])


def _diamond_layers(shape):
    # Grain B has mitered corners. Offset the sides before measuring the
    # surface, since a point projects farther than half the stroke width.
    a, b = (hypot(*pt) for pt in shape.segments[:2])
    delta = shape.width * hypot(a, b) / (2 * a * b)
    for color, factor in ((shape.stroke, 1 + delta), (shape.fill, 1 - delta)):
        corners = tuple((x * factor, y * factor) for x, y in shape.segments)
        yield Path(corners, color, closed=True)


def _draw(surface, shapes, center):
    import pygame

    def pixel(pt):
        return round(center + 2 * pt[0]), round(center + 2 * pt[1])

    for shape in shapes:
        if isinstance(shape, Circle):
            point = pixel(shape.center)
            if shape.stroke:
                outer = round(2 * shape.radius + shape.width)
                pygame.draw.circle(surface, COLORS[shape.stroke], point, max(1, outer))
            inner = round(2 * shape.radius - shape.width)
            pygame.draw.circle(surface, COLORS[shape.fill], point, max(1, inner))
            continue
        points = list(map(pixel, shape.segments))
        if shape.fill and len(points) >= 3:
            pygame.draw.polygon(surface, COLORS[shape.fill], points)
        if shape.stroke:
            _round_stroke(surface, points, shape.closed, COLORS[shape.stroke], shape.width * 2)


def rasterize(shapes, factor, angle=0, monochrome=False):
    import pygame

    projected = tuple(project(shapes, factor, angle, monochrome))
    if shapes is MASTERS["grain-b"]:
        projected = tuple(_diamond_layers(projected[0]))
    # Allow for inclusive polygon endpoints and keep the local origin
    # exactly at get_rect().center after reduction.
    side = 2 * (ceil(max(map(_extent, projected))) + 2)
    work = pygame.Surface((side * 2, side * 2), pygame.SRCALPHA, 32)
    _draw(work, projected, side)
    return downsample(work)


def sprite_blit(surface, center):
    """center is in device pixels."""
    import pygame

    rect = surface.get_rect(center=tuple(map(round, center)))
    return surface, rect, None, pygame.BLEND_PREMULTIPLIED


def _render_mark(device_scale):
    return rasterize(MASTERS["genesis-mark"], device_scale)


def mark(device_scale=1):
    return small_surface(_render_mark, device_scale)


@surface_cache(8, 8 * 1024 * 1024)
def plate_surface(name, scale, angle, device_scale):
    return rasterize(MASTERS[name], scale * device_scale, angle)


def engraving(scale=1, angle=0, *, device_scale=1):
    return plate_surface("engraving", scale, angle, device_scale)


def predator_detail(scale=1, angle=0, *, device_scale=1):
    return plate_surface("predator-detail", scale, angle, device_scale)


def glyph(name, scale=1, angle=0, *, device_scale=1, monochrome=False):
    """Field masters for keys and legends. Use 'paddler' for the glide legend."""
    if name not in (*PADDLERS, "hunter", *GRAINS):
        raise ValueError(name)
    return small_surface(_render_glyph, name, scale, angle, device_scale, monochrome)


def _render_glyph(name, scale, angle, device_scale, monochrome):
    return rasterize(MASTERS[name], scale * device_scale, angle, monochrome)
