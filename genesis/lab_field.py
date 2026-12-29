"""Bounded, render-only field sprites. No references to live cells or worlds."""
from math import cos, hypot, pi, sin, tau

from .lab_art import GRAINS, cell_master, plate_surface, pose_index, rasterize, sprite_blit
from .lab_controls import arc
from .lab_layout import Rect
from .lab_masters import MASTERS
from .lab_style import MOTION, RADII, clear_type_cache
from .lab_terrain import draw_spread
from .neural import HEIGHT, NICHES, WIDTH
from .sprite_cache import surface_cache


def display_radius(predator, size, camera_scale):
    return max(7 if predator else 5, round(1.25 * size * camera_scale))


def heading_index(heading):
    """Map a neural heading in radians to one of 48 clockwise orientations."""
    return round(heading * 48 / tau) % 48


def cell_key(predator, cell_id, radius, heading, device_scale):
    radius = max(7 if predator else 5, round(radius))
    if radius > 20:
        radius = min(90, 2 * round(radius / 2))
    return predator, 0 if predator else pose_index(cell_id), radius, heading_index(heading), device_scale


@surface_cache(1024, 16 * 1024 * 1024)
def cell_pool(predator, pose, radius, direction, device_scale):
    name = cell_master(predator, pose)
    return rasterize(MASTERS[name], device_scale * radius / (7 if predator else 5), direction * 7.5)


def cell_surface(predator, cell_id, radius, heading=0, *, device_scale=1):
    """Pass display_radius(...) and a heading in radians. ID zero gives legend glide."""
    return cell_pool(*cell_key(predator, cell_id, radius, heading, device_scale))


@surface_cache(128, 4 * 1024 * 1024)
def terrain_pool(name, radius, device_scale):
    return rasterize(MASTERS[name], device_scale * radius / (24 if name == "rock" else 1))


def food_surface(kind, camera_scale=1, *, device_scale=1):
    if kind not in (0, 1, 2):
        raise ValueError(kind)
    return terrain_pool(GRAINS[kind], max(0.8, camera_scale), device_scale)


def rock_surface(radius, camera_scale=1, *, device_scale=1):
    return terrain_pool("rock", radius * camera_scale, device_scale)


def invalidate():
    """Drop all scale-specific assets on a DPI or interface-scale change."""
    cell_pool.cache_clear()
    terrain_pool.cache_clear()
    plate_surface.cache_clear()
    clear_type_cache()


class PoseBuffer:
    def __init__(self, frame):
        self.previous = self.current = frame.cells
        self.tick = frame.tick
        self.rings = []

    def commit(self):
        self.previous = self.current
        self.rings.clear()

    def observe(self, frame, running, now_ms):
        self.previous, self.current = self.current, frame.cells
        if not running or self.tick + 1 != frame.tick:
            self.commit()
        else:
            for i in sorted(self.current.keys() - self.previous.keys()):
                c = self.current[i]
                if c.parent:
                    self.rings.append((now_ms, c.x, c.y, c.predator))
            self.rings = self.rings[-48:]
        self.tick = frame.tick

    def interpolate(self, fraction=1):
        t = min(1, max(0, fraction))
        for i, c in self.current.items():
            p = self.previous.get(i)
            if t == 1 or p is None or p is c:
                yield i, (c.x, c.y, c.heading)
            else:
                angle = (c.heading - p.heading + pi) % tau - pi
                yield i, (p.x+t*(c.x-p.x), p.y+t*(c.y-p.y), p.heading+t*angle)

    def ripple_batch(self, now_ms):
        for start, x, y, predator in self.rings:
            t = (now_ms-start) / MOTION["ripple"]
            if 0 <= t < 1:
                yield x, y, 8+12*t, "rust" if predator else "prey"


def _contours():
    for k, (cx, cy) in enumerate(NICHES):
        rays = []
        for j in range(72):
            a = j*pi/36
            r = 140*(1 + .073*sin(3*a+3*k) + .048*cos(5*a+k) + .016*sin(9*a+k))
            rays.append((r*cos(a), r*sin(a)))
        for i, f in enumerate((1.60, 1.38, 1.16, 1, .84, .68, .52, .36)):
            yield k, i, tuple((cx+f*x, cy+f*y) for x, y in rays)


