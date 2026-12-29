"""Littoral frame in half-open logical pixels. No display or world required."""
from dataclasses import dataclass, replace
from math import floor
from typing import NamedTuple

from .camera import Camera
from .lab_style import PAGE_MARGIN
from .neural import HEIGHT, WIDTH


class Rect(NamedTuple):
    x: float
    y: float
    w: float
    h: float

    @property
    def right(self):
        return self.x + self.w

    @property
    def bottom(self):
        return self.y + self.h

    def contains(self, point):
        x, y = point
        return self.x <= x < self.right and self.y <= y < self.bottom

    def clip(self, other):
        x, y = max(self.x, other.x), max(self.y, other.y)
        return Rect(x, y, max(0, min(self.right, other.right) - x),
                    max(0, min(self.bottom, other.bottom) - y))


TARGET = (1440, 960)
MINIMUM = (1040, 680)
FLOOR = (600, 400)
MAST_HEIGHT = 72
SHEET_WIDTH = 392
BODY_TOP = 104
FOOTER_HEIGHT = 80
PINNED_END = TARGET[1] - MAST_HEIGHT - FOOTER_HEIGHT
LINEAGE_END = PINNED_END + 8
HISTORY_BREAKPOINT = 560
SCALES = (100, 125, 150)
TABS = ("Overview", "Inspect", "Recipe", "Diagnostics", "Terrain", "Research", "Settings")
TAB_WIDTHS = (112, 96, 96, 128, 92, 112, 104)
PINNED = TABS[:4]


def _narrow(width, height):
    return width < MINIMUM[0] or height < HISTORY_BREAKPOINT


