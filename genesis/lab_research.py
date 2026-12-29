"""Local research (plate 09). Only an explicit action can submit a snapshot."""
from copy import deepcopy
from dataclasses import asdict, dataclass
import json
from queue import Empty, SimpleQueue
from threading import Thread

from .lab_recipe import LABELS, display
from .lab_style import RADII
from .neural import Recipe
from .research_ai import Report, parse_reply


UNAVAILABLE = "Local model unavailable"
INVALID = "Response could not be validated"
READY = "Proposal ready"
IGNORED = "Previous response ignored"
PAGE = ("Research", "Local research")


@dataclass(frozen=True)
class Snapshot:
    run_id: int
    serial: int
    started: int
    tick: int
    living: int
    brains: int
    history: int


def safe_error(error):
    """Neither exception details nor a failed response belong on the UI queue."""
    if isinstance(error, (ValueError, TypeError, LookupError, RecursionError, OverflowError)):
        return INVALID
    return UNAVAILABLE


def _request(analyze, evidence, snapshot, replies):
    # The worker owns only its copy of the four evidence keys. No UI or World.
    try:
        report = analyze(evidence)
        # The host adapter has the same contract as Client.analyze. Keep even
        # injected results behind the existing strict parser and recipe schema.
        if (type(report) is not Report or type(report.recipe) is not Recipe or
                any(type(s) is not str or not 1 <= len(s) <= 700
                    for s in (report.observation, report.hypothesis))):
            raise ValueError
        report = parse_reply(json.dumps(asdict(report)))
    except Exception as error:
        replies.put((snapshot, None, safe_error(error)))
    else:
        replies.put((snapshot, report, None))


class RequestState:
    """One outstanding request across run replacements. Poll only on the UI thread."""
    def __init__(self, analyze=None):
        self.analyze = analyze
        self._replies = SimpleQueue()
        self.worker = self.pending = None
        self.serial = 0
        self.closed = False
        self.report = self.source = self.error = self._wrapped = None

    def discard(self, *, close=False):
        """Invalidate provenance immediately. A pending worker still owns its slot."""
        self.serial += 1
        self.closed |= close
        self.report = self.source = self.error = self._wrapped = None

    def begin(self, run_id, frame, capture, now_ms):
        if self.closed or self.pending:
            return
        self.discard()
        if self.analyze is None:
            self.error = UNAVAILABLE
            return
        try:
            # World.evidence() slices history but shares the individual rows.
            evidence = deepcopy(capture())
            metrics = evidence["current"]
            if metrics["tick"] != frame.tick or evidence["recipe"] != asdict(frame.recipe):
                raise ValueError
            self.pending = Snapshot(run_id, self.serial, now_ms, frame.tick,
                                    metrics["prey"] + metrics["predators"],
                                    len(evidence["brain_samples"]), len(evidence["history"]))
            self.worker = Thread(target=_request, daemon=True,
                                 args=(self.analyze, evidence, self.pending, self._replies))
            self.worker.start()
        except Exception as error:
            self.pending = self.worker = None
            self.error = safe_error(error)

    def accept(self, run_id):
        """Drain at most one reply, without waiting or starting another request."""
        if not self.pending:
            return
        try:
            snapshot, report, error = self._replies.get_nowait()
        except Empty:
            return
        self.pending = self.worker = None
        if self.closed:
            return
        if snapshot.run_id != run_id or snapshot.serial != self.serial:
            return IGNORED
        self.error = error
        if report is not None:
            self.report, self.source = report, snapshot
            return READY
        return error

    def paragraphs(self, p):
        if self._wrapped is None or self._wrapped[0] != p.scale:
            # Preserve the original report for evidence. Display invalid Unicode
            # and controls unsupported by the font renderer as visible boxes.
            def lines(text):
                return p.wrap("".join(c if c.isprintable() or c in "\r\n\t" else "□" for c in text))
            self._wrapped = p.scale, lines(self.report.observation), lines(self.report.hypothesis)
        return self._wrapped[1:]


