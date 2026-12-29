"""Transport, sample history and field census (plate 01)."""
from math import ceil

from .lab_art import sprite_blit
from .lab_controls import dashes
from .lab_layout import Rect
from .lab_observer import clock, metric, number
from .lab_style import COLORS, downsample
from .neural import CAP
from .sprite_cache import surface_cache


def terminal_state(frame, playing):
    return "Ended" if not frame.cells else "Running" if playing else "Paused"


def draw_transport(p):
    ui, t = p.ui, p.layout.transport
    frame = ui.run.frame
    state = terminal_state(frame, ui.playing)
    enabled = bool(frame.cells) and not ui.failed and not ui.failures
    label = "Pause" if ui.playing else "Play"
    p.button("Playback", t.play, label, label.lower(), primary=True, enabled=enabled)
    p.button("Step", t.step, "Step", "step", enabled=enabled and not ui.playing)
    p.segments("speed", t.speed, ("1×", "2×", "4×"), f"{ui.rate}×", bool(frame.cells))
    if t.divider:
        p.box(t.divider, "edge")
    x, y = t.state_icon
    if state == "Running":
        color = "prey"
        p.circle(x, y, 7, color, 1.5)
        p.circle(x, y, 3.5, color)
    elif state == "Paused":
        color = "gold"
        p.icon("pause", x, y, color, .75)
    else:
        color = "rust"
        p.box((x-6, y-6, 12, 12), color)
    p.text(state, t.state_x, y+6, "body_bold", color)
    p.text(clock(frame.tick), t.clock_x, y+7, "clock")
    if frame.tick >= 86400*20:
        r = (t.clock_x, y-16, t.tick_x-t.clock_x-12, 32)
        p.register("Clock", r, hint=clock(frame.tick, True))
        p.focus("Clock", r)
    ticks, hint = t.tick_label(f"{frame.tick:,} ticks", lambda s: p.measure(s, "data"))
    p.text(ticks, t.tick_x, y+6, "data", "muted")
    if hint:
        r = (t.tick_x, y-16, t.tick_width, 32)
        p.register("Ticks", r, hint=hint)
        p.focus("Ticks", r)
    if ui.step_at is not None:
        age = ui.now - ui.step_at
        end = t.tick_x + p.measure(ticks, "data")
        if age < (600 if ui.reduced else 240):
            p.box((t.tick_x, y+10, end-t.tick_x, 2), "blue")
        if age < 600 and end+80 <= t.tick_x+t.tick_width:
            p.text("+1 tick", end+8, y+6, "data", "blue")
    zoom = ui.camera.zoom
    p.button("Zoom out", t.zoom_out, "Zoom out", "minus", enabled=zoom > 1)
    p.text(f"{round(100*zoom)}%", t.zoom_center[0], 110, "data_bold", align="center")
    p.button("Zoom in", t.zoom_in, "Zoom in", "plus", enabled=zoom < ui.camera.max_zoom)
    p.button("Fit", t.fit, "Fit", "fit")


def plot_samples(samples, rect):
    """Keep the actual sample instants even when the window is only partly filled."""
    end = max(120, samples[-1]["seconds"] if samples else 0)
    start = end - 120
    rows = [s for s in samples[-121:] if start <= s["seconds"] <= end]
    series = {key: [(rect.x + rect.w*(s["seconds"]-start)/120, rect.bottom-rect.h*s[key]/CAP)
                    for s in rows] for key in ("prey", "predators")}
    return start, rows, series


def history_cursor(samples, rect, x):
    _, rows, series = plot_samples(samples, rect)
    if rows:
        # A half-second on a nonintegral x step can differ by a few ulps.
        i = min(range(len(rows)), key=lambda i: round(abs(series["prey"][i][0]-x), 9))
        return rows[i]["tick"]


@surface_cache(1, 8 * 1024**2)
def _traces(rect, scale, last_tick, prey, predators):
    """Cache the plotted lines only. A rolling window changes even at 121 rows."""
    import pygame

    pad = ceil(6*scale)
    w, h = ceil(rect.w*scale)+2*pad, ceil(rect.h*scale)+2*pad
    surface = pygame.Surface((2*w, 2*h), pygame.SRCALPHA, 32)

    def pixel(point):
        x, y = point
        return round(2*scale*(x-rect.x))+2*pad, round(2*scale*(y-rect.y))+2*pad

    for points, color in ((prey, "prey"), (predators, "rust")):
        paint = COLORS[color]
        if len(points) > 1:
            paths = (points,) if color == "prey" else dashes(points, (7,4))
            for path in paths:
                pygame.draw.lines(surface, paint, False, list(map(pixel, path)), round(4.8*scale))
        x, y = points[-1]
        if color == "prey":
            pygame.draw.circle(surface, paint, pixel((x,y)), round(8*scale))
        else:
            triangle = [(x,y-5), (x+5,y+4), (x-5,y+4)]
            pygame.draw.polygon(surface, paint, list(map(pixel, triangle)))
    return downsample(surface)


