"""Shared logical drawing coordinates and hit regions for Littoral sheets."""
from contextlib import contextmanager
from dataclasses import dataclass
from math import atan2, cos, hypot, pi, sin, sqrt, tau

from . import lab_art, lab_style
from .lab_layout import Rect
from .lab_masters import Path
from .lab_style import COLORS, RADII, TYPE, control_baseline, focus_rect, small_surface


def arc(x, y, r, start=0, sweep=tau, steps=64):
    return [(x + r*cos(start + sweep*i/steps), y + r*sin(start + sweep*i/steps))
            for i in range(steps + 1)]


def _icon(name, color, scale):
    # Plates 01–04, centered in a 20 px slot.
    lines = {
        "book": [((0,-5), (-4,-8,-9,-7), (-9,6), (-4,5,0,8), (4,5,9,6),
                  (9,-7), (4,-8,0,-5), (0,8))],
        "export": [((0,-8),(0,3)), ((-5,-2),(0,3),(5,-2)), ((-8,3),(-8,8),(8,8),(8,3))],
        "chevron": [((-5,-2),(0,3),(5,-2))],
        "step": [((-7,-7),(3,0),(-7,7),(-7,-7)), ((7,-7),(7,7))],
        "minus": [((-6,0),(6,0))],
        "plus": [((-6,0),(6,0)), ((0,-6),(0,6))],
        "fit": [((-8,-3),(-8,-8),(-3,-8)), ((3,-8),(8,-8),(8,-3)),
                ((8,3),(8,8),(3,8)), ((-3,8),(-8,8),(-8,3))],
        "follow": [((0,-10),(0,-5)), ((-10,0),(-5,0)), ((0,10),(0,5)), ((10,0),(5,0))],
        "arrow": [((-8,0),(8,0)), ((2,-6),(8,0),(2,6))],
        "check": [((-7,0),(-2,5),(7,-6))],
        "key": [((-9,-6),(9,-6),(9,6),(-9,6),(-9,-6)), ((-4,3),(4,3)),
                ((-6,-2),(-5,-2)), ((-1,-2),(0,-2)), ((4,-2),(5,-2))],
        "close": [((-5,-5),(5,5)), ((5,-5),(-5,5))],
        "repeat": [((-8,-8),(-8,-2),(-2,-2))],
    }
    shapes = [Path(points, None, color, 1.8) for points in lines.get(name, ())]
    if name == "follow":
        shapes.append(Path(tuple(arc(0, 0, 7)), None, color, 1.7))
    elif name == "repeat":
        d = sqrt(64 / 37 - .25)
        x, y = -7.5 + 6*d, 1 - d
        a = atan2(-2-y, -8-x)
        shapes.append(Path(tuple(arc(x, y, 8, a, (atan2(4-y, -7-x)-a) % tau)), None, color, 1.8))
    elif name == "play":
        shapes.append(Path(((-5,-8), (7,0), (-5,8)), color, closed=True))
    elif name == "pause":
        for x in (-6, 2):
            shapes.append(Path(((x,-7),(x+4,-7),(x+4,7),(x,7)), color, closed=True))
    return lab_art.rasterize(shapes, scale)


def icon(target, name, device_center, color, device_scale):
    surface = small_surface(_icon, name, color, device_scale)
    target.blit(*lab_art.sprite_blit(surface, device_center))


def dashes(points, pattern):
    """Maintain dash phase across polyline vertices."""
    remaining = pattern[0]
    on = True
    for (x, y), (u, v) in zip(points, points[1:]):
        distance = hypot(u-x, v-y)
        start = 0
        while start < distance:
            end = min(distance, start + remaining)
            if on:
                yield [(x + (u-x)*t/distance, y + (v-y)*t/distance) for t in (start, end)]
            remaining -= end - start
            if remaining < 1e-8:
                on = not on
                remaining = pattern[0 if on else 1]
            start = end


@dataclass(frozen=True)
class Target:
    key: str
    rect: Rect
    visible: Rect | None
    enabled: bool
    region: str
    hint: str
    group: str | None
    selected: bool


