"""Detached seven-field recipe editor and blocking review (plates 03 and 10)."""
from dataclasses import asdict, dataclass, field
from decimal import Decimal, localcontext
import re

from .lab_layout import BODY_TOP, PINNED_END, Rect, ScrollRegion
from .lab_style import RADII
from .neural import Recipe


FIELDS = {
    "seed": ("Seed", "0", "4294967295"),
    "prey": ("Starting prey", "20", "160"),
    "predators": ("Predators", "0", "24"),
    "food_rate": ("Food attempts / s", "8", "45"),
    "mutation": ("Mutation", "0.02", "0.30"),
    "pressure": ("Metabolism", "0.60", "1.50"),
}
STRATEGIES = ("balanced", "cautious", "exploratory", "efficient")
LABELS = {**{k: row[0] for k, row in FIELDS.items()}, "strategy": "Founder strategy"}
HINTS = {"food_rate": "Spawn attempts per second, subject to per-kind caps.",
         "mutation": "Mutation noise scale, not a percentage.",
         "pressure": "Metabolism scales energy upkeep."}


def display(key, value):
    if key == "strategy":
        return value.title()
    if key in ("mutation", "pressure"):
        whole, _, fraction = format(Decimal(str(value)), "f").partition(".")
        return whole + "." + fraction.ljust(2, "0")
    return str(value)


def parse_value(key, value):
    if not isinstance(value, str) or len(value) > 32:
        raise ValueError(key)
    value = value.strip(" ")
    if key == "strategy":
        if value not in STRATEGIES:
            raise ValueError(key)
        return value
    _, low, high = FIELDS[key]
    decimal = "." in low
    pattern = r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)" if decimal else r"[+-]?[0-9]+"
    if not re.fullmatch(pattern, value) or not Decimal(low) <= Decimal(value) <= Decimal(high):
        raise ValueError(key)
    return float(value) if decimal else int(value)


@dataclass
class Draft:
    values: dict[str, str]
    blurred: set = field(default_factory=set)
    rejected: bool = False

    @classmethod
    def from_recipe(cls, recipe):
        values = {k: display(k, v) for k, v in asdict(recipe).items()}
        values["strategy"] = recipe.strategy
        return cls(values)

    def set_value(self, key, value):
        if key not in LABELS or not isinstance(value, str) or len(value) > 32:
            raise ValueError(key)
        self.values[key] = value
        self.rejected = False

    def valid(self, key):
        try:
            parse_value(key, self.values[key])
        except (KeyError, ValueError):
            return False
        return True

    def errors(self, review=False):
        errors = {}
        for key, (_, low, high) in FIELDS.items():
            if self.valid(key):
                continue
            if not review and key not in self.blurred and self.values.get(key, "").strip() in (
                    "", "+", "-", ".", "+.", "-."):
                continue
            kind = "number" if "." in low else "whole number"
            errors[key] = f"! Enter a {kind} from {low} to {high}."
        if not self.valid("strategy"):
            errors["strategy"] = "! Choose one founder strategy."
        return errors

    def validate(self):
        if set(self.values) != set(LABELS):
            raise ValueError("Recipe has missing or unknown fields")
        return Recipe.parse({k: parse_value(k, v) for k, v in self.values.items()})

    def diff(self, active):
        parsed = self.validate()
        return {k: (v, getattr(parsed, k)) for k, v in asdict(active).items()
                if v != getattr(parsed, k)}

    def increment_seed(self):
        if self.valid("seed"):
            seed = parse_value("seed", self.values["seed"])
            self.set_value("seed", str((seed+1) % 2**32))

    def nudge(self, key, direction):
        if not self.valid(key):
            return
        _, low, high = FIELDS[key]
        step = Decimal(".01" if "." in low else "1")
        with localcontext() as context:
            context.prec = 36
            new = Decimal(self.values[key]) + step*direction
            self.set_value(key, display(key, min(Decimal(high), max(Decimal(low), new))))


