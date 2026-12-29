"""Plate 05. A blocking, untimed guide over the current experiment."""
from dataclasses import dataclass
from math import cos, sin, tau

from .lab_art import GRAINS
from .lab_controls import arc
from .lab_layout import MAST_HEIGHT, TARGET, Rect, ScrollRegion
from .lab_observer import clock
from .lab_settings import change_preferences
from .lab_style import RADII


STEPS = (
    ("Read the field", "Look for round prey, pointed predators and gold grains."),
    ("Slow down", "Press Space to pause, then step one tick at a time."),
    ("Trace a family", "Select a cell to compare its traits with its parent’s."),
)
LEAD = ("Each cell inherits a small neural network. Changes pass",
        "from parent to offspring as they compete for food.")


def _folio_contours():
    # The sixteen folio paths share 124 rays, separate from the field contours.
    angles = [i*tau/124 for i in range(124)]
    radii = [1+.16*sin(2*a-.4)+.03*sin(4*a)+.04*cos(7*a) for a in angles]
    for size in range(518, 82, -29):
        yield tuple((349+size*r*cos(a), 428+size*r*sin(a)) for r,a in zip(radii,angles))


FOLIO = tuple(_folio_contours())


def key_plate(p, w, h):
    """Local folio coordinates, with unscaled captions, labels and leaders."""
    scale = min(w/728, (h-118)/722)
    top, left = 64+(h-118-722*scale)/2-64*scale, (w-728*scale)/2

    def at(x,y):
        return left+x*scale, top+y*scale

    p.box((0,0,w,h), "water")
    with p.local(clip=p.rect((0,64,w,h-118))):
        for i, contour in enumerate(FOLIO):
            points = [at(*point) for point in contour]
            if i in (2,6):
                p.polygon(points, "bay" if i == 2 else "deep")
            p.line(points+points[:1], "tide", 1.3*scale, (3*scale,5*scale) if i%2 == 0 else None)
        for x in range(14,728,50):
            for y in range(20,840,50):
                p.circle(*at(x,y), 1.2*scale, "tide")
        for i in range(72):
            a = i*tau/72
            long = i%3 == 0
            p.line([at(364+r*cos(a),420+r*sin(a)) for r in (315,329 if long else 321)],
                   "edge", (1.5 if long else 1)*scale)
        for r, color, width in ((305,"edge",1), (300,"tide",1.5)):
            p.line(arc(*at(364,420), r*scale, steps=192), color, width*scale)
        p.glyph("engraving", *at(318,316), 2.9*scale, -26)
        p.glyph("predator-detail", *at(481,561), 1.3*scale, -151)
        for k,x,y in ((0,522,298), (1,530,348), (2,568,320), (0,587,378), (0,482,386), (1,617,322)):
            p.glyph(GRAINS[k], *at(x,y), 3.6*scale)
        for name, color, width, label, start, bend, tip in (
            ("Prey", "prey", 88, (144,164), 40, 258, (286,213)),
            ("Food", "gold", 88, (639,215), -40, 564, (564,312)),
            ("Predator", "rust", 136, (163,670), 72, 305, (425,550)),
        ):
            x,y = at(*label)
            x = min(w-width/2-4, max(width/2+4,x))
            p.line([(x+start,y), at(bend,label[1]), at(*tip)], color, 1.5)
            p.circle(*at(*tip), 4, color)
            rect = (x-width/2,y-21,width,42)
            p.box(rect, "sheet", radius=RADII["tag"])
            p.box(rect, color, 1.5, RADII["tag"])
            p.text(name, x, y+7, "section_italic", color, "center")
    p.box((0,0,w,h), "edge", 1)
    p.text("FIG. 01", 24, 42, "kicker", "muted")
    p.text("IDENTIFICATION KEY", w-24, 42, "kicker", "muted", "right")
    p.box((24,h-54,w-48,1), "edge")
    p.text("Three forms in the field", 24, h-20, "section_italic")
    p.text("Illustration · not to scale", w-24, h-22, "axis", "muted", "right")


def _compact_key(p, x):
    with p.local(x, MAST_HEIGHT):
        for pos, name, label, color in ((18,"paddler","Prey","prey"), (186,"hunter","Predator","rust"),
                                        (400,"grain-a","Food","gold")):
            p.glyph(name, pos, 40, 2.2)
            p.text(label, pos+32, 47, "section_italic", color)


