"""Littoral paint, type and spacing. Resolve installed faces only on the UI thread."""
from dataclasses import dataclass, replace
from functools import lru_cache
from math import ceil
import re

from .sprite_cache import surface_cache


COLORS = {
    "paper": "#F6F3E9", "sheet": "#FFFCF4", "wash": "#E9E7DB",
    "hover": "#E4ECF8", "active": "#D5E2F6", "alert": "#FBE6DF",
    "ink": "#182D36", "muted": "#485C62", "blue": "#2547A0",
    "down": "#193374", "prey": "#006160", "rust": "#A2361D",
    "gold": "#80500D", "edge": "#687977", "rule": "#CFD2C8",
    "water": "#E7F0EA", "bay": "#DCECE5", "deep": "#CEE4DD",
    "tide": "#B3D1C8", "jade": "#83C4B0", "clay": "#EA9B70", "grain": "#EABB5B",
}
PAGE_MARGIN = 24
SPACE = (2, 4, 8, 12, 16, 20, PAGE_MARGIN, 32, 40, 48, 56, 64)
RADII = {"field": 0, "bar": 0, "tag": 4, "input": 5, "button": 6,
         "dialog": 8, "focus": 8, "switch": 14}
MOTION = {"instant": 0, "short": 90, "enter": 160, "exit": 120, "ripple": 240}

SERIF = ("Georgia", "Times New Roman", "Liberation Serif", "serif")
SANS = ("Segoe UI", "Arial", "Liberation Sans", "sans-serif")
MONO = ("Consolas", "Courier New", "Liberation Mono", "monospace")
LANGUAGES = ("Yu Gothic UI", "Microsoft YaHei UI", "Malgun Gothic")
SYMBOLS = {"×": "x", "−": "-", "→": "->", "·": ".", "—": "--", "…": "..."}


@dataclass(frozen=True)
class Type:
    families: tuple[str, ...]
    size: int
    height: int
    weight: int = 400
    italic: bool = False
    tracking: float = 0
    uppercase: bool = False


TYPE = {
    "display": Type(SERIF, 68, 74),
    "count": Type(SERIF, 56, 64),
    "page": Type(SERIF, 36, 44),
    "mark": Type(SERIF, 26, 32, 700, tracking=1.5),
    "section": Type(SERIF, 23, 30),
    "lead": Type(SANS, 18, 28),
    "body": Type(SANS, 16, 24),
    "small": Type(SANS, 15, 22),
    "hint": Type(SANS, 14, 20),
    "readout": Type(MONO, 26, 32),
    "clock": Type(MONO, 20, 26, 700),
    "input": Type(MONO, 18, 24),
    "legend": Type(MONO, 18, 24, 700),
    "data": Type(MONO, 16, 22),
    "axis": Type(MONO, 14, 20),
    "kicker": Type(MONO, 14, 20, 700, tracking=1, uppercase=True),
}
TYPE["column"] = replace(TYPE["kicker"], uppercase=False)
for _name in ("display", "section", "page"):
    TYPE[_name + "_italic"] = replace(TYPE[_name], italic=True)
for _name in ("lead", "body", "data", "axis"):
    TYPE[_name + "_bold"] = replace(TYPE[_name], weight=700)


def system_motion():
    """True when Windows explicitly disables client-area animation."""
    import sys
    if sys.platform == "win32":
        import ctypes
        enabled = ctypes.c_int()
        try:
            # SPI_GETCLIENTAREAANIMATION (read only).
            if ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(enabled), 0):
                return not enabled.value
        except (AttributeError, OSError):
            pass
    return False


def contrast_ratio(first, second):
    def luminance(name):
        def linear(byte):
            c = byte / 255
            return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

        r, g, b = map(linear, bytes.fromhex(COLORS[name][1:]))
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    a, b = luminance(first), luminance(second)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def control_baseline(rect):
    return rect[1] + rect[3] / 2 + 5.5


def focus_rect(rect, inset=False):
    """Outer boundary of a 2 px ring, with 3 px clear of the control."""
    x, y, w, h = rect
    d = 3 if inset else -5
    return x + d, y + d, w - 2 * d, h - 2 * d


@surface_cache(1536, 8 * 1024 * 1024)
def small_surface(build, *key):
    """One shared budget for static labels and small icons."""
    return build(*key)


def downsample(source):
    """Finish a 2× surface once. Offscreen tests need no display mode."""
    import pygame

    size = source.get_width() // 2, source.get_height() // 2
    final = pygame.transform.smoothscale(source, size)
    return final.convert_alpha() if pygame.display.get_surface() is not None else final


@lru_cache(maxsize=128)
def _face(family, size, weight, italic):
    import pygame.freetype
    import pygame.sysfont

    if not pygame.freetype.get_init():
        pygame.freetype.init()
    path = None
    if family:
        # match_font may silently return the regular style. Require a real
        # bold/italic face from the installed family before accepting it.
        key = re.sub(r'[^a-z0-9]', '', family.lower())
        path = pygame.font.match_font(family, bold=weight == 700, italic=italic)
        styles = pygame.sysfont.Sysfonts.get(key)
        if styles:
            path = styles.get((weight == 700, italic))
        elif family not in ("serif", "sans-serif", "monospace"):
            # pygame can satisfy an unavailable family with a generic alias.
            # Exhaust the named static faces first.
            return None
        if not path:
            return None
    try:
        font = pygame.freetype.Font(path, size, resolution=72)
    except (OSError, RuntimeError):
        if family:
            return None
        raise
    font.antialiased = font.kerning = font.origin = True
    return font


def _supports(font, text):
    return font is not None and all(metric is not None for metric in font.get_metrics(text))