@dataclass
class Review:
    recipe: Recipe
    repeat: bool
    dirty: bool
    error: bool = False
    offset: int = 0
    confirmed: bool = False

    def confirm_start(self):
        # The owning lab builds a candidate from this command before swapping.
        if not self.confirmed:
            parsed = Recipe.parse(asdict(self.recipe))
            self.confirmed = True
            return parsed


def text_field(p, key, y, error):
    ui = p.ui
    value = ui.draft.values[key]
    r = (196, y, 148, 40)
    if not p.register(key, r, hint=HINTS.get(key, "")):
        return
    title, low, high = FIELDS[key]
    p.text(title, 0, y+14, "body_bold")
    p.text(f"{low}–{high}", 0, y+36, "axis", "muted")
    editing = ui.edit and ui.edit.key == key
    color = "rust" if error else "blue" if editing else "ink"
    border = "rust" if error else "blue" if editing or ui.hover == key else "edge"
    p.box(r, "alert" if error else "sheet", radius=RADII["input"])
    p.box(r, border, 2 if error else 1, RADII["input"])
    p.focus(key, r)
    width = p.measure(value, "input")
    right = 330
    if editing:
        caret = p.measure(value[:ui.edit.caret], "input")
        right = max(right, 210+width-caret)
        ui.edit.origin = right-width+p.x
    x = right-width
    with p.local(clip=p.rect((208,y+4,126,32))):
        if editing:
            a, b = ui.edit.selection
            if a != b:
                start = p.measure(value[:a], "input")
                end = p.measure(value[:b], "input")
                p.box((x+start,y+8,end-start,24), "active")
                color = "ink"
            p.line([(x+caret+2,y+9), (x+caret+2,y+31)], "rust" if error else "blue", 1.6)
        p.text(value, right, y+26, "input", color, "right")


def draw_recipe(p):
    ui, draft = p.ui, p.ui.draft
    errors = {key: p.wrap(msg, 344, "small") for key, msg in draft.errors().items()}
    added = {key: 36+22*(len(lines)-1) for key, lines in errors.items()}
    extra = sum(added.values())
    positions = {}
    shift = 0
    for i, key in enumerate(FIELDS):
        positions[key] = 157+68*i+shift
        shift += added.get(key, 0)
    positions["strategy"] = 607+shift
    # Reveal the actual shifted row, including the error's last descender.
    # Only do this on focus, editing or resize so wheel scrolling stays free.
    if ui.edit and ui.edit.reveal:
        ui.reveal_focus, ui.edit.reveal = True, False
    focused = "strategy" if ui.menu == "strategy" else ui.focus
    if ui.reveal_focus and focused in positions:
        height = 42+added[focused] if focused in errors else 40
        ui.reveal_row = positions[focused]-BODY_TOP, height
    try:
        changes = draft.diff(ui.run.frame.recipe)
    except ValueError:
        changes = None
    with ui.body(p, "Next experiment", PINNED_END+extra+36*int(draft.rejected)):
        p.text("Draft only. The current run stays intact.", 0, 124, color="muted")
        for key in FIELDS:
            y = positions[key]
            text_field(p, key, y, key in errors)
            if key in errors:
                for j, line in enumerate(errors[key]):
                    p.text(line, 0, y+73+22*j, "small", "rust")
            p.rule(y+53+added.get(key, 0))
        y = positions["strategy"]
        r = (0, y, 344, 40)
        if p.register("strategy", r):
            p.text("Founder strategy", 0, y-17, "body_bold")
            invalid = "strategy" in errors
            p.box(r, "alert" if invalid else "sheet", radius=RADII["input"])
            edge = "blue" if "strategy" in (ui.hover, ui.focus) else "edge"
            p.box(r, "rust" if invalid else edge, 2 if invalid else 1, RADII["input"])
            p.text(draft.values["strategy"].title(), 14, y+26)
            p.icon("chevron", 320, y+20)
            p.focus("strategy", r)
        for j, line in enumerate(errors.get("strategy", ())):
            p.text(line, 0, y+73+j*22, "small", "rust")
        with p.local(y=extra):
            valid = draft.valid("seed")
            wrap = valid and parse_value("seed", draft.values["seed"]) == 2**32-1
            p.button("Next seed", (0,666,164,40), "Next seed", "plus", enabled=valid,
                     hint="Next seed wraps to 0" if wrap else "")
            p.button("Defaults", (176,666,168,40), "Defaults", "repeat")
            if changes is not None:
                summary, detail = "No changes", ""
                if len(changes) == 1:
                    key, (old, new) = next(iter(changes.items()))
                    summary = "1 change"
                    detail = f"{LABELS[key]} {display(key, old)} → {display(key, new)}"
                    if p.measure(detail, "data") > 204:
                        detail = "Review value"
                elif changes:
                    summary, detail = f"{len(changes)} changes", "Review all"
                p.box((0,726,344,52), "hover", radius=RADII["tag"])
                p.box((0,726,4,52), "blue")
                p.text(summary, 16, 758, "body_bold", "blue")
                p.text(detail, 328, 758, "data", "blue", "right")
            if draft.rejected:
                p.text("Recipe rejected. Check all seven values.", 0, 800, "small", "rust")
    p.button("Repeat run", (0,ui.footer,144,40), "Repeat run")
    p.button("Review draft", (156,ui.footer,188,40), "Review draft", "arrow",
             primary=True, enabled=bool(changes))


