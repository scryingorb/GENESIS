"""Lineage, inherited traits and non-selecting family previews (plate 02)."""
from . import lab_network
from .lab_art import cell_master, pose_index
from .lab_controls import arc
from .lab_family import TRAITS
from .lab_layout import BODY_TOP, LINEAGE_END
from .lab_observer import clock, number
from .lab_style import RADII


def change_subject(ids, current, direction):
    if not ids:
        return None
    ordered = sorted(ids, reverse=direction < 0)
    if current is None:
        return ordered[0]
    return next((i for i in ordered if direction*(i-current) > 0), ordered[0])


def _glyph(p, record, x, y, scale):
    name = cell_master(record.predator, pose_index(record.id))
    p.glyph(name, x, y, scale, -30)


def _summary(run, path, children):
    subject = run.subject
    records = run.family.records
    parent = records.get(subject.parent)
    dead = [i for i in path[:-1] if i in records and not records[i].alive]
    alive = sum(records[i].alive for i in children)
    gap = path[0] not in records
    if not gap and parent and parent.alive and len(children) == alive == len(dead) == 1:
        return (f"#{dead[0]} died. Parent #{parent.id} and one child,", f"#{children[0]}, are alive.")
    status = "founder"
    if subject.parent:
        state = "unobserved" if not parent else "living" if parent.alive else "dead"
        status = f"#{subject.parent} {state}"
    lines = [f"Parent {status} · {len(children)} observed children",
             f"{alive} living · {len(children)-alive} dead · {run.family.evictions:,} records pruned"]
    if gap:
        lines.append("Earlier records unavailable.")
    return lines


def _stops(p, path, children):
    run = p.ui.run
    records = run.family.records
    nodes = path + (children if len(children) <= 1 else [None])
    generations = [records[i].generation for i in nodes if i in records]
    if len(children) > 1:
        generations.append(records[children[0]].generation)
    if generations:
        span = f"G{min(generations)} – G{max(generations)}"
        p.text(span, 344, 610, "axis", "muted", "right")
    nodes = nodes[-6:]
    for j, i in enumerate(nodes):
        x = 24+59*j
        if j+1 < len(nodes):
            p.line([(x+12,656), (x+47,656)], "edge", 1.5)
    for j, i in enumerate(nodes):
        x = 24+59*j
        key = f"relative:{i}" if i else "Child group"
        subject = i == run.selected
        record = run.subject if subject else records.get(i)
        label = f"#{i}" if i else f"{len(children)}+"
        hint = label if record else "Unobserved" if i else f"{len(children)} observed children"
        r = (x-24, 631, 48, 72)
        if not p.register(key, r, hint=hint, group="lineage", selected=subject):
            continue
        if subject or key in (p.ui.hover, p.ui.pressed):
            p.box(r, "active" if subject else "hover", radius=RADII["button"])
            if subject:
                p.box(r, "blue", 1.5, RADII["button"])
        color = "blue" if subject else "ink"
        if i is None:
            p.line([(x-8,650),(x-8,656),(x+8,656)], "ink", 1.5)
            p.line([(x+8,650),(x+8,662)], "ink", 1.5)
        elif not record:
            p.line(arc(x, 656, 8), "muted", 1.8, (3,3))
            color = "muted"
        elif not record.alive:
            p.circle(x, 656, 8, "muted", 1.8)
            p.line([(x-6,662),(x+6,650)], "muted", 1.8)
            if not subject:
                color = "muted"
        else:
            _glyph(p, record, x, 656, 1.5 if subject else 1.2)
        style = "axis_bold" if subject else "axis"
        if p.measure(label, style) > 44:
            label = "…" + label[-3:]
        p.text(label, x, 691, style, color, "center")
        p.focus(key, r, True)


def draw_lineage(p, path, children, summary, expanded):
    ui, run = p.ui, p.ui.run
    subject, cell = run.subject, run.last
    last = "" if subject.alive else "Last "
    p.pair(last + ("energy" if last else "Energy"), f"{cell.energy:.2f} / 170", 228)
    p.bar(244, 6, 170, [(cell.energy, "rust" if cell.predator else "prey")])
    p.text("Meals", 0, 284, color="muted")
    p.text(number(cell.meals), 128, 284, "data", align="right")
    p.text("Last memory" if last else "Memory", 172, 284, color="muted")
    p.text(number(cell.memory, 2, signed=True), 344, 284, "data", align="right")
    p.rule(306)
    p.text("Inherited traits", 0, 348, "section")
    p.text("TRAIT", 0, 382, "kicker", "muted")
    p.text(f"#{cell.id}", 224, 382, "kicker", "muted", "right", 108)
    compare = f"VS #{subject.parent}" if subject.parent else "VS —"
    p.text(compare, 344, 382, "kicker", "muted", "right", 112)
    deltas = run.family.deltas(cell.id) if cell.id in run.family.records else (None,)*5
    for i, ((label, name, units, places), delta) in enumerate(zip(TRAITS, deltas)):
        y = 414+32*i
        if delta is None:
            r = (0, y-22, 344, 32)
            reason = "Unobserved parent" if subject.parent else "Founder"
            if not p.register(name, r, hint=reason):
                continue
            p.focus(name, r, True)
        p.text(label, 0, y)
        value = number(getattr(cell.genome, name), places)
        p.text(value+units, 224, y, "data", align="right")
        p.text(number(delta, places, signed=True), 344, y, "data", "blue", "right")
    p.rule(568)
    p.text("Direct line", 0, 610, "section")
    _stops(p, path, children)
    for j, line in enumerate(summary):
        p.text(line, 0, 734+24*j, color="muted")
    shift = (len(summary)-2)*24
    if expanded:
        p.button("Family list", (0,778+shift,344,40), "Family list")
        shift += 56
    p.rule(782+shift)
    p.text(subject.fingerprint, 0, 809+shift, "axis", "muted")
    p.text("GENOME", 344, 809+shift, "kicker", "muted", "right")