def initial_window(work_area, scale=1):
    """Centered client rectangle in drawable pixels, before manual resizing."""
    x, y, width, height = work_area
    w, h = min(width, round(TARGET[0] * scale)), min(height, round(TARGET[1] * scale))
    return Rect(x + (width - w) // 2, y + (height - h) // 2, w, h)


@dataclass(frozen=True)
class WindowFrame:
    """Geometry only. Commit a fullscreen transition after SDL succeeds."""
    windowed: Rect
    monitor: int
    fullscreen: bool = False

    def resized(self, client, monitor):
        if self.fullscreen:
            return self
        return WindowFrame(Rect(*client), monitor)

    def toggle(self):
        return replace(self, fullscreen=not self.fullscreen)


def _reveal(offset, visible, start, end, limit, margin):
    if start < offset + margin:
        offset = start - margin
    elif end > offset + visible - margin:
        offset = end + margin - visible
    return max(0, min(offset, limit - visible))


@dataclass(frozen=True)
class ScrollRegion:
    """Clip and scrollbar in client coordinates. Row y values start at body top."""
    clip: Rect
    content: int
    offset: int = 0

    @classmethod
    def layout(cls, clip, content, offset=0):
        return cls(clip, content, max(0, min(offset, content - clip.h)))

    @property
    def overflow(self):
        return self.content > self.clip.h

    @property
    def track(self):
        if self.overflow:
            return Rect(self.clip.right + 12, self.clip.y, 4, self.clip.h)

    @property
    def thumb(self):
        if self.overflow:
            track = self.track
            height = max(24, round(track.h ** 2 / self.content))
            y = track.y + round(self.offset * (track.h - height) / (self.content - track.h))
            return Rect(track.x - 1, y, 6, height)

    @property
    def hit_strip(self):
        if self.overflow:
            # Keep the full 24 px target inside the right edge of the sheet.
            return Rect(self.clip.right, self.clip.y, 24, self.clip.h)

    def scroll(self, pixels):
        return self.layout(self.clip, self.content, self.offset + pixels)

    def wheel(self, notches):
        return self.scroll(-48 * notches)

    def page(self, direction):
        return self.scroll(direction * (self.clip.h - 24))

    def drag(self, thumb_top):
        if not self.overflow:
            return self
        value = (thumb_top - self.clip.y) / (self.clip.h - self.thumb.h)
        return self.layout(self.clip, self.content, round(value * (self.content - self.clip.h)))

    def click_track(self, y):
        if not self.overflow or self.thumb.y <= y < self.thumb.bottom:
            return self
        return self.scroll(self.clip.h if y >= self.thumb.bottom else -self.clip.h)

    def reveal(self, y, height):
        return replace(self, offset=_reveal(self.offset, self.clip.h, y, y + height, self.content, 8))

    def visible(self, row):
        x, y, w, h = row
        visible = self.clip.clip(Rect(self.clip.x + x, self.clip.y + y - self.offset, w, h))
        if visible.h >= 24 and visible.w:
            return visible

    def hit(self, row, point):
        visible = self.visible(row)
        return visible is not None and visible.contains(point)


@dataclass(frozen=True)
class Sheet:
    bounds: Rect
    origin: tuple
    body: ScrollRegion
    actions: Rect | None

    @property
    def footer_rule(self):
        if self.actions and self.body.overflow:
            return self.body.clip.bottom + 0.5


@dataclass(frozen=True)
class Transport:
    play: Rect
    step: Rect
    speed: Rect
    zoom_out: Rect
    zoom_in: Rect
    fit: Rect
    state_icon: tuple
    state_x: int
    clock_x: int
    tick_x: int
    tick_width: int
    two_rows: bool

    @property
    def zoom_center(self):
        return self.zoom_out.x + 78, 104

    @property
    def divider(self):
        if not self.two_rows:
            return Rect(392, 88, 1, 32)

    def tick_label(self, text, measure):
        """Keep the original for the focus hint when a long tick has to elide."""
        if measure(text) <= self.tick_width:
            return text, None
        for end in range(len(text) - 1, -1, -1):
            shortened = text[:end] + "…"
            if measure(shortened) <= self.tick_width:
                return shortened, text
        return "", text

    @classmethod
    def measure(cls, right, clock_width, tick_width):
        zoom = right - 236
        short = right - PAGE_MARGIN < 600
        two = right - PAGE_MARGIN < 984 or 524 + clock_width >= 644 - 12 or 644 + tick_width >= zoom - 12
        dx, dy = (-384, 40) if two else (0, 0)
        clock = 524 + dx
        ticks = max(260, clock + clock_width + 16) if two else 644
        return cls(Rect(PAGE_MARGIN, 84, 40 if short else 112, 40),
                   Rect(72 if short else 144, 84, 40 if short else 80, 40),
                   Rect(128 if short else 240, 84, 132, 40),
                   Rect(zoom, 84, 40, 40), Rect(zoom + 116, 84, 40, 40),
                   Rect(zoom + 164, 84, 72, 40),
                   (416 + dx, 104 + dy), 432 + dx, clock, ticks,
                   max(0, (right if two else zoom - 12) - ticks), two)


@dataclass(frozen=True)
class Layout:
    width: int
    height: int
    scale: float
    ui_scale: int
    allowed_scales: tuple
    visible: Rect
    transport: Transport
    viewport: Rect
    history: Rect

    @classmethod
    def measure(cls, drawable, *, dpi=96, ui_scale=100, clock_width=0, tick_width=0):
        """Text extents are logical. Recompute on DPI, scale or drawable changes."""
        if dpi <= 0 or ui_scale not in SCALES:
            raise ValueError("Invalid DPI or interface scale")
        dx, dy = drawable
        allowed = tuple(p for p in SCALES if dx * 9600 >= FLOOR[0] * dpi * p
                        and dy * 9600 >= FLOOR[1] * dpi * p)
        choice = max((p for p in allowed if p <= ui_scale), default=100)
        scale = dpi * choice / 9600
        visible = Rect(0, 0, floor(dx * 9600 / (dpi * choice)), floor(dy * 9600 / (dpi * choice)))
        w, h = max(FLOOR[0], visible.w), max(FLOOR[1], visible.h)
        left_width = w - 2 * PAGE_MARGIN - (0 if _narrow(w, h) else SHEET_WIDTH)
        transport = Transport.measure(PAGE_MARGIN + left_width, clock_width, tick_width)
        top = 168 if transport.two_rows else 136
        bottom = h - (144 if h >= HISTORY_BREAKPOINT else 48)
        return cls(w, h, scale, choice, allowed, visible, transport,
                   Rect(PAGE_MARGIN, top, left_width, bottom - top),
                   Rect(PAGE_MARGIN, bottom, left_width, h - bottom))

    @property
    def narrow(self):
        return _narrow(self.width, self.height)

    @property
    def icon_actions(self):
        return self.narrow or self.width < 1300

    @property
    def mast(self):
        """Ordered control names and rectangles, also used for pointer targets."""
        w = self.width
        controls = {}
        if self.narrow:
            controls["Section"] = Rect(80, 16, 176, 40)
            controls["Field/Sheet"] = Rect(264, 16, 104, 40)
        else:
            x = 84 if self.icon_actions else 232
            for tab, width in zip(TABS, TAB_WIDTHS):
                controls[tab] = Rect(x, 0, width, MAST_HEIGHT)
                x += width
        if self.icon_actions:
            controls["Guide"] = Rect(w - 112, 16, 40, 40)
            controls["Export evidence"] = Rect(w - 64, 16, 40, 40)
        else:
            controls["Guide"] = Rect(w - 324, 16, 104, 40)
            controls["Export evidence"] = Rect(w - 208, 16, 184, 40)
        return controls

    @property
    def history_band(self):
        return self.history if self.history.h == 144 else self.place_overlay(self.width - 2 * PAGE_MARGIN, 144)

    @property
    def plot(self):
        band = self.history_band
        return Rect(band.x + 248, band.y + 24, band.w - 260, 80)

    @property
    def history_button(self):
        if self.history.h == 48:
            return Rect(self.history.right - 104, self.history.y + 4, 104, 40)

    def place_overlay(self, width, height):
        w, h = min(width, self.width - 48), min(height, self.height - 48)
        return Rect((self.width - w) / 2, (self.height - h) / 2, w, h)

    @property
    def sheet_bounds(self):
        return Rect(self.width - SHEET_WIDTH, MAST_HEIGHT, SHEET_WIDTH, self.height - MAST_HEIGHT)

    def sheet(self, tab, *, content_end=None, lineage=False, offset=0, pinned=None):
        """content_end is local y including any extra rows, before free-sheet padding."""
        bounds = self.sheet_bounds
        x, width = bounds.x + PAGE_MARGIN, bounds.w - 2 * PAGE_MARGIN
        if pinned is None:
            pinned = tab in PINNED
        bottom = bounds.h - FOOTER_HEIGHT if pinned else bounds.h
        if content_end is None:
            content_end = (LINEAGE_END if lineage else PINNED_END) if pinned else bounds.h - PAGE_MARGIN
        if pinned and lineage and self.height == TARGET[1] and content_end <= LINEAGE_END:
            bottom = LINEAGE_END
        clip = Rect(x, bounds.y + BODY_TOP, width, bottom - BODY_TOP)
        body = ScrollRegion.layout(clip, content_end - BODY_TOP + (0 if pinned else PAGE_MARGIN), offset)
        actions = Rect(x, bounds.bottom - PAGE_MARGIN - 40, width, 40) if pinned else None
        return Sheet(bounds, (x, bounds.y), body, actions)

    def fit_camera(self):
        camera = Camera(WIDTH, HEIGHT)
        camera.resize(self.viewport)
        return camera

    def world_rect(self, camera):
        """Projected map at the current zoom. Letterbox space is outside this clip."""
        start = camera.world_to_screen(0, 0)
        return self.viewport.clip(Rect(*start, camera.width * camera.scale, camera.height * camera.scale))

    def reveal(self, rect):
        """Scroll the 600 × 400 logical floor on a constrained monitor."""
        v = self.visible
        x = _reveal(v.x, v.w, rect.x, rect.right, self.width, 0)
        y = _reveal(v.y, v.h, rect.y, rect.bottom, self.height, 0)
        return replace(self, visible=Rect(x, y, v.w, v.h))

    def logical(self, point):
        return (point[0] / self.scale + self.visible.x, point[1] / self.scale + self.visible.y)

    def device(self, point):
        return (round((point[0] - self.visible.x) * self.scale),
                round((point[1] - self.visible.y) * self.scale))

    def device_rect(self, rect):
        x, y = self.device((rect.x, rect.y))
        right, bottom = self.device((rect.right, rect.bottom))
        return x, y, right - x, bottom - y
