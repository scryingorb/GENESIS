"""Plate 08. Display retained activations and the inherited controller in storage order."""
from functools import lru_cache
from math import isfinite
from typing import NamedTuple

from .lab_art import flatten_curve, rasterize, sprite_blit
from .lab_controls import dashes
from .lab_masters import Path
from .lab_observer import number
from .lab_style import small_surface
from .neural import N_HIDDEN, N_INPUT, N_OUTPUT, WEIGHTS


CHANNELS = {
    "fa": "Food bearing sine", "fp": "Food proximity",
    "ea": "Opposite-species bearing sine", "ep": "Opposite-species proximity",
    "wa": "Wall response", "oa": "Rock direction", "op": "Rock proximity",
    "en": "Energy / 170", "vs": "Previous speed / 75", "me": "Previous memory",
    "ph": "Phase sine", "fl": "Species flag (predator +1, prey −1)",
    "sa": "Same-species direction", "sp": "Same-species proximity",
}
HIDDEN = tuple(f"H{i}" for i in range(N_HIDDEN))
OUTPUT = ("Turn", "Effort", "Memory")
BROWSE = f"Browse {WEIGHTS} weights"


def channel_label(code):
    if code in HIDDEN:
        return f"Hidden unit {code}"
    return CHANNELS.get(code, code)


class Weight(NamedTuple):
    index: int
    source: str
    target: str
    value: float


@lru_cache(maxsize=1)
def weight_rows(weights):
    """Match Genome.activate, including the final bias of each target block."""
    links = ((source, target)
             for sources, targets in ((tuple(CHANNELS), HIDDEN), (HIDDEN, OUTPUT))
             for target in targets for source in (*sources, "Bias"))
    return tuple(Weight(i, source, target, weights[i]) for i, (source, target) in enumerate(links))


class Edge(NamedTuple):
    index: int
    curve: tuple
    color: str
    width: float
    dash: tuple | None


@lru_cache(maxsize=1)
def visible_edges(weights):
    edges = []
    for i, source, target, w in weight_rows(weights):
        if source == "Bias" or abs(w) <= .60:
            continue
        if target in HIDDEN:
            x, y = 40, 296+20*tuple(CHANNELS).index(source)
            u, v = 146, 301+50*HIDDEN.index(target)
        else:
            x, y = 208, 301+50*HIDDEN.index(source)
            u, v = 268, 326+100*OUTPUT.index(target)
        edges.append(Edge(i, ((x,y), (x+30,y), (u-30,v), (u,v)),
                          "prey" if w > 0 else "rust", 2.4 if abs(w) > 1.5 else 1.5,
                          None if w > 0 else (5,4)))
    return tuple(edges)


def _wires(edges, scale):
    # Supersample the two stroke weights. Both round to 2 on a 1x integer grid.
    paths = []
    for _, curve, color, width, dash in edges:
        points = flatten_curve(curve, .25/scale)
        for line in dashes(points, dash) if dash else (points,):
            paths.append(Path(tuple((x-154, y-426) for x, y in line), None, color, width))
    return rasterize(paths, scale)


def _node(p, x, y, value):
    p.circle(x, y, 10, "sheet")
    p.circle(x, y, 10, "ink", 1.3)
    if value:
        p.circle(x, y, max(1, 8*abs(value)), "prey" if value > 0 else "rust")
    p.box((x+14, y-11, 48, 23), "sheet")
    p.text(number(value, 2, signed=True), x+17, y+5, "axis")


def _diagram(p, cell):
    waiting = cell.hidden == cell.output == ()
    if not waiting and not all(
        isinstance(values, tuple) and len(values) == count and
        all(type(v) in (int, float) and isfinite(v) and abs(v) <= 1 for v in values)
        for values, count in ((cell.hidden, N_HIDDEN), (cell.output, N_OUTPUT))
    ):
        p.text("Activation unavailable", 0, 267, color="muted")
        return
    for x, name, align in ((0,"INPUT","left"), (146,"HIDDEN","center"), (344,"OUTPUT","right")):
        p.text(name, x, 267, "kicker", "muted", align)
    edges = visible_edges(cell.genome.weights)
    if edges and p.target is not None:
        surface = small_surface(_wires, edges, p.scale)
        p.target.blit(*sprite_blit(surface, p.point(154,426)))
    for i, code in enumerate(CHANNELS):
        y = 296+20*i
        p.text(code, 0, y+5, "axis", "muted")
        p.circle(40, y, 5, "sheet")
        p.circle(40, y, 5, "edge", 1.6)
    for i in range(N_HIDDEN):
        _node(p, 146, 301+50*i, None if waiting else cell.hidden[i])
    for i, label in enumerate(OUTPUT):
        y = 326+100*i
        _node(p, 268, y, None if waiting else cell.output[i])
        p.text(label, 344, y-18, "hint", "muted", "right")
    if waiting:
        p.text("Awaiting first activation", 0, 580, "hint", "muted")
    p.line([(0,596),(26,596)], "prey", 2.4)
    p.text("Positive", 36, 601, "hint")
    p.line([(128,596),(154,596)], "rust", 2.4, (5,4))
    p.text("Negative", 164, 601, "hint")
    p.text("|w| > 0.60", 344, 601, "axis", align="right")


def draw_network(p):
    run = p.ui.run
    p.text("Neural activity", 0, 230, "section")
    p.text(f"{N_INPUT} → {N_HIDDEN} → {N_OUTPUT}", 344, 230, "axis", "muted", "right")
    _diagram(p, run.last)
    p.rule(626)
    p.text("Controller", 0, 668, "section")
    p.pair("Genome", run.subject.fingerprint, 711)
    p.pair("Weights with biases", str(WEIGHTS), 745)
    p.text("Open circles mark input channels.", 0, 784, color="muted")
    p.text("Only hidden and output values are stored.", 0, 806, color="muted")


def draw_weights(p):
    rows = weight_rows(p.ui.run.last.genome.weights)
    with p.ui.body(p, "Weights", 172+44*len(rows), detail=True, pinned=False):
        for title, x in zip(("INDEX", "SOURCE", "TARGET", "WEIGHT"), (0,56,148,344)):
            p.text(title, x, 152, "kicker", "muted", "right" if x == 344 else "left")
        for i, source, target, value in rows:
            top = 172+44*i
            key = f"weight:{i}"
            r = (0, top, 344, 44)
            if not p.register(key, r, group="weights"):
                continue
            if key in (p.ui.hover, p.ui.pressed):
                p.box(r, "active" if key == p.ui.pressed else "hover")
            for x, text in ((0,str(i)), (56,source), (148,target)):
                p.text(text, x, top+28, "data")
            p.text(number(value, 4, signed=True), 344, top+28, "data", align="right")
            p.focus(key, r, True)


def draw_weight(p, index):
    row = weight_rows(p.ui.run.last.genome.weights)[index]
    lines = p.wrap(channel_label(row.source))
    with p.ui.body(p, f"Weight {index}", 304+24*len(lines), detail=True, pinned=False):
        for j, line in enumerate(lines):
            p.text(line, 0, 152+24*j, "body_bold")
        with p.local(y=24*(len(lines)-1)):
            p.pair("Source", row.source, 200)
            p.pair("Target", row.target, 244)
            p.pair("Weight", repr(row.value), 288)