def draw_history(p, modal=False):
    ui = p.ui
    frame, band, plot = ui.run.frame, p.layout.history, p.layout.plot
    if modal:
        band = p.layout.history_band
        ui.panel(p, band)
    if band.h == 48:
        p.text("Population", band.x, band.y+31, "section")
        for i, (key, color) in enumerate((("prey","prey"), ("predators","rust"))):
            x = band.x + 144 + i*142
            p.glyph("hunter" if i else "paddler", x, band.y+24, 1.12)
            p.text(f"{key.title()} {frame.metrics[key]}", x+16, band.y+30, "body_bold", color)
        p.button("History", p.layout.history_button, "History")
        return
    p.text("Population", band.x, band.y+40, "section")
    start, rows, series = plot_samples(frame.samples, plot)
    for i, value in enumerate((CAP, CAP//2, 0)):
        y = plot.y+i*40
        p.text(value, plot.x-12, y+5, "axis", "muted", "right")
        p.line([(plot.x, y), (plot.right, y)], "rule" if value else "edge")
    for i in range(5):
        x = plot.x+plot.w*i/4
        p.line([(x, plot.bottom), (x, plot.bottom+5)], "edge")
        p.text(f"{int(start)+30*i:,} s", x, plot.bottom+24, "axis", "muted",
               "left" if i == 0 else "right" if i == 4 else "center")
    for i, (key, color) in enumerate((("prey", "prey"), ("predators", "rust"))):
        y = band.y+69+i*32
        p.glyph("hunter" if i else "paddler", band.x+11, y, 1.12)
        p.text(key.title(), band.x+32, y+6)
        p.text(frame.metrics[key], band.x+156, y+6, "legend", color, "right")
        p.line([(band.x+168,y), (band.x+192,y)], color, 2.5, (5,3) if i else None)
    if rows and p.target is not None:
        traces = _traces(plot, p.scale, rows[-1]["tick"], tuple(series["prey"]),
                         tuple(series["predators"]))
        x, y = p.point(plot.x, plot.y)
        pad = ceil(6*p.scale)
        center = (x-pad+traces.get_width()//2, y-pad+traces.get_height()//2)
        p.target.blit(*sprite_blit(traces, center))
    p.register("Chart", plot)
    p.focus("Chart", plot)
    for index, row in enumerate(rows):
        if ui.cursor == row["tick"]:
            x = series["prey"][index][0]
            p.line([(x, plot.y), (x, plot.bottom)], "ink")
            left = x+8 if x+224 <= plot.right else max(plot.x, x-224)
            box = Rect(left, plot.y+4, 216, 72)
            p.box(box, "sheet")
            p.box(box, "edge", 1)
            for i, text in enumerate((clock(row["tick"], True), f"Prey {row['prey']}   Food {row['food']}",
                                      f"Predators {row['predators']}")):
                p.text(text, left+12, box.y+20+i*20, "axis")
            break


TRAIT_ROWS = (
    ("Highest generation", "generation", "Highest generation among living cells. Founders are G0."),
    ("Distinct brains", "distinct_brains", "Unique inherited neural weight tuples."),
    ("Mean energy", "mean_energy", "Average energy of living cells."),
    ("Mean prey spacing", "mean_grouping", "Mean nearest-prey distance in any direction, capped at 150 u."),
)


def draw_census(p):
    ui = p.ui
    run = ui.run
    frame = run.frame
    m = frame.metrics
    n = len(frame.cells)
    with ui.body(p, "Field census"):
        p.text(n, 0, 163, "count")
        p.text(f"/ {CAP}", 104 if n >= 100 else 78, 162, "input", "muted")
        p.text("Living cells", 0, 193, color="muted")
        p.glyph("engraving", 272, 146, 1.04, -24)
        p.bar(218, 10, CAP, ((m["prey"], "prey"), (m["predators"], "rust")))
        for i, (key, label, name, scale, color) in enumerate((
                ("prey", "Prey", "paddler", 1.4, "prey"),
                ("predators", "Predators", "hunter", 1.18, "rust"),
                ("food", "Food grains", "grain-c", 1.6, "gold"))):
            y = 270+i*40
            if key != "food" and not m[key]:
                label += " · extinct" if getattr(frame.recipe, key) else " · none seeded"
            p.glyph(name, 13, y-5, scale)
            p.text(label, 38, y)
            p.text(number(m[key]), 344, y, "clock", color, "right")
        for y in (376, 522, 742):
            p.rule(y)
        p.text("Since the start", 0, 418, "section")
        for i, key in enumerate(("births", "deaths", "catches")):
            x = i*120
            if i:
                p.box((x-16, 440, 1, 58), "rule")
            p.text(key.title(), x, 456, color="muted")
            p.text(number(m[key]), x, 494, "readout")
        p.text("Living traits", 0, 564, "section")
        for i, (label, key, hint) in enumerate(TRAIT_ROWS):
            y = 606+i*36
            value = metric(m, key)
            if value == "—":
                hint = "No living prey" if key == "mean_grouping" else "No living cells"
            elif key == "mean_grouping":
                value += " u"
            row = (0, y-24, 344, 36)
            if p.register(key, row, hint=hint):
                p.pair(label, value, y)
                p.focus(key, row, True)
        lines = ("Choose a cell on the map to trace its", "lineage and inspect its neural activity.")
        label, key = "Inspect first cell", "Inspect cell"
        if not n:
            lines = ("No living cells remain.", "Review the final counts or repeat the run.")
            label = key = "Repeat run"
        elif run.subject:
            label = f"Inspect {run.subject.species.lower()} #{run.selected}"
        for i, line in enumerate(lines):
            p.text(line, 0, 776+24*i, color="muted")
    p.button(key, (0, ui.footer, 344, 40), label, "follow" if n else None)