def _candidates(style, scale):
    for family in style.families:
        font = _face(family, style.size * scale, style.weight, style.italic)
        if font is not None:
            yield font


def fallback_type():
    """Settings / certification flag for use of pygame's default face."""
    return any(next(_candidates(style, 1), None) is None for style in set(TYPE.values()))


def resolve_face(style, text="", scale=1):
    """Return the first installed match for the whole line, or its base face."""
    faces = _candidates(style, scale)
    first = next(faces, None)
    if first is None:
        return _face(None, style.size * scale, 400, False)
    if not text or _supports(first, text):
        return first
    return next((f for f in faces if _supports(f, text)), first)


def _runs(style, text, scale):
    base = resolve_face(style, text, scale)
    if _supports(base, text):
        return [(base, text)]
    faces = tuple(_candidates(style, scale))
    runs = []
    for char in text:
        font = next((f for f in (base, *faces) if _supports(f, char)), None)
        if font is None:
            families = ("Segoe UI Symbol",) if char in SYMBOLS else LANGUAGES
            for family in families:
                font = _face(family, style.size * scale, 400, False)
                if _supports(font, char):
                    break
            else:
                # A missing square is the font's visible .notdef box.
                font, char = base, SYMBOLS.get(char, "□")
        if runs and runs[-1][0] is font:
            runs[-1] = (font, runs[-1][1] + char)
        else:
            runs.append((font, char))
    return runs


@dataclass(frozen=True)
class _Line:
    # All measurements here are in double-resolution device pixels.
    runs: tuple
    width: int
    left: int
    ascent: int
    descent: int


def _compose(style, text, scale, tracking):
    runs = []
    x = left = right = ascent = descent = 0
    for font, run in _runs(style, text, scale):
        rect = font.get_rect(run)
        left = min(left, round(x) + rect.x)
        ascent = max(ascent, rect.y)
        descent = max(descent, rect.h - rect.y)
        if tracking:
            # Measure each prefix with kerning on. Tracking is confined to
            # the short mark and kicker, never paragraphs.
            for i, char in enumerate(run):
                prefix = font.get_rect(run[:i + 1])
                glyph = font.get_rect(char)
                origin = x + prefix.right - glyph.right + i * tracking
                runs.append((font, char, round(origin)))
            x += (len(run) - 1) * tracking
        else:
            runs.append((font, run, round(x)))
        right = max(right, ceil(x + rect.right))
        # At a fallback boundary advance by the final glyph's bearing and
        # side bearing as well. A bounding box alone can lose a space.
        last = font.get_metrics(run[-1])[0]
        bearing = last[4] - font.get_rect(run[-1]).right if last else 0
        x += rect.right + bearing + tracking
    return _Line(tuple(runs), right - left, left, ascent, descent)


def _line(style, text, scale, max_width):
    if not text:
        return _Line((), 0, 0, 0, 0)
    text = text.upper() if style.uppercase else text
    line = _compose(style, text, scale * 2, style.tracking * scale * 2)
    if style.tracking and max_width is not None and line.width > max_width * scale * 2:
        line = _compose(style, text, scale * 2, 0)
    return line


_cached_line = lru_cache(maxsize=1536)(_line)


def text_width(text, style=TYPE["body"], *, scale=1, max_width=None):
    if not text:
        return 0
    return _line(style, text, scale, max_width).width / (2 * scale)


def _render_label(line, color):
    import pygame

    width = max(2, 2 * ceil(line.width / 2))
    height = max(2, 2 * ceil((line.ascent + line.descent) / 2))
    surface = pygame.Surface((width, height), pygame.SRCALPHA, 32)
    paint = pygame.Color(COLORS[color])
    surface.fill((*paint[:3], 0))
    for face, text, x in line.runs:
        face.render_to(surface, (x - line.left, line.ascent), text, paint)
    return downsample(surface)


def _cached_label(style, text, scale, max_width, color):
    return _render_label(_cached_line(style, text, scale, max_width), color)


def label_surface(text, style=TYPE["body"], color="ink", *, scale=1, max_width=None, cache=True):
    """Return a straight-alpha surface and its device baseline. Bypass caches for report lines."""
    if cache:
        line = _cached_line(style, text, scale, max_width)
        surface = small_surface(_cached_label, style, text, scale, max_width, color)
    else:
        line = _line(style, text, scale, max_width)
        surface = _render_label(line, color)
    return surface, line.ascent / 2


def draw_text(target, text, at, style=TYPE["body"], color="ink", *, align="left",
              scale=1, max_width=None, cache=True):
    """Draw one line at a logical (x, baseline) anchor."""
    if not text:
        return
    label, ascent = label_surface(text, style, color, scale=scale, max_width=max_width, cache=cache)
    shift = {"left": 0, "center": 0.5, "right": 1}[align] * label.get_width()
    return target.blit(label, (round(at[0] * scale - shift), round(at[1] * scale - ascent)))


def wrap_lines(text, width, style=TYPE["body"], *, scale=1, measure=None):
    """Word wrapping with explicit empty lines and code-point breaks for long tokens."""
    if measure is None:
        def measure(value):
            return text_width(value, style, scale=scale, max_width=width)

    lines = []
    for paragraph in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = ""
        for word in paragraph.split():
            candidate = f"{line} {word}" if line else word
            if measure(candidate) <= width:
                line = candidate
                continue
            if line:
                lines.append(line)
                line = ""
            for char in word:
                if line and measure(line + char) > width:
                    lines.append(line)
                    line = ""
                line += char
        lines.append(line)
    return lines


def clear_type_cache():
    small_surface.cache_clear()
    _cached_line.cache_clear()
    _face.cache_clear()