CONTOURS = tuple(_contours())


def _overlaps(box, x, y, radius):
    return hypot(max(box.x-x, x-box.right, 0), max(box.y-y, y-box.bottom, 0)) < radius


def place_tag(bounds, center, radius, width, blockers, preferred=None):
    """Return quadrant signs and label, preserving a clear prior placement."""
    x, y = center
    options = [(1,-1), (-1,-1), (1,1), (-1,1)]
    options.sort(key=lambda q: q != preferred)
    for dx, dy in options:
        left = x + dx*(radius+11) - (width if dx < 0 else 0)
        top = y + dy*(radius+10) - (30 if dy < 0 else 0)
        box = Rect(left, top, width, 30)
        if (left >= bounds.x and top >= bounds.y and box.right <= bounds.right
                and box.bottom <= bounds.bottom and not any(_overlaps(box, *b) for b in blockers)):
            return (dx, dy), box
    return None, None


class FieldPainter:
    def __init__(self):
        self.grid = self.contours = True
        self.spread = False
        self.background = self.cache_key = None
        self.tag = self.quadrant = self.subject = None
        self.marks = {}

    def prepare(self, camera, poses, cells):
        self.marks = {}
        for i, (x, y, angle) in poses.items():
            c = cells[i]
            r = display_radius(c.predator, c.genome.size, camera.scale)
            radius = cell_key(c.predator, i, r, angle, 1)[2]
            self.marks[i] = (*camera.world_to_screen(x, y), radius, angle)

    def draw_water(self, p, camera):
        at = camera.world_to_screen
        s = camera.scale
        if self.contours:
            for k, i, polygon in CONTOURS:
                points = [at(*point) for point in polygon]
                if i in (0, 3):
                    p.polygon(points, "bay" if i == 0 else "deep")
                p.line(points + points[:1], "tide", (1.4 if i == 3 else .9)*s,
                       (3*s, 4*s) if i % 2 == 0 else None)
                if i == 7:
                    x, y = at(*NICHES[k])
                    p.line([(x-8*s,y), (x+8*s,y)], "edge", s)
                    p.line([(x,y-8*s), (x,y+8*s)], "edge", s)
                    p.line(arc(x, y, 11*s), "edge", s, (2*s, 4*s))
        if self.grid:
            for u in range(50, WIDTH, 50):
                for v in range(50, HEIGHT, 50):
                    x, y = at(u, v)
                    if u % 100 or v % 100:
                        p.circle(x, y, s, "tide")
                    else:
                        p.line([(x-4*s,y), (x+4*s,y)], "tide", 1.5*s)
                        p.line([(x,y-4*s), (x,y+4*s)], "tide", 1.5*s)

    def draw_rocks(self, p, camera, obstacles):
        for x, y, radius in obstacles:
            center = camera.world_to_screen(x, y)
            if _overlaps(p.clip, *center, radius*camera.scale+2):
                sprite = rock_surface(radius, camera.scale, device_scale=p.scale)
                p.target.blit(*sprite_blit(sprite, p.point(*center)))

    def draw_food(self, p, camera, food):
        s = camera.scale
        sprites = [food_surface(k, s, device_scale=p.scale) for k in range(3)]
        batch = []
        for _, x, y, kind in food:
            center = camera.world_to_screen(x, y)
            if _overlaps(p.clip, *center, 5*max(.8, s)):
                batch.append(sprite_blit(sprites[kind], p.point(*center)))
        if batch:
            p.target.blits(batch, False)

    def draw_sense(self, p, camera, cell):
        x, y, _, heading = self.marks[cell.id]
        r = cell.genome.sense * camera.scale
        a = cell.genome.fov
        p.line(arc(x, y, r, heading, steps=max(64, round(r/2))), "blue", 1.35, (4, 5))
        p.line([(x, y), *arc(x, y, r, heading-a, 2*a), (x, y)], "blue", 1.6)

    def draw_cells(self, p, cells, selected):
        batch = []
        for i in sorted(cells, key=lambda i: (i == selected, cells[i].predator, i)):
            x, y, radius, angle = self.marks[i]
            if _overlaps(p.clip, x, y, radius*2+2):
                sprite = cell_surface(cells[i].predator, i, radius, angle, device_scale=p.scale)
                batch.append(sprite_blit(sprite, p.point(x, y)))
        if batch:
            p.target.blits(batch, False)

    def blockers(self, camera, frame):
        at = camera.world_to_screen
        obstacles = [(u, v, size+4) for u, v, size, _ in self.marks.values()]
        obstacles.extend((*at(u, v), size*camera.scale) for u, v, size in frame.obstacles)
        obstacles.extend((*at(u, v), (2.8, 4.5, 4.1)[kind]*max(.8, camera.scale)+4)
                         for _, u, v, kind in frame.food)
        return obstacles

    def draw_selection(self, p, selected, obstacles, hidden):
        x, y, r, _ = self.marks[selected]
        r += 7
        p.circle(x, y, r, "sheet", 5)
        p.circle(x, y, r, "blue", 2.5)
        if hidden:
            self.tag = None
            return
        label = f"#{selected}"
        width = max(62, p.measure(label, "data_bold")+20)
        self.quadrant, self.tag = place_tag(p.clip, (x,y), r, width, obstacles, self.quadrant)
        if self.tag:
            dx, dy = self.quadrant
            p.line([(x+dx*.7*r, y+dy*.7*r), (x+dx*(r+12), y+dy*(r+12))], "blue", 1.8)
            p.box(self.tag, "blue", radius=RADII["tag"])
            p.text(label, self.tag.x+width/2, self.tag.y+20, "data_bold", "sheet", "center")

    def draw_rulers(self, p, camera, bounds):
        if self.grid:
            # Plate 10 scales the marginal ticks with the fitted field.
            scale = min(1, camera.scale)
            for vertical, maximum in ((True, WIDTH), (False, HEIGHT)):
                for n in range(0, maximum+1, 20):
                    x, y = camera.world_to_screen(n, n)
                    size = (4 if n % 100 else 9)*scale
                    for sign in (1, -1):
                        if vertical:
                            start = bounds.y if sign == 1 else bounds.bottom
                            p.line([(x, start), (x, start+sign*size)], "edge")
                        else:
                            start = bounds.x if sign == 1 else bounds.right
                            p.line([(start, y), (start+sign*size, y)], "edge")
        p.box(bounds, "edge", 1)

    def draw(self, p, camera, frame, selected, rings, hovered=None, *, spread=(), hidden=False):
        if self.subject != selected:
            self.subject, self.tag, self.quadrant = selected, None, None
        bounds = p.layout.world_rect(camera)
        with p.local(clip=bounds):
            if p.target is not None:
                key = (bounds, camera.x, camera.y, camera.scale, p.scale, p.layout.visible,
                       self.contours, self.grid, frame.obstacles)
                rect = p.target.get_clip()
                if key == self.cache_key and self.background is not None:
                    p.target.blit(self.background, rect)
                else:
                    self.draw_water(p, camera)
                    self.draw_rocks(p, camera, frame.obstacles)
                    self.cache_key, self.background = key, None
                    if 0 < rect.w*rect.h*4 <= 20*1024**2:
                        self.background = p.target.subsurface(rect).copy()
            blockers = self.blockers(camera, frame) if spread or selected in self.marks else []
            if spread:
                blockers.extend(draw_spread(p, camera, spread, blockers))
            if p.target is not None:
                self.draw_food(p, camera, frame.food)
            if selected in self.marks:
                self.draw_sense(p, camera, frame.cells[selected])
            for x, y, radius, color in rings:
                p.circle(*camera.world_to_screen(x, y), radius, color, 1.4)
            if p.target is not None:
                self.draw_cells(p, frame.cells, selected)
            if hovered in self.marks and hovered != selected:
                x, y, r, _ = self.marks[hovered]
                p.circle(x, y, r+4, "sheet", 5)
                p.circle(x, y, r+4, "ink", 1)
            if selected in self.marks:
                self.draw_selection(p, selected, blockers, hidden)
            else:
                self.tag = self.quadrant = None
            self.draw_rulers(p, camera, bounds)
