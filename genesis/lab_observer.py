"""Read the neural lab at a completed tick. No display, simulation or worker ownership."""
from dataclasses import dataclass
from typing import NamedTuple

from .lab_family import FamilyIndex
from .neural import Genome, Recipe


def clock(tick, full=False):
    minutes, cs = divmod(tick * 5, 6000)
    hours, minutes = divmod(minutes, 60)
    days, hours = divmod(hours, 24)
    prefix = f"{days}d {hours:02}:" if days else f"{hours}:" if hours else ""
    suffix = f".{cs % 100:02}" if full or not days else ""
    return f"{prefix}{minutes:02}:{cs // 100:02}{suffix}"


def number(value, places=0, *, signed=False):
    if value is None:
        return "—"
    # z suppresses negative zero *after* Python fixed-point rounding.
    return format(value, f"{'+' if signed else ''}z,.{places}f").replace("-", "−")


def metric(row, name):
    if row is None or (name == "mean_grouping" and not row["prey"]):
        return "—"
    if not (row["prey"] or row["predators"]) and name != "distinct_brains":
        return "—"
    places = 3 if name == "mean_longevity" else 2 if name.startswith("mean_") else 0
    return number(row[name], places)


class Reading(NamedTuple):
    id: int
    x: float
    y: float
    heading: float
    predator: bool
    genome: Genome
    generation: int
    parent: int
    age: float
    energy: float
    meals: int
    memory: float
    cooldown: float
    previous_speed: float
    hidden: tuple
    output: tuple


def _copy(row):
    return dict(row, death_causes=dict(row["death_causes"]))


@dataclass(frozen=True)
class Frame:
    recipe: Recipe
    tick: int
    cells: dict[int, Reading]
    food: tuple
    obstacles: tuple
    samples: tuple
    events: tuple
    metrics: dict

    @classmethod
    def read(cls, world, previous=None):
        tick = world.tick
        if previous and previous.samples and previous.samples[-1]["tick"] == world.samples[-1]["tick"]:
            samples = previous.samples
        else:
            # Both the plot and the rates window fit in the last 121 rows.
            samples = tuple(_copy(row) for row in world.samples[-121:])
        metrics = samples[-1] if samples and samples[-1]["tick"] == tick else _copy(world.metrics())
        cells = {i: Reading(c.id, c.x, c.y, c.heading, c.predator, c.genome, c.generation,
                            c.parent, c.age, c.energy, c.meals, c.memory, c.cooldown,
                            c.previous_speed, c.hidden, c.output) for i, c in world.cells.items()}
        food = tuple((f.id, f.x, f.y, f.kind) for f in sorted(world.food.values(), key=lambda f: f.id))
        return cls(world.recipe, tick, cells, food, tuple(world.obstacles), samples,
                   tuple(world.events), metrics)


class RunView:
    """Attach at tick 0 and call on_step after each step, including catch-up steps."""
    @classmethod
    def capture(cls, world):
        run = cls()
        run.frame = Frame.read(world)
        run.founders = (_copy(world.samples[0]) if world.samples and world.samples[0]["tick"] == 0
                        else None)
        run.family = FamilyIndex.seed(run.frame)
        run.selected = run.last = run.subject = None
        return run

    def at_tick(self, tick):
        if tick == self.frame.tick:
            return self.frame.metrics
        if tick == 0:
            return self.founders
        return next((r for r in self.frame.samples if r["tick"] == tick), None)

    def select(self, cell_id):
        if cell_id is not None and cell_id not in self.frame.cells:
            return False
        self.selected = cell_id
        self.subject = self.family.records.get(cell_id)
        self.last = self.frame.cells.get(cell_id)
        return True

    def on_step(self, world):
        if world.recipe != self.frame.recipe or world.tick < self.frame.tick:
            raise ValueError("Capture a new run on replacement")
        if world.tick == self.frame.tick:
            return set(), set()
        frame = Frame.read(world, self.frame)
        changes = self.family.observe(frame)
        self.frame = frame
        if self.selected in frame.cells:
            self.last = frame.cells[self.selected]
        return changes
