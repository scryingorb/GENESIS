"""Littoral editing, target traversal and pygame event translation."""
from dataclasses import dataclass
from math import dist

from .lab_camera import pick_pose
from .lab_layout import TABS
from .lab_navigation import TAB_SHORTCUTS
from .lab_terrain import rock_hint
from .lab_overview import history_cursor
from .lab_recipe import FIELDS, STRATEGIES


COMMANDS = {"P":"Playback", "Space":"Playback", ".":"Step", "R":"Repeat run",
            "1":"1×", "2":"2×", "4":"4×", "[":"Previous cell", "]":"Next cell",
            "Home":"Fit", "F":"Follow", "+":"Zoom in", "=":"Zoom in", "-":"Zoom out",
            "F1":"Guide", "Ctrl+E":"Export evidence", "F11":"Fullscreen",
            "Shift+/":"Keyboard shortcuts", "I":"Hide interface"}
SHORTCUTS = (
    ("Global", (("Space or P", "Toggle playback. Space activates a focused control."),
                (".", "Step one tick while paused"), ("1, 2, 4", "Set playback speed"),
                ("Alt+1 to Alt+7", ", ".join(TABS)), ("N", "Increment the draft seed"),
                ("R", "Review a repeat of this run"),
                *((key, COMMANDS[key]) for key in ("Ctrl+E","F1","Shift+/","F11")),
                ("I", "Hide or show the interface"), ("F", "Toggle follow"),
                ("Home", COMMANDS["Home"]), ("+ or =", COMMANDS["+"]), ("−", COMMANDS["-"]),
                ("[ and ]", "Previous and next living cell"))),
    ("Field focus", (("Arrows", "Pan 48 px. Hold Shift for 144 px."),
                     ("Enter", "Inspect selection or first cell"))),
    ("UI", (("Tab", "Next control. Hold Shift to reverse."),
            ("F6", "Next region. Hold Shift to reverse."))),
    ("Controls", (("Enter or Space", "Activate focused control"),)),
    ("Groups and lists", (("Arrows", "Move within the group"), ("Home or End", "First or last item"))),
    ("Body focus", (("Page Up or Down", "Scroll one page"), ("Ctrl+Home or End", "Scroll to start or end"))),
    ("Text editing", (("Left, Right, Home, End", "Move caret. Hold Shift to select."),
                      ("Ctrl+A, C, X, V", "Select all, copy, cut or paste"),
                      ("Backspace or Delete", "Delete text"), ("Up or Down", "Adjust number"),
                      ("Tab or Enter", "Commit and advance or leave"), ("Escape", "Revert and leave"))),
    ("Toast", (("Ctrl+Shift+M", "Focus notice"), ("Enter or Escape", "Activate action or dismiss"))),
    ("Dismiss", (("Escape", "Cancel, restore the interface, hide the sheet, stop follow or clear selection"),)),
    ("Window", (("Alt+F4", "Close experiment"),)),
)


@dataclass
class EditBuffer:
    key: str
    before: str
    caret: int
    anchor: int = 0
    origin: float = 0
    reveal: bool = True

    @property
    def selection(self):
        return sorted((self.caret, self.anchor))

    def place(self, value, x, measure):
        self.anchor = self.caret = min(range(len(value)+1),
            key=lambda i: abs(self.origin + measure(value[:i], "input")-x))

    def insert(self, draft, text):
        value = draft.values[self.key]
        a, b = self.selection
        if len(value) - (b-a) + len(text) > 32 or not text.isprintable():
            return
        draft.set_value(self.key, value[:a]+text+value[b:])
        self.caret = self.anchor = a+len(text)
        self.reveal = True

    def handle(self, ui, key, shift):
        value = ui.draft.values[self.key]
        a, b = self.selection
        if key in ("Tab", "Enter", "Escape"):
            ui.finish_edit(restore=key == "Escape")
            ui.reveal_focus = True
            if key == "Tab":
                ui.move(-1 if shift else 1)
        elif key == "Ctrl+A":
            self.anchor, self.caret = 0, len(value)
        elif key in ("Ctrl+C", "Ctrl+X") and a != b:
            if ui.copy_text and ui.copy_text(value[a:b]) is not False and key == "Ctrl+X":
                self.insert(ui.draft, "")
        elif key == "Ctrl+V" and ui.paste_text:
            self.insert(ui.draft, ui.paste_text())
        elif key in ("Backspace", "Delete"):
            if a == b:
                self.anchor = (max(0, a-1) if key == "Backspace" else min(len(value), b+1))
            self.insert(ui.draft, "")
        elif key in ("Left", "Right", "Home", "End"):
            self.caret = {"Home": 0, "End": len(value),
                          "Left": a if a != b and not shift else max(0, self.caret-1),
                          "Right": b if a != b and not shift else min(len(value), self.caret+1)}[key]
            if not shift:
                self.anchor = self.caret
        elif key in ("Up", "Down"):
            ui.draft.nudge(self.key, 1 if key == "Up" else -1)
            self.caret = self.anchor = len(ui.draft.values[self.key])
            self.reveal = True