@dataclass
class Guide:
    first: bool
    caller: tuple
    offset: int = 0

    @classmethod
    def open(cls, ui, first=False):
        ui.guide = cls(first, ui.hold_focus())
        ui.focus = ("Retry" if ui.run is None else "Explore paused") if first else "Back to run"
        ui.keyboard = ui.reveal_focus = True
        ui.pressed = ui.drag = ui.hover = ui.hover_cell = None
        ui.targets = {}
        ui.scroll = None

    def dismiss(self, ui, action):
        if ui.run is None:
            if action in ("Retry", "Close"):
                return action
            return
        if self.first:
            if action not in ("Explore paused", "Start running", "Skip guide", "Escape"):
                return
            change_preferences(ui, guide_seen=True)
            ui.pause()
            ui.playing = action == "Start running" and bool(ui.run.frame.cells) and not ui.failures
            ui.focus = "Field"
        elif action in ("Back to run", "Escape"):
            ui.restore_focus(self.caller)
        else:
            return
        ui.guide = ui.pressed = ui.scroll = ui.last_draw = None
        ui.targets = {}
        ui.reveal_focus = True

    def sample(self, ui):
        if ui.run is None:
            return "Couldn’t prepare the experiment"
        frame = ui.run.frame
        recipe = frame.recipe
        prey = recipe.prey if self.first else frame.metrics["prey"]
        predators = recipe.predators if self.first else frame.metrics["predators"]
        time = "" if self.first else "   /   "+clock(frame.tick, True)
        return f"Seed {recipe.seed}   /   {prey} prey   /   {predators} predators{time}"

    def draw(self, p):
        ui = p.ui
        w,h = p.layout.width, p.layout.height
        wide, short = w >= 1200, h < 720
        x = w-616 if wide else (w-536)/2
        top = 96 if wide else 152
        p.box((0,0,w,h), "paper")
        p.glyph("mark", 44, 36, 1)
        p.text("GENESIS", 76, 45, "mark", limit=156)
        if ui.run is not None or w >= 768:
            p.text("QUICK GUIDE", 252, 41, "kicker", "muted")
        p.box((0,MAST_HEIGHT-1,w,1), "edge")
        if wide:
            with p.local(24,96):
                key_plate(p, w-712, h-120)
        else:
            _compact_key(p, x)

        sample = self.sample(ui)
        lines = [sample]
        if p.measure(sample, "data") > 536:
            seed, counts = sample.split("   /   ", 1)
            lines = [seed, *p.wrap(counts, 536, "data")]
        shift = (h-TARGET[1])/2
        actions = 812+shift if wide and h >= 880 else h-(72 if short else 96)
        title, lead = ("page","body") if short else ("display","lead")
        lead_pitch = 24 if short else 28
        # Preserve the two illustrated lines unless a substitute face reaches the outer margin.
        copy = [line for text in LEAD for line in
                (p.wrap(text, 536, lead) if p.measure(text, lead) > w-x-24 else [text])]
        steps = [(heading,p.wrap(desc,484)) for heading,desc in STEPS]
        first_lead = 172 if short else 236
        rules = first_lead+(len(copy)-1)*lead_pitch+(24 if short else 37)
        decision = rules+sum(96+24*(len(parts)-1) for _,parts in steps)
        content = decision+56+22*(len(lines)-1)
        clip = Rect(x,top,536,actions-12-top)
        cushion = max(0, (clip.h-content)/2)
        if wide and h < 880:
            cushion = min(48,cushion)
        # At 1440 × 960 the reference starts at y=153 (first baseline +20).
        if wide and h >= 880:
            cushion = max(0, min(57+shift, clip.h-content))
        if ui.run is None and ui.scroll is None:
            self.offset = content
        ui.scroll = ScrollRegion.layout(clip, content, self.offset)
        self.offset = ui.scroll.offset
        with p.local(x, top+cushion-ui.scroll.offset, clip=clip):
            p.text("NEURAL ECOSYSTEM", 0, 20, "kicker", "blue")
            p.text("From one cell", 0, 68 if short else 105, title)
            p.text("to the next.", 0, 112 if short else 179, title+"_italic", "blue")
            for i,line in enumerate(copy):
                p.text(line, 0, first_lead+lead_pitch*i, lead)
            for i,(heading,parts) in enumerate(steps, 1):
                p.box((0,rules,536,1), "rule")
                p.text(f"{i:02}", 0, rules+36, "data_bold", "blue")
                p.text(heading, 52, rules+36, "lead_bold")
                for j,line in enumerate(parts):
                    p.text(line, 52, rules+65+24*j, color="muted")
                rules += 96+24*(len(parts)-1)
            p.box((0,decision,536,1), "rule")
            for i,line in enumerate(lines):
                p.text(line, 0, decision+40+22*i, "data", "rust" if ui.run is None else "muted")
        ui.scrollbar(p, ui.scroll)
        if self.first:
            ready = ui.run is not None
            p.button("Explore paused", (x,actions,250,48), "Explore paused", "pause", enabled=ready)
            p.button("Start running", (x+266,actions,270,48), "Start running", "play",
                     primary=True, enabled=ready)
            if not ready:
                p.button("Retry", (w-392,16,176,40), "Retry", "repeat")
            action = "Skip guide" if ready else "Close"
            p.button(action, (w-200,16,176,40), action, "arrow" if ready else None, flat=True)
        else:
            p.button("Back to run", (x,actions,536,48), "Back to run")
            p.button("Guide back", (w-200,16,176,40), "Back to run", "arrow", flat=True)