def draw_research(p):
    ui = p.ui
    state, frame = ui.research, ui.run.frame
    if state.report:
        draw_proposal(p)
        return
    pending = state.pending
    current = pending and pending.run_id == ui.run_id and pending.serial == state.serial
    with ui.body(p, "Local research", 848, pinned=False):
        p.text("Qwen   ·   On request", 0, 124, "body_bold", "prey")
        if state.error:
            p.box((0,150,344,84), "alert", radius=RADII["button"])
            p.text("! " + state.error, 16, 182, "body_bold", "rust")
            p.text("The simulation is still available.", 16, 212)
            p.button("Retry", (0,258,344,40), "Retry", primary=True)
        else:
            p.rule(150)
            if current:
                title = f"Snapshot · tick {pending.tick:,}"
                tick, living, brains, history = pending.tick, pending.living, pending.brains, pending.history
            else:
                # Same slice as evidence(), without hashing genomes on a render.
                title = "Current snapshot"
                tick, living = frame.tick, len(frame.cells)
                brains, history = min(living, 8), len(frame.samples[-60::5])
            p.text(title, 0, 194, "section")
            p.pair("Elapsed", f"{tick/20:.2f} s", 238)
            p.pair("Living cells", str(living), 274)
            p.pair("Sampled brains", str(brains), 310)
            p.pair("History rows", str(history), 346)
            p.text("Share the recipe, population metrics,", 0, 395, color="muted")
            p.text("sampled history and brain summaries", 0, 419, color="muted")
            p.text("with the local model.", 0, 443, color="muted")
            label = "Analyze ecosystem"
            if current:
                elapsed = max(0, int((ui.now-pending.started)//1000))
                label = f"Analyzing · {elapsed}s"
            elif pending:
                label = "Finishing previous request"
            p.button("Analyze ecosystem", (0,476,344,40), label, primary=True, enabled=not pending)
            if pending:
                p.text("Simulation continues locally.", 0, 540, color="muted")
        p.rule(552)
        p.text("What comes back", 0, 596, "section")
        p.text("One observation, a hypothesis and a", 0, 638, color="muted")
        p.text("recipe for a separate experiment.", 0, 662, color="muted")
        p.text("Review the changes before you start.", 0, 686, color="muted")
        p.box((0,732,344,116), "hover", radius=RADII["button"])
        p.text("OFFLINE BY DEFAULT", 16, 762, "kicker", "blue")
        p.text("The inherited networks keep working", 16, 798)
        p.text("even when Qwen is unavailable.", 16, 821)


def draw_proposal(p):
    ui, state = p.ui, p.ui.research
    active, proposed = ui.run.frame.recipe, state.report.recipe
    source = f"Proposal · seed {active.seed} · tick {state.source.tick:,}"
    heading = p.wrap(source, 344, "body_bold")
    observation, hypothesis = state.paragraphs(p)
    first = 180+24*(len(heading)-1)
    second = first+36+24*(len(observation)-1)+40
    recipe = second+36+24*(len(hypothesis)-1)+40
    rows = []
    y = recipe+16
    for key, label in LABELS.items():
        value = display(key, getattr(proposed, key))
        changed = getattr(proposed, key) != getattr(active, key)
        stacked = p.measure(label, "body")+p.measure(value, "data")+24 > 344
        rows.append((y, label, value, changed, stacked))
        y += 64 if stacked else 40

    with ui.body(p, "Local research", y+8, pinned=True):
        for i, line in enumerate(heading):
            p.text(line, 0, 124+24*i, "body_bold", "blue")
        for title, top, lines in (("Observation",first,observation), ("Hypothesis",second,hypothesis)):
            p.text(title, 0, top, "section")
            for i, line in enumerate(lines):
                baseline = top+36+24*i
                if p.clip.y-6 <= p.y+baseline < p.clip.bottom+18:
                    p.text(line, 0, baseline, cache=False)
        p.text("Next recipe", 0, recipe, "section")
        for top, label, value, changed, stacked in rows:
            if changed:
                p.box((0,top,4,64 if stacked else 40), "blue")
                p.text("Changed", 12, top+36, "hint", "blue")
            p.text(label, 12, top+(16 if changed else 26))
            p.text(value, 344, top+(56 if stacked else 26), "data", "blue" if changed else "ink", "right")
    p.button("Review proposal", (0,ui.footer,200,40), "Review proposal", primary=True)
    p.button("Analyze again", (212,ui.footer,132,40), "Analyze again")