def draw_comparison(p):
    ui, review = p.ui, p.ui.review
    current, candidate = ui.run.frame.recipe, review.recipe
    box = p.layout.place_overlay(560, 576)
    ui.panel(p, box)
    x, y, w, h = box
    title = ("Repeat" if review.repeat else "Start") + f" seed {candidate.seed}?"
    p.text(title, x+24, y+44, "section")
    clip = Rect(x+24, y+56, w-48, h-144)
    lines = p.wrap("Starting replaces this run and its history. Evidence cannot restore it.", clip.w)
    if review.dirty:
        lines.append("The current draft will also be cleared.")
    if current == candidate:
        lines.append("Same recipe · replay from tick 0")
    if review.error:
        lines.append("Couldn’t start this recipe")
    rows = []
    for key, label in LABELS.items():
        a, b = display(key, getattr(current, key)), display(key, getattr(candidate, key))
        stacked = max(p.measure(t, "data") for t in (a, b)) > (clip.w-156)/2-12
        rows.append((label, a, b, stacked))
    content = 44+24*len(lines)+sum(80 if row[-1] else 44 for row in rows)
    region = ScrollRegion.layout(clip, content, review.offset)
    ui.scroll = region
    with p.local(clip.x, clip.y-region.offset, clip=clip):
        for i, line in enumerate(lines):
            p.text(line, 0, 24+i*24, color="rust" if review.error and i == len(lines)-1 else "ink")
        top = 24*len(lines)+36
        middle = 156+(clip.w-156)/2
        for name, pos in (("Field",0), ("Current",middle), ("Next",clip.w)):
            p.text(name, pos, top, "kicker", "muted", "right" if pos else "left")
        for label, a, b, stacked in rows:
            top += 8
            if a != b:
                p.box((0,top,4,40), "blue")
                p.text("Changed", 10, top+36, "hint", "blue")
            p.text(label, 10, top+16)
            if stacked:
                for i, (name, value) in enumerate((("Current",a), ("Next",b))):
                    p.text(name, 10, top+54+i*20, color="muted")
                    p.text(value, clip.w, top+54+i*20, "data", align="right")
            else:
                p.text(a, middle, top+24, "data", align="right")
                p.text(b, clip.w, top+24, "data", "blue" if a != b else "ink", "right")
            top += 72 if stacked else 36
    ui.scrollbar(p, region)
    buttons = ("Cancel", "Retry") if review.error else ("Cancel", "Export first", "Start paused")
    width = (clip.w+12)/len(buttons)-12
    for i, name in enumerate(buttons):
        p.button(name, (clip.x+i*(width+12), box.bottom-64, width, 40), name,
                 destructive=name in ("Start paused", "Retry"))