class Canvas:
    """A local origin, one final DPI transform and the corresponding input targets.

    Pass target=None with a logical measure callback for a layout-only pass.
    """
    def __init__(self, target, layout, ui, measure=None):
        self.target, self.layout, self.ui = target, layout, ui
        self.scale = layout.scale
        self.measure = measure or (lambda value, style: lab_style.text_width(
            value, TYPE[style], scale=self.scale))
        self.x = self.y = 0
        self.clip = Rect(0, 0, layout.width, layout.height)
        self.region = "mast"
        self.targets = {}
        if target is not None:
            import pygame
            self.draw = pygame.draw

    @contextmanager
    def local(self, x=0, y=0, *, clip=None, region=None):
        """Offset relative to parent. Clip is in absolute logical coordinates."""
        saved = self.x, self.y, self.clip, self.region
        self.x += x
        self.y += y
        self.region = region or self.region
        if clip:
            self.clip = self.clip.clip(clip)
            if self.target is not None:
                old = self.target.get_clip()
                self.target.set_clip(old.clip(self.layout.device_rect(self.clip)))
        try:
            yield self
        finally:
            if clip and self.target is not None:
                self.target.set_clip(old)
            self.x, self.y, self.clip, self.region = saved

    def point(self, x, y):
        return self.layout.device((self.x+x, self.y+y))

    def rect(self, r):
        x, y, w, h = r
        return Rect(x+self.x, y+self.y, w, h)

    def box(self, r, color, width=0, radius=0):
        if self.target is not None and r[2] > 0 and r[3] > 0:
            self.draw.rect(self.target, COLORS[color], self.layout.device_rect(self.rect(r)),
                           round(width*self.scale), border_radius=round(radius*self.scale))

    def line(self, points, color="rule", width=1, dash=None):
        if self.target is None:
            return
        for path in dashes(points, dash) if dash else (points,):
            self.draw.lines(self.target, COLORS[color], False, [self.point(*p) for p in path],
                            max(1, round(width*self.scale)))

    def polygon(self, points, color):
        if self.target is not None:
            self.draw.polygon(self.target, COLORS[color], [self.point(*p) for p in points])

    def circle(self, x, y, radius, color, width=0):
        if self.target is not None:
            self.draw.circle(self.target, COLORS[color], self.point(x, y),
                             max(1, round((radius+width/2)*self.scale)),
                             max(1, round(width*self.scale)) if width else 0)

    def text(self, value, x, y, style="body", color="ink", align="left", limit=None, *, cache=True):
        if self.target is not None:
            v = self.layout.visible
            lab_style.draw_text(self.target, str(value), (x+self.x-v.x, y+self.y-v.y),
                                TYPE[style], color, align=align, scale=self.scale, max_width=limit, cache=cache)

    def wrap(self, text, width=344, style="body"):
        return lab_style.wrap_lines(text, width, measure=lambda s: self.measure(s, style))

    def pair(self, label, value, y):
        self.text(label, 0, y, color="muted")
        self.text(value, 344, y, "data", align="right")

    def rule(self, y):
        self.box((0, y, 344, 1), "rule")

    def icon(self, name, x, y, color="ink", factor=1):
        if self.target is not None:
            icon(self.target, name, self.point(x, y), color, self.scale*factor)

    def glyph(self, name, x, y, factor, angle=0):
        if self.target is not None:
            if name == "engraving":
                sprite = lab_art.engraving(factor, angle, device_scale=self.scale)
            elif name == "predator-detail":
                sprite = lab_art.predator_detail(factor, angle, device_scale=self.scale)
            elif name == "mark":
                sprite = lab_art.mark(self.scale*factor)
            else:
                sprite = lab_art.glyph(name, factor, angle, device_scale=self.scale)
            self.target.blit(*lab_art.sprite_blit(sprite, self.point(x, y)))

    def register(self, key, r, enabled=True, hint="", group=None, selected=False):
        rect = self.rect(r)
        visible = self.clip.clip(rect)
        if visible.h < 24 or not visible.w:
            visible = None
        self.targets[key] = Target(key, rect, visible, enabled, self.region, hint, group, selected)
        return visible

    def focus(self, key, r, inset=False):
        if self.ui.focus == key:
            self.box(focus_rect(r, inset), "blue", 2, RADII["focus"])

    def button(self, key, r, label, symbol=None, *, primary=False, enabled=True,
               selected=False, hint="", destructive=False, flat=False):
        x, y, w, h = r
        if not self.register(key, r, enabled, hint or (label if w == 40 else "")):
            return
        down = self.ui.pressed == key and enabled
        over = self.ui.hover == key
        radius = RADII["button"]
        if not enabled:
            self.box(r, "wash", radius=radius)
            corners = [(x+w-radius, y+radius), (x+w-radius, y+h-radius),
                       (x+radius, y+h-radius), (x+radius, y+radius)]
            points = [p for i, pt in enumerate(corners)
                      for p in arc(*pt, radius-.5, (i-1)*pi/2, pi/2, 6)]
            self.line(points + points[:1], "muted", 1, (4, 3))
            color = "muted"
        elif primary or destructive:
            fill = "down" if down else "ink" if over else "rust" if destructive else "blue"
            self.box(r, fill, radius=radius)
            color = "sheet"
        elif flat and not (selected or down or over):
            color = "ink"
        else:
            self.box(r, "active" if selected or down else "hover" if over else "sheet", radius=radius)
            self.box(r, "blue" if selected or down else "edge", 1, radius)
            color = "blue" if down or selected or over else "ink"
        shift = int(down and (primary or destructive))
        if symbol:
            self.icon(symbol, x+(20 if w == 40 else 22), y+h/2+shift, color)
        if w > 40:
            self.text(label, x+w/2+(12 if symbol else 0), control_baseline(r)+shift,
                      "body_bold", color, "center")
        self.focus(key, r)

    def switch(self, key, y, checked, *, enabled=True, shortcut="", hint=""):
        """Full row target, with the switch centered at (318, y)."""
        r = (0, y-28, 344, 56)
        if not self.register(key, r, enabled, hint, selected=checked):
            return
        down, over = key == self.ui.pressed, key == self.ui.hover
        label = "ink" if enabled else "muted"
        self.text(key, 0, y+5, color=label)
        if shortcut or not enabled:
            self.text(shortcut if enabled else "Off", 260, y+5, "axis", "muted", "right")
        track = (292, y-14, 52, 28)
        if not enabled:
            fill, border = "wash", "muted"
        elif checked:
            fill = border = "down" if down else "ink" if over else "blue"
        else:
            fill, border = "down" if down else "hover" if over else "sheet", "edge"
        self.box(track, fill, radius=RADII["switch"])
        self.box(track, border, 1.5, RADII["switch"])
        self.circle(330 if checked else 306, y, 10, "sheet" if checked or down else "muted")
        if checked:
            self.icon("check", 306, y, "sheet", .7)
        self.focus(key, r, True)

    def segments(self, group, r, options, selected, enabled=True, *, disabled=None):
        x, y, w, h = r
        step = w / len(options)
        visible = self.rect(r).clip(self.clip).h >= 24
        if visible:
            self.box(r, "sheet" if enabled else "wash", radius=RADII["button"])
            self.box(r, "edge", 1, RADII["button"])
        for i, key in enumerate(options):
            left = x+i*step
            center = left+step/2
            rect = (left, y, step, h)
            reason = (disabled or {}).get(key, "")
            available = enabled and not reason
            active = key == selected and available
            if not self.register(key, rect, available, reason, group=group, selected=active):
                continue
            if i:
                self.line([(left, y+8), (left, y+h-8)])
            over = available and key in (self.ui.hover, self.ui.pressed)
            if reason:
                self.box((center-4, y+h-5, 8, 2), "muted")
            if active or over:
                self.box((left+2, y+2, step-4, h-4), "active" if active else "hover", radius=RADII["tag"])
                self.box((center-10, y+h-5, 20, 2), "blue")
            self.text(key, center, y+25, "body_bold" if active else "body",
                      "blue" if active or over else "muted", "center")
            self.focus(key, rect, True)

    def bar(self, y, height, total, parts):
        self.box((0, y, 344, height), "wash")
        if not total:
            return
        x = 0
        edges = []
        for amount, color in parts:
            if amount <= 0:
                continue
            if x:
                edges.append(x)
            width = min(344-x, 344 * amount / total)
            self.box((x, y, width, height), color)
            x += width
        for edge in edges:
            self.box((edge-1, y, 2, height), "sheet")
