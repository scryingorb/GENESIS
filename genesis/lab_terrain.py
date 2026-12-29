"""Plate 06. Observed food and obstacles, and optional display-only references."""
from math import cos, hypot, pi, sin

from .lab_art import GRAINS, sprite_blit
from .lab_controls import arc
from .neural import FOOD_CAP, HEIGHT, NICHES, WIDTH

LAYERS = {"Niche contours": "contours", "Centers and spread": "spread", "Reference grid": "grid"}
KINDS = ("A", "B", "C")
ROCK_COUNTS = ("Zero", "One", "Two", "Three", "Four", "Five")


def grain_counts(food):
    counts = [0]*len(KINDS)
    for _, _, _, kind in food:
        counts[kind] += 1
    return tuple(counts)


def rock_rows(obstacles):
    return tuple(f"Rock {i} · ({x:.2f}, {y:.2f}) · r {r:.2f} u"
                 for i, (x,y,r) in enumerate(obstacles, 1))


def rock_hint(point, camera, obstacles):
    u, v = camera.screen_to_world(*point)
    for i, (x,y,r) in enumerate(obstacles):
        if hypot(u-x, v-y) <= r:
            return rock_rows(obstacles)[i]


def set_layer(field, name):
    attr = LAYERS[name]
    if attr == "grid" or NICHES:
        setattr(field, attr, not getattr(field, attr))


def spread_kinds(ui):
    if ui.field.spread:
        return range(len(NICHES))
    if (NICHES and ui.nav.active == "Terrain" and ui.nav.sheet_visible(ui.layout)
            and not ui.details and not ui.hidden and not ui.blocking and not ui.menu):
        key = ui.focus if ui.keyboard else ui.hover
        if key in KINDS:
            return (KINDS.index(key),)
    return ()


def place_label(bounds, center, scale, blockers):
    """Search clockwise from north. The label stays 32 logical pixels at every zoom."""
    for i in range(24):
        dx, dy = sin(i*pi/12), -cos(i*pi/12)
        x, y = center[0]+112*scale*dx, center[1]+112*scale*dy
        if (bounds.x+18 <= x <= bounds.right-18 and bounds.y+18 <= y <= bounds.bottom-18
                and all(hypot(x-u, y-v) >= 18+r for u,v,r in blockers)):
            return x, y, dx, dy


def draw_spread(p, camera, kinds, blockers):
    labels = []
    scale = camera.scale
    for i in kinds:
        x, y = camera.world_to_screen(*NICHES[i])
        radius = 140*scale
        p.line(arc(x, y, radius, steps=max(64, round(radius/2))), "gold", 1.5, (6,6))
        found = place_label(p.clip, (x,y), scale, blockers+labels)
        if not found or 100*scale < 16:
            continue
        a,b,dx,dy = found
        labels.append((a,b,16))
        p.line([(x+12*scale*dx, y+12*scale*dy), (a-16*dx, b-16*dy)], "gold", 1.5)
        p.circle(a, b, 16, "sheet")
        p.circle(a, b, 16, "gold", 1.5)
        p.text(KINDS[i], a, b+6, "legend", "gold", "center")
    return labels


def draw_terrain(p):
    ui = p.ui
    frame = ui.run.frame
    n = len(frame.obstacles)
    counts = grain_counts(frame.food)
    with ui.body(p, "Terrain", 864, pinned=False):
        rocks = f"{ROCK_COUNTS[n]} seeded rock" + ("" if n == 1 else "s")
        p.text(f"{WIDTH:,} × {HEIGHT:,} u   ·   {rocks}", 0, 124, color="muted")
        p.rule(150)
        p.text("Food niches", 0, 193, "section")
        p.text(f"{sum(counts)} / {FOOD_CAP}", 344, 193, "axis", "muted", "right")
        p.text("KIND", 0, 234, "kicker", "muted")
        p.text("CENTER (u)", 206, 234, "column", "muted", "right")
        p.text("GRAINS", 344, 234, "kicker", "muted", "right")
        for i, kind in enumerate(KINDS):
            y = 277+44*i
            r = (0,y-28,344,44)
            if not p.register(kind, r, group="niches"):
                continue
            if ui.hover == kind:
                p.box(r, "hover")
            p.glyph(GRAINS[i], 10, y-6, 1.8)
            p.text(kind, 36, y, "body_bold", "gold")
            center = "{}, {}".format(*NICHES[i]) if i < len(NICHES) else "—"
            p.text(center, 206, y, "data", align="right")
            p.text(str(counts[i]), 344, y, "data", align="right")
            p.focus(kind, r, True)
        p.pair("Spawn attempts", f"{frame.recipe.food_rate} / s", 413)
        p.pair("Limit per kind", str(FOOD_CAP//len(KINDS)), 449)
        p.text("Grains spread around each center.", 0, 492, color="muted")
        p.text("Dashed rings show one axis of spread", 0, 515, color="muted")
        p.text("(140 u), not a boundary.", 0, 538, color="muted")
        p.rule(564)
        p.text("Map layers", 0, 608, "section")
        if not NICHES:
            p.text("No centers recorded", 344, 608, "hint", "muted", "right")
        for i, (name, attr) in enumerate(LAYERS.items()):
            enabled = bool(NICHES) or attr == "grid"
            p.switch(name, 651+56*i, enabled and getattr(ui.field, attr), enabled=enabled,
                     hint="" if enabled else "No centers recorded")
        p.rule(804)
        r = (0,816,344,48)
        if p.register("Rocks", r):
            if "Rocks" in (ui.hover, ui.pressed):
                p.box(r, "active" if ui.pressed == "Rocks" else "hover")
            if p.target is not None:
                from .lab_field import rock_surface
                p.target.blit(*sprite_blit(rock_surface(24, .55, device_scale=p.scale), p.point(14,840)))
            p.text("Rocks block food and opponent sight.", 44, 846, color="muted")
            p.focus("Rocks", r, True)


def draw_rocks(p):
    rows = rock_rows(p.ui.run.frame.obstacles)
    with p.ui.body(p, "Rocks", 172+44*max(1,len(rows)), detail=True, pinned=False):
        if not rows:
            p.text("No rocks in this field", 0, 152, color="muted")
            return
        p.text("Blocks food and opponent sight", 0, 152, "body_bold")
        for i, label in enumerate(rows):
            r = (0,172+44*i,344,44)
            key = f"rock:{i+1}"
            if p.register(key, r, group="rocks"):
                p.text(label, 0, r[1]+28)
                p.focus(key, r, True)
