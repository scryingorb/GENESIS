"""Mast navigation. LabViews handles Guide and forwards Export evidence to the host."""
from dataclasses import dataclass, field

from .lab_layout import MAST_HEIGHT, Rect, TABS


TAB_SHORTCUTS = {f"Alt+{i}": name for i, name in enumerate(TABS, 1)}


@dataclass
class Navigation:
    active: str = TABS[0]
    overlay_open: bool = False
    menu_index: int | None = None
    offsets: dict[str, int] = field(default_factory=dict)

    def sheet_visible(self, layout):
        return not layout.narrow or self.overlay_open

    def sheet(self, layout, *, content_end=None, lineage=False):
        sheet = layout.sheet(self.active, content_end=content_end, lineage=lineage,
                             offset=self.offsets.get(self.active, 0))
        self.offsets[self.active] = sheet.body.offset
        return sheet

    def new_subject(self):
        self.offsets.pop("Inspect", None)

    def stops(self, layout):
        if layout.narrow:
            return ("Section", "Field/Sheet", "Guide", "Export evidence")
        return (self.active, "Guide", "Export evidence")

    def labels(self):
        return {"Section": self.active, "Field/Sheet": "Field" if self.overlay_open else "Sheet"}

    def menu(self, layout):
        if layout.narrow and self.menu_index is not None:
            selector = layout.mast["Section"]
            return {name: Rect(selector.x, selector.bottom + i * 40, selector.w, 40)
                    for i, name in enumerate(TABS)}
        return {}

    def hit(self, layout, point):
        """An open menu owns even a miss. An outside press may only dismiss it."""
        controls = self.menu(layout) or layout.mast
        return next((key for key, rect in controls.items() if rect.contains(point)), None)

    def select(self, tab, layout):
        if tab not in TABS:
            raise ValueError(tab)
        self.active = tab
        self.menu_index = None
        self.overlay_open = layout.narrow

    def activate(self, name, layout):
        """Activate on release inside the original target, or keyboard confirmation."""
        if name in TABS:
            self.select(name, layout)
        elif name == "Section" and layout.narrow:
            self.menu_index = TABS.index(self.active)
        elif name == "Field/Sheet" and layout.narrow:
            self.overlay_open = not self.overlay_open
            return self.active if self.overlay_open else "Field"
        elif name in ("Guide", "Export evidence"):
            return name

    def key(self, key, layout):
        """Route mast keys after higher-priority input. Returns a focus target or command."""
        menu = self.menu(layout)
        if key == "Escape":
            if menu:
                self.menu_index = None
                return "Section"
            if layout.narrow and self.overlay_open:
                self.overlay_open = False
                return "Field"
            return
        if not menu:
            if key in ("F1", "Ctrl+E"):
                return "Guide" if key == "F1" else "Export evidence"
            if key in TAB_SHORTCUTS:
                self.select(TAB_SHORTCUTS[key], layout)
                return self.active
            if layout.narrow:
                return
        index = self.menu_index if menu else TABS.index(self.active)
        if key in ("Left", "Up"):
            index = (index - 1) % len(TABS)
        elif key in ("Right", "Down"):
            index = (index + 1) % len(TABS)
        elif key in ("Home", "End"):
            index = 0 if key == "Home" else len(TABS) - 1
        elif key in ("Enter", "Space"):
            self.select(TABS[index], layout)
            return self.active
        else:
            return
        if menu:
            self.menu_index = index
        else:
            self.select(TABS[index], layout)
        return TABS[index]


def draw_ground(target, layout, camera):
    """Clear the frame and letterbox. Return the device clip for field layers."""
    from .lab_style import COLORS

    target.fill(COLORS["paper"])
    target.fill(COLORS["wash"], layout.device_rect(layout.viewport))
    clip = layout.device_rect(layout.world_rect(camera))
    target.fill(COLORS["water"], clip)
    return clip


def draw_mast(target, layout, navigation, icon, *, hover=None, pressed=None, focus=None, underline=1):
    """Draw the shared mast, independent of the active plate.

    The controls layer supplies icon(target, name, device_center, color_token,
    device_scale) for book, export and chevron. Plate 11 has no utility paths.
    """
    import pygame

    from .lab_art import mark, sprite_blit
    from .lab_style import COLORS, RADII, TYPE, control_baseline, draw_text, focus_rect

    def box(rect, color, width=0, radius=0):
        pygame.draw.rect(target, COLORS[color], layout.device_rect(Rect(*rect)),
                         round(width * layout.scale), border_radius=round(radius * layout.scale))

    def label(text, x, baseline, style, color, align="center", max_width=None):
        at = x - layout.visible.x, baseline - layout.visible.y
        draw_text(target, text, at, TYPE[style], color, align=align,
                  scale=layout.scale, max_width=max_width)

    box((0, 0, layout.width, MAST_HEIGHT), "paper")
    box((0, MAST_HEIGHT-1, layout.width, 1), "edge")
    target.blit(*sprite_blit(mark(layout.scale), layout.device((44, 36))))
    if not layout.icon_actions:
        label("GENESIS", 76, 45, "mark", "ink", "left", 156)

    for name, rect in layout.mast.items():
        center = rect.x + rect.w / 2
        over = name == hover
        down = name == pressed
        if name in TABS:
            selected = name == navigation.active
            if over and not selected:
                box((rect.x, 0, rect.w, rect.h-1), "hover")
                width = (rect.w - 20) * min(1, max(0, underline))
                box((center - width / 2, rect.h-2, width, 2), "blue")
            if selected:
                box((rect.x + 10, rect.h-4, rect.w - 20, 4), "blue")
            label(name, center, 42, "body_bold" if selected else "body",
                  "blue" if selected else "muted")
        else:
            text = navigation.labels().get(name, name)
            symbol = {"Guide": "book", "Export evidence": "export", "Section": "chevron"}.get(name)
            paint = "blue" if over or down else "ink"
            if name != "Guide" or down or over:
                box(rect, "active" if down else "hover" if over else "sheet", radius=RADII["button"])
                box(rect, "blue" if down else "edge", 1, RADII["button"])
            if symbol:
                x = center if rect.w == 40 else rect.x + 22
                icon(target, symbol, layout.device((x, 36)), paint, layout.scale)
            if rect.w > 40:
                label(text, center + (12 if symbol else 0), control_baseline(rect), "body_bold", paint)
        if name == focus:
            box(focus_rect(rect, inset=name in TABS), "blue", 2, RADII["focus"])
