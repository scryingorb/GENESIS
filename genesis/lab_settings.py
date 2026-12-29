"""Display choices, host window transitions and the keyboard reference (plate 07)."""
from dataclasses import asdict, dataclass, replace
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from . import lab_style
from .lab_layout import Rect, SCALES, ScrollRegion


SCALE_KEYS = tuple(f"{value}%" for value in SCALES)
SESSION_ONLY = "Display choices apply this session only"


@dataclass(frozen=True)
class DisplayPrefs:
    guide_seen: bool = False
    scale: int = 100
    motion: str = "system"
    ripples: bool = True

    @classmethod
    def load(cls, record):
        if not isinstance(record, dict):
            return cls()
        values = cls(**{key: record[key] for key in cls.__dataclass_fields__ if key in record})
        if (type(values.guide_seen) is not bool or type(values.ripples) is not bool or
                type(values.scale) is not int or values.scale not in SCALES or
                values.motion not in ("system", "standard", "reduce")):
            return cls()
        return values

    def save(self, writer):
        """An absent writer is the explicitly memory-only host (including smoke)."""
        try:
            return writer is None or writer(asdict(self)) is not False
        except OSError:
            return False

    def apply(self, ui):
        ui.reduced = lab_style.system_motion() if self.motion == "system" else self.motion == "reduce"
        if ui.poses and not ui.ripples:
            ui.poses.rings.clear()


class DisplayStore:
    """Opt-in adapter. Only the host provides the Windows local application data root."""
    def __init__(self, local_app_data):
        self.path = Path(local_app_data) / "GENESIS" / "NeuralLab" / "display-v1.json"

    def load(self):
        try:
            return DisplayPrefs.load(json.loads(self.path.read_text(encoding="utf-8")))
        except (OSError, ValueError, RecursionError):
            return DisplayPrefs()

    def save(self, record):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        output = NamedTemporaryFile("w", encoding="utf-8", dir=self.path.parent,
                                    prefix="display-", delete=False)
        temp = Path(output.name)
        try:
            with output:
                json.dump(record, output)
            temp.replace(self.path)
        except OSError:
            temp.unlink(missing_ok=True)
            raise


def change_preferences(ui, **updates):
    updated = replace(ui.prefs, **updates)
    if updated == ui.prefs:
        return
    ui.prefs = updated
    ui.prefs.apply(ui)
    if "scale" in updates:
        ui.resize(ui.drawable, dpi=ui.dpi, ui_scale=ui.prefs.scale)
    ui.session_only = not ui.prefs.save(ui.save_prefs)
    if ui.session_only:
        ui.notify(SESSION_ONLY)
    elif ui.notice and ui.notice[0] == SESSION_ONLY:
        ui.notice = None


def set_fullscreen(ui):
    """The display owner returns (drawable, dpi) on success, or declines the transition."""
    requested = ui.window.toggle()
    try:
        result = ui.window_mode(requested) if ui.window_mode else None
    except (OSError, RuntimeError):
        result = None
    ui.fullscreen_failed = not result
    if not result:
        ui.notify("Fullscreen unavailable")
        return
    ui.window = requested
    drawable, dpi = result
    ui.resize(drawable, dpi=dpi)


def set_chrome(ui, visible):
    if visible == (not ui.hidden):
        return
    if visible:
        caller, ui.nav.overlay_open = ui.chrome_return
        ui.restore_focus(caller)
    else:
        ui.chrome_return = (ui.hold_focus(), ui.nav.overlay_open)
        ui.focus = "Field"
        ui.cursor, ui.pinned = None, False
    ui.hidden = not visible
    ui.hover = ui.hover_cell = ui.hover_rock = ui.pressed = ui.drag = None
    ui.resize(ui.drawable, dpi=ui.dpi)
    ui.targets = {}
    ui.scroll = None


def draw_settings(p):
    ui = p.ui
    disabled = {key: "A larger window is needed." for key, n in zip(SCALE_KEYS, SCALES)
                if n not in ui.layout.allowed_scales and n != ui.layout.ui_scale}
    notes = []
    if p.target is not None and lab_style.fallback_type():
        notes.append("Fallback type")
    if ui.session_only:
        notes.append(SESSION_ONLY)
    if ui.fullscreen_failed:
        notes.append("Fullscreen unavailable")
    with ui.body(p, "Settings", 844+28*len(notes), pinned=False):
        p.text("Display preferences for this lab.", 0, 124, color="muted")
        p.rule(150)
        p.text("Accessibility", 0, 192, "section")
        p.text("Interface scale", 0, 232)
        if disabled:
            p.text("A larger window is needed.", 344, 232, "hint", "muted", "right")
        p.segments("scale", (0,252,344,40), SCALE_KEYS, f"{ui.layout.ui_scale}%", disabled=disabled)
        p.switch("Reduce motion", 337, ui.reduced)
        p.text("Turns off ripples and camera easing.", 0, 379, color="muted")
        p.text("The simulation clock stays unchanged.", 0, 403, color="muted")
        p.rule(433)
        p.text("View", 0, 476, "section")
        p.switch("Birth ripples", 520, ui.ripples, enabled=not ui.reduced,
                 hint="Reduce motion" if ui.reduced else "")
        p.switch("Fullscreen", 574, ui.window.fullscreen, shortcut="F11")
        p.switch("Hide interface", 628, ui.hidden, shortcut="I")
        p.rule(672)
        p.text("Help", 0, 716, "section")
        p.button("Keyboard shortcuts", (0,748,344,40), "Keyboard shortcuts", "key")
        p.button("Open guide", (0,804,344,40), "Open guide", "book")
        for i, note in enumerate(notes):
            p.text(note, 0, 872+28*i, "small", "muted" if note == "Fallback type" else "rust")


def draw_help(p):
    from .lab_input import SHORTCUTS
    ui = p.ui
    box = ui.layout.place_overlay(720,720)
    ui.panel(p, box)
    p.text("Keyboard shortcuts", box.x+24, box.y+44, "section")
    clip = Rect(box.x+24, box.y+56, box.w-48, box.h-144)
    rows = []
    top = 0
    for group, commands in SHORTCUTS:
        rows.append((top, group, None))
        top += 44
        for keys, description in commands:
            a, b = p.wrap(keys, 200), p.wrap(description, clip.w-216)
            rows.append((top, a, b))
            top += max(len(a),len(b))*24+8
    ui.scroll = ScrollRegion.layout(clip, top, ui.help_offset)
    with p.local(clip.x, clip.y-ui.scroll.offset, clip=clip, region="body"):
        for y, left, right in rows:
            if right is None:
                key = "help:"+left
                rect = (0,y,clip.w,44)
                if p.register(key, rect):
                    p.text(left, 8, y+28, "body_bold")
                    p.focus(key, rect, True)
            else:
                for x, lines in ((0,left), (216,right)):
                    for i, line in enumerate(lines):
                        p.text(line, x, y+18+24*i, color="muted" if x else "ink")
    ui.scrollbar(p, ui.scroll)
    p.button("Done", (box.x+24,box.bottom-64,box.w-48,40), "Done")