def inspect_cell(p):
    ui, run = p.ui, p.ui.run
    subject = run.subject
    living = len(run.frame.cells)
    if not subject:
        with ui.body(p, "Choose a cell" if living else "No living cells"):
            if living:
                p.glyph("engraving", 228, 220, 1.4)
                for j, line in enumerate(p.wrap("Select a living cell or use [ and ] to browse.")):
                    p.text(line, 0, 328+24*j, color="muted")
        if living:
            p.button("Inspect cell", (0,ui.footer,344,40), "Inspect first cell", "follow")
        else:
            p.button("View diagnostics", (0,ui.footer,344,40), "View diagnostics")
        return
    title = f"{subject.species} #{subject.id}"
    move = 56 if p.measure(title, "page") > 216 else 0
    network = ui.inspect_tab == "Network"
    death = []
    if not subject.alive:
        cause = subject.cause.title() if subject.cause else "Cause unavailable"
        when = clock(subject.event, True) if subject.event is not None else "—"
        death = p.wrap(f"Died · {cause} · {when}")
    shift = move+24*len(death)
    end = LINEAGE_END+shift
    if not network:
        path, children = run.family.ancestry(subject.id), run.family.children(subject.id)
        expanded = (len(path)+bool(children) > 6 or len(children) > 1 or run.family.evictions
                    or path[0] not in run.family.records)
        summary = [line for text in _summary(run, path, children) for line in p.wrap(text)]
        end += 24*(len(summary)-2)+56*bool(expanded)
    def follow_button(rect):
        p.button("Follow", rect, "Unfollow" if ui.following else "Follow", "follow",
                 enabled=subject.alive, selected=ui.following,
                 hint="" if subject.alive else "Select a living cell first")
    if not move:
        follow_button((228,54,116,40))
    with ui.body(p, title, end, lineage=True):
        if move:
            follow_button((0,BODY_TOP,344,40))
        for j, line in enumerate(death):
            p.text(line, 0, 124+move+24*j, color="muted")
        with p.local(y=shift):
            _glyph(p, subject, 14, 119, 1.5)
            status = "Living   ·   " if subject.alive else ""
            p.text(f"{status}Generation {subject.generation}", 40, 124, "body_bold",
                   "rust" if subject.predator else "prey")
            age = ("" if subject.alive else "Last age ") + f"{run.last.age:.2f} s"
            p.text(age, 344, 124, "data", "muted", "right")
            p.segments("inspect", (0,148,344,40), ("Lineage","Network"), ui.inspect_tab)
            if network:
                lab_network.draw_network(p)
            else:
                draw_lineage(p, path, children, summary, expanded)
    if network:
        p.button(lab_network.BROWSE, (0,ui.footer,344,40), lab_network.BROWSE)
        return
    enabled = living >= (2 if subject.alive else 1)
    p.button("Previous cell", (0,ui.footer,164,40), "Previous cell", enabled=enabled)
    p.button("Next cell", (176,ui.footer,168,40), "Next cell", enabled=enabled)


def draw_relative(p, i):
    ui = p.ui
    r = ui.run.subject if i == ui.run.selected else ui.run.family.records.get(i)
    with ui.body(p, f"Relative #{i}", 684, detail=True):
        if r:
            rows = [("Species", r.species), ("Generation", number(r.generation)),
                    ("Parent", f"#{r.parent}" if r.parent else "Founder"),
                    ("First seen", clock(r.seen, True)),
                    ("Died", clock(r.event, True) if r.event is not None else "—"),
                    ("Cause", r.cause.title() if r.cause else "—")]
            rows.extend((label, number(getattr(r.genome, key), places)+units)
                        for label, key, units, places in TRAITS)
            for j, (label, value) in enumerate(rows):
                p.pair(label, value, 200+44*j)
        else:
            p.text("Unobserved", 0, 200, color="muted")
    enabled = bool(r and r.alive)
    p.button("Select relative", (0,ui.footer,164,40), "Select", enabled=enabled)
    p.button("Follow relative", (176,ui.footer,168,40), "Follow", "follow", enabled=enabled)


def draw_family_list(p, tab):
    ui, run = p.ui, p.ui.run
    ids = (run.family.children(run.selected) if tab == "Children"
           else run.family.ancestry(run.selected)[-2::-1] if run.subject.parent else [])
    with ui.body(p, "Family list", 184+44*len(ids), detail=True, pinned=False):
        p.segments("family", (0,124,344,40), ("Ancestors","Children"), tab)
        for j, i in enumerate(ids):
            r = run.family.records.get(i)
            y = 184+44*j
            key, rect = f"relative:{i}", (0,y,344,44)
            if not p.register(key, rect, group="relatives"):
                continue
            if key in (ui.hover, ui.pressed):
                p.box(rect, "hover")
            p.text(f"#{i}", 0, y+28, "data")
            p.text(f"G{r.generation}" if r else "—", 160, y+28, "data", align="right")
            p.text("Unobserved" if not r else "Living" if r.alive else "Died", 344, y+28, align="right")
            p.focus(key, rect, True)
