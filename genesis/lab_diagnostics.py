"""Global reconciliation, measured intervals and observed death events (plate 04)."""
from collections import Counter

from .lab_layout import BODY_TOP, PINNED_END
from .lab_observer import clock, metric, number
from .lab_style import RADII
from .neural import CAP, FOOD_CAP


TABS = ("Totals", "Recent rates", "Deaths")
CAUSES = ("caught", "starved", "age")
MEANS = (("Energy", "mean_energy"), ("Inherited speed u/s", "mean_speed"),
         ("Sense u", "mean_sense"), ("Radius u", "mean_size"), ("Half-angle rad", "mean_fov"),
         ("Longevity ×", "mean_longevity"), ("Prey spacing u", "mean_grouping"),
         ("Distinct brains", "distinct_brains"), ("Highest generation", "generation"))


def balance(frame):
    return frame.recipe.prey + frame.recipe.predators + frame.metrics["births"] - frame.metrics["deaths"]


def reconcile(frame):
    counts = Counter(item[3] for item in frame.food)
    failures = []
    for name, actual, expected in (("Living cells", len(frame.cells), balance(frame)),
                                   ("Causes", sum(frame.metrics["death_causes"].values()),
                                    frame.metrics["deaths"])):
        if actual != expected:
            failures.append(f"{name} {actual:,} · expected {expected:,}")
    limits = [("Living cells", len(frame.cells), CAP), ("Food", len(frame.food), FOOD_CAP)]
    limits.extend((f"Grain {label}", counts[i], FOOD_CAP//3) for i, label in enumerate("ABC"))
    for name, actual, limit in limits:
        if actual > limit:
            failures.append(f"{name} {actual:,} · expected ≤ {limit:,}")
    return failures


def recent_rates(frame):
    first = next((r for r in frame.samples if r["tick"] >= max(0, frame.tick-1200)), None)
    dt = (frame.tick-first["tick"])/20 if first else 0
    changes = {}
    for key in ("births", "deaths", "catches", "collisions", "net living", "food"):
        if not dt:
            changes[key] = (None, None)
        else:
            delta = (len(frame.cells)-first["prey"]-first["predators"] if key == "net living"
                     else frame.metrics[key]-first[key])
            changes[key] = (delta, delta/dt)
    return dt, changes


def death_rows(frame):
    return frame.events[::-1]


def anchor_deaths(before, after, offset):
    """Keep the first partially visible event at the same y, even on turnover."""
    if not before or not offset:
        return offset, False
    index = min(len(before)-1, max(0, (offset+BODY_TOP-292)//44))
    try:
        return offset + 44*(after.index(before[index])-index), False
    except ValueError:
        return 44*len(after), True


def draw_totals(p, frame):
    ui, m = p.ui, frame.metrics
    p.text("Population balance", 0, 234, "section")
    p.rule(251)
    p.pair("Founders", number(frame.recipe.prey+frame.recipe.predators), 284)
    p.pair("Births", number(m["births"], signed=True), 318)
    p.pair("Deaths", number(-m["deaths"]), 352)
    r = (0, 372, 344, 48)
    if ui.failures:
        p.box(r, "alert", radius=RADII["tag"])
        p.text("! Count mismatch", 16, 402, "body_bold", "rust")
        for i, failure in enumerate(ui.failures):
            p.text(failure, 0, 448+32*i, "small", "rust")
    else:
        p.box(r, "deep", radius=RADII["tag"])
        p.icon("check", 22, 396, "prey")
        p.text("Living cells", 44, 402, "body_bold", "prey")
        p.text(number(balance(frame)), 328, 402, "clock", "prey", "right")
    with p.local(y=32*len(ui.failures)):
        p.text("Cause of death", 0, 470, "section")
        total = m["deaths"]
        p.text(f"{total:,} total", 344, 470, "axis", "muted", "right")
        parts = [(m["death_causes"].get(key, 0), color)
                 for key, color in zip(CAUSES, ("rust", "gold", "muted"))]
        p.bar(492, 12, total, parts)
        p.polygon([(7,530),(14,542),(0,542)], "rust")
        p.polygon([(7,565),(14,572),(7,579),(0,572)], "gold")
        p.circle(7, 608, 6, "muted")
        for i, (count, _) in enumerate(parts):
            y = 542+36*i
            p.text(CAUSES[i].title(), 28, y)
            p.text(number(count), 222, y, "data", align="right")
            p.text(f"{count/total:.1%}" if total else "—", 344, y, "data", "muted", "right")
        p.rule(644)
        p.text("Activity", 0, 688, "section")
        p.text(f"{frame.tick/20:,.2f} s", 344, 688, "axis", "muted", "right")
        p.pair("Predator catches", number(m["catches"]), 731)
        p.pair("Rock collisions", number(m["collisions"]), 767)
        p.pair("Mean energy", metric(m, "mean_energy"), 803)


def draw_rates(p, frame):
    dt, rates = recent_rates(frame)
    p.text(f"Last {dt:.2f} s" if dt else "Waiting for simulation time", 0, 234, "section")
    p.text("Metric", 0, 278, "kicker", "muted")
    p.text("Change", 216, 278, "kicker", "muted", "right")
    p.text("/ s", 344, 278, "kicker", "muted", "right")
    for i, (key, (delta, rate)) in enumerate(rates.items()):
        y = 322+i*44
        p.text("Food change" if key == "food" else key.capitalize(), 0, y)
        p.text(number(delta, signed=True), 216, y, "data", align="right")
        p.text(number(rate, 3, signed=True), 344, y, "data", align="right")


def draw_deaths(p, frame):
    events = death_rows(frame)
    if not events:
        p.text("No deaths recorded.", 0, 234, "section")
        return
    p.text(f"{len(events)} of {frame.metrics['deaths']:,} deaths", 0, 234, "section")
    p.text("Event time · newest first", 0, 270, color="muted")
    for j, (tick, i, cause) in enumerate(events):
        y = 292+44*j
        key, r = f"death:{i}", (0, y, 344, 44)
        known = i in p.ui.run.family.records
        if not p.register(key, r, known, group="events"):
            continue
        if key in (p.ui.hover, p.ui.pressed):
            p.box(r, "hover")
        if not known:
            p.circle(9, y+22, 7, "muted", 1.8)
            p.line([(4,y+27), (14,y+17)], "muted", 1.8)
        p.text(clock(tick, True), 24, y+28, "axis")
        p.text(f"#{i}", 218, y+28, "axis", align="right")
        p.text(cause.title(), 344, y+28, align="right")
        p.focus(key, r, True)


def draw_diagnostics(p):
    ui, frame = p.ui, p.ui.run.frame
    end = {"Totals": PINNED_END+32*len(ui.failures), "Recent rates": PINNED_END,
           "Deaths": max(PINNED_END, 316+44*len(frame.events))}[ui.diagnostic]
    with ui.body(p, "Diagnostics", end):
        p.text(f"Measured at tick {frame.tick:,}", 0, 124, color="muted")
        p.segments("diagnostics", (0,148,344,40), TABS, ui.diagnostic)
        {"Totals": draw_totals, "Recent rates": draw_rates, "Deaths": draw_deaths}[ui.diagnostic](p, frame)
    p.button("Population means", (0,ui.footer,344,40), "Population means", "arrow")


def draw_means(p):
    ui = p.ui
    with ui.body(p, "Population means", 718, detail=True, pinned=False):
        p.text("Founders", 228, 152, "kicker", "muted", "right")
        p.text("Living", 344, 152, "kicker", "muted", "right")
        y = 200
        for label, name in MEANS:
            lines = p.wrap(label, 112)
            for j, line in enumerate(lines):
                p.text(line, 0, y+22*j, color="muted")
            for x, row in ((228, ui.run.founders), (344, ui.run.frame.metrics)):
                p.text(metric(row, name), x, y, "data", align="right")
            y += max(44, len(lines)*22)
        for j, line in enumerate(p.wrap("Population composition can change as cells die.")):
            p.text(line, 0, y+24*j, color="muted")