def roving(keys, current, key):
    if key in ("Home", "End"):
        return keys[0 if key == "Home" else -1]
    backwards = key in ("Left", "Up")
    if current not in keys:
        return keys[-1 if backwards else 0]
    return keys[(keys.index(current) + (-1 if backwards else 1)) % len(keys)]


class ViewInput:
    """Shared view input. The owner handles returned commands."""
    def finish_edit(self, restore=False):
        if self.edit:
            k = self.edit.key
            if restore:
                self.draft.set_value(k, self.edit.before)
            else:
                self.draft.blurred.add(k)
                self.draft.set_value(k, self.draft.values[k].strip(" "))
            self.edit = None

    def set_focus(self, key, *, keyboard=True, click=None, double=False):
        if self.edit and key != self.edit.key:
            self.finish_edit()
        if key in ("Review", "Dismiss") and self.focus not in ("Review", "Dismiss"):
            self.notice_caller = self.hold_focus()
        self.focus = key
        self.keyboard = keyboard
        target = self.targets.get(key)
        if key in FIELDS:
            value = self.draft.values[key]
            if not self.edit:
                self.edit = EditBuffer(key, value, len(value))
                self.edit.origin = self.layout.width-38-self.measure(value, "input")
            if double:
                self.edit.anchor, self.edit.caret = 0, len(value)
            elif click is not None:
                self.edit.place(value, click, self.measure)
        elif key == "Chart" and self.cursor is None and self.run.frame.samples:
            self.cursor = self.run.frame.samples[-1]["tick"]
        elif not self.pinned:
            self.cursor = None
        if not target:
            self.reveal_focus = True
            return
        if target.region == "body" and self.scroll:
            region = self.scroll
            y = target.rect.y - region.clip.y + region.offset
            self.set_scroll(region.reveal(y, target.rect.h))
        self.layout = self.layout.reveal(target.rect)

    def _focusable(self, target):
        # Scrolled rows can be revealed. Chrome behind a narrow sheet cannot.
        if not target.enabled:
            return False
        if (self.layout.narrow and self.nav.overlay_open and not self.hidden
                and target.region in ("transport", "chart", "field")):
            return target.rect.x < self.layout.sheet_bounds.x
        return True

    def move(self, direction, regions=False):
        groups = {}
        for item in self.targets.values():
            if not self._focusable(item):
                continue
            group = item.group or item.key
            if group not in groups or item.selected or item.key == self.focus:
                groups[group] = item
        items = list(groups.values())
        if not items:
            return
        if regions:
            current = self.targets.get(self.focus)
            names = list(dict.fromkeys(t.region for t in items))
            group = roving(names, current.region if current else None, "Left" if direction < 0 else "Right")
            key = next(t.key for t in items if t.region == group)
        else:
            keys = [t.key for t in items]
            key = roving(keys, self.focus, "Left" if direction < 0 else "Right")
        self.set_focus(key)

    def key(self, key, *, shift=False, repeat=False):
        self.keyboard = True
        arrows = ("Left", "Right", "Up", "Down", "Home", "End")
        if self.edit:
            if not repeat or key not in ("Tab", "Enter", "Escape"):
                self.edit.handle(self, key, shift)
            return
        if repeat and key not in arrows:
            return
        if self.menu:
            choices = STRATEGIES if self.menu == "strategy" else TABS
            if key == "Escape":
                self.dismiss_menu()
            elif key in arrows or key == "Tab":
                motion = ("Up" if shift else "Down") if key == "Tab" else key
                self.focus = roving(choices, self.focus, motion)
            elif key in ("Space", "Enter"):
                return self.activate(self.focus)
            return
        if key == "Escape":
            return self.escape()
        if key in ("Tab", "F6"):
            return self.move(-1 if shift else 1, key == "F6")
        current = self.targets.get(self.focus)
        # A pending snapshot and a proposal can have no enabled body controls.
        research = (self.nav.active == "Research" and self.nav.sheet_visible(self.layout)
                    and self.focus in ("Research", "Section", "Review proposal", "Analyze again"))
        if self.scroll and self.scroll.overflow and (self.review or self.guide or self.help_open or
                research or (current and current.region == "body")):
            if key in ("Page Up", "Page Down", "Ctrl+Home", "Ctrl+End"):
                region = self.scroll
                if key.startswith("Ctrl+"):
                    region = region.scroll(region.content*(1 if key == "Ctrl+End" else -1))
                else:
                    region = region.page(1 if key == "Page Down" else -1)
                if not self.review and not research:
                    for t in self.targets.values():
                        top = t.rect.y+self.scroll.offset-region.offset
                        if (t.enabled and t.region == "body" and region.clip.y <= top
                                and top+t.rect.h <= region.clip.bottom):
                            self.focus = t.key
                            break
                    else:
                        if self.nav.active == "Research" and current and current.region == "body":
                            self.focus = "Section" if self.layout.narrow else "Research"
                self.set_scroll(region)
                return
        if self.focus == "Chart" and key in ("Home", "End", "Left", "Right"):
            ticks = [s["tick"] for s in self.run.frame.samples]
            if ticks:
                idx = ticks.index(self.cursor) if self.cursor in ticks else len(ticks)-1
                idx = {"Home": 0, "End": len(ticks)-1, "Left": max(0, idx-1),
                       "Right": min(len(ticks)-1, idx+1)}[key]
                self.cursor = ticks[idx]
            return
        if current and current.group and key in arrows:
            choices = [t.key for t in self.targets.values() if t.group == current.group and self._focusable(t)]
            dest = roving(choices, self.focus, key)
            self.set_focus(dest)
            if current.group in ("mast", "speed", "inspect", "diagnostics", "family", "scale"):
                return self.activate(dest)
            return
        if current and key in ("Enter", "Space") and self.focus not in ("Field", "Chart"):
            if current.enabled:
                return self.activate(self.focus)
            return
        if self.blocking:
            if self.guide and key in ("Enter", "Space"):
                return self.activate(self.focus)
            return
        if (key == "Ctrl+Shift+M" or (key == "Ctrl+M" and shift)) and "Dismiss" in self.targets:
            self.set_focus("Review" if "Review" in self.targets else "Dismiss")
            return
        if self.focus == "Field":
            if key == "Enter":
                return self.activate("Inspect cell")
            if key in ("Left", "Right", "Up", "Down"):
                dx, dy = {"Left": (1,0), "Right": (-1,0), "Up": (0,1), "Down": (0,-1)}[key]
                delta = 144 if shift else 48
                self.following = False
                self.camera.pan(dx*delta, dy*delta)
                return
        if key in TAB_SHORTCUTS:
            return self.activate(TAB_SHORTCUTS[key])
        if key == "N":
            self.activate("Recipe")
            self.draft.increment_seed()
            return
        if key == "I" and self.hidden:
            return self.activate("Show interface")
        if key == "/" and shift:
            key = "Shift+/"
        if key in COMMANDS:
            return self.activate(COMMANDS[key])

    def hit(self, point):
        sheet = (not self.hidden and self.nav.sheet_visible(self.layout)
                 and self.layout.sheet_bounds.contains(point))
        for t in reversed(self.targets.values()):
            if sheet and t.region in ("field", "chart", "transport"):
                continue
            if t.visible and t.visible.contains(point):
                return t.key

    def wheel(self, point, notches):
        if self.menu or self.history_open:
            return
        if self.blocking or (not self.hidden and self.nav.sheet_visible(self.layout) and
                           self.layout.sheet_bounds.contains(point)):
            if self.scroll:
                self.set_scroll(self.scroll.wheel(notches))
            return
        if self.layout.world_rect(self.camera).contains(point):
            self.following = False
            self.camera.zoom_at(point, notches)

    def pointer(self, action, point, button=1, *, clicks=1):
        """Logical coordinates. Captures survive crossing the field/sheet boundary."""
        self.pointer_at = point
        key = self.hit(point)
        if action == "move":
            self.keyboard = False
            if self.drag:
                kind, held, (x, y) = self.drag
                if kind == "scroll":
                    self.set_scroll(self.scroll.drag(point[1]-y))
                elif dist((x, y), point) >= 4:
                    self.following = False
                    self.camera.pan(point[0]-x, point[1]-y)
                    self.drag = (kind, held, point)
                return
            if self.pressed != key:
                self.pressed = None
            hovered = rock = None
            if key == "Field" and self.layout.world_rect(self.camera).contains(point):
                hits = pick_pose(point, self.field.marks)
                hovered = hits[0] if hits else None
                if (not hits and self.nav.active == "Terrain" and self.nav.sheet_visible(self.layout)
                        and not self.hidden):
                    rock = rock_hint(point, self.camera, self.run.frame.obstacles)
            if (self.hover, self.hover_cell, self.hover_rock) != (key, hovered, rock):
                self.hover_at = self.now
            self.hover, self.hover_cell, self.hover_rock = key, hovered, rock
            if not self.pinned and not self.blocking:
                self.cursor = (history_cursor(self.run.frame.samples, self.layout.plot, point[0])
                               if key == "Chart" else None)
            return
        if action == "down":
            if self.menu and not key:
                self.dismiss_menu()
                return
            if self.drag:
                return
            if self.scroll and self.scroll.overflow and not self.menu and self.scroll.hit_strip.contains(point):
                if button == 1:
                    thumb = self.scroll.thumb
                    if thumb.y <= point[1] < thumb.bottom:
                        self.drag = ("scroll", button, (0, point[1]-thumb.y))
                    else:
                        self.set_scroll(self.scroll.click_track(point[1]))
                return
            if button in (2, 3) and key == "Field":
                self.drag = ("pan", button, point)
                return
            if button != 1:
                return
            if self.edit and self.edit.key != key:
                self.finish_edit()
            if key and self.targets[key].enabled:
                self.pressed, self.down_at = key, point
                # Some SDL builds omit clicks on MOUSEBUTTONDOWN.
                double = clicks == 2
                if key in FIELDS and self.last_click:
                    prev, pos, when = self.last_click
                    double |= key == prev and dist(pos, point) <= 4 and 0 <= self.now-when <= 500
                self.last_click = None if double else (key, point, self.now)
                self.set_focus(key, keyboard=False, click=point[0], double=double)
            return
        if self.drag:
            if self.drag[1] == button:
                self.drag = None
            return
        if button != 1:
            return
        original, self.pressed = self.pressed, None
        if not key or key != original or not self.targets[key].enabled:
            return
        if key == "Field":
            if (dist(self.down_at, point) <= 4 and self.layout.world_rect(self.camera).contains(point)):
                i = self.picker.cycle_hits(point, self.now, self.field.marks)
                self.select(i, recenter=False)
        elif key == "Chart":
            self.pinned = not self.pinned
            self.cursor = (history_cursor(self.run.frame.samples, self.layout.plot, point[0])
                           if self.pinned else None)
        elif key not in FIELDS:
            return self.activate(key)

    def handle_event(self, event):
        """Forward a pygame event. Window ownership and ticking remain with the caller."""
        import pygame as pg

        if event.type == pg.WINDOWFOCUSLOST:
            self.drag = self.pressed = self.hover = self.hover_cell = None
            if self.playing:
                self.pause()
                self.notify("Paused while away")
        elif event.type == pg.TEXTINPUT:
            if self.edit:
                self.edit.insert(self.draft, event.text)
        elif event.type == pg.KEYDOWN:
            raw = pg.key.name(event.key)
            key = {"return":"Enter", "enter":"Enter", "[enter]":"Enter",
                   "page up":"Page Up", "page down":"Page Down",
                   "[+]":"+", "[-]":"-", "[1]":"1", "[2]":"2", "[4]":"4"}.get(raw, raw.title())
            if event.mod & pg.KMOD_CTRL:
                key = "Ctrl+"+key
            elif event.mod & pg.KMOD_ALT:
                key = "Alt+"+key
            return self.key(key, shift=bool(event.mod & pg.KMOD_SHIFT), repeat=getattr(event, "repeat", False))
        elif event.type == pg.MOUSEWHEEL:
            self.wheel(self.layout.logical(pg.mouse.get_pos()), event.y)
        elif event.type in (pg.MOUSEMOTION, pg.MOUSEBUTTONDOWN, pg.MOUSEBUTTONUP):
            action = {pg.MOUSEMOTION:"move", pg.MOUSEBUTTONDOWN:"down", pg.MOUSEBUTTONUP:"up"}[event.type]
            return self.pointer(action, self.layout.logical(event.pos), getattr(event, "button", 1),
                                clicks=getattr(event, "clicks", 1))
