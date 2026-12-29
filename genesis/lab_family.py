"""Session-local ancestry from completed observations only."""
from collections import defaultdict
from dataclasses import dataclass
from functools import cached_property

from .neural import Genome


TRAITS = (("Speed", "speed", " u/s", 2), ("Sense", "sense", " u", 2),
          ("Radius", "size", " u", 2), ("Half-angle", "fov", " rad", 2),
          ("Longevity", "longevity", "×", 3))


@dataclass
class Relative:
    id: int
    predator: bool
    generation: int
    parent: int
    seen: int
    genome: Genome
    lost: int | None = None
    event: int | None = None
    cause: str | None = None

    @property
    def species(self):
        return "Predator" if self.predator else "Prey"

    @property
    def alive(self):
        return self.lost is None

    @cached_property
    def fingerprint(self):
        return self.genome.fingerprint


class FamilyIndex:
    def __init__(self, limit=4096):
        self.limit = limit
        self.records = {}
        self.links = defaultdict(set)
        self.living = set()
        self.evictions = 0
        self.tick = None

    @classmethod
    def seed(cls, frame):
        family = cls()
        family.observe(frame)
        return family

    def observe(self, frame):
        living = set(frame.cells)
        losses = self.living - living
        if losses:
            events = {i: (t, cause) for t, i, cause in frame.events
                      if self.tick <= t < frame.tick}
            for i in losses:
                record = self.records[i]
                record.lost = frame.tick
                record.event, record.cause = events.get(i, (None, None))

        new = living - self.living
        for i in sorted(new):
            c = frame.cells[i]
            parent = c.parent if frame.tick else 0
            self.records[i] = Relative(i, c.predator, c.generation, parent, frame.tick, c.genome)
            if parent:
                self.links[parent].add(i)
        self.living = living
        self.tick = frame.tick
        self.prune()
        return new, losses

    def prune(self):
        excess = len(self.records) - self.limit
        if excess <= 0:
            return
        dead = sorted((r.lost, r.id) for r in self.records.values() if not r.alive)
        for _, i in dead[:excess]:
            record = self.records.pop(i)
            self.links.pop(i, None)
            siblings = self.links.get(record.parent)
            if siblings:
                siblings.discard(i)
                if not siblings:
                    del self.links[record.parent]
            self.evictions += 1

    def ancestry(self, subject):
        """Include the subject and the ID at a gap, without inventing a record."""
        path = []
        seen = set()
        while subject and subject not in seen:
            seen.add(subject)
            path.append(subject)
            record = self.records.get(subject)
            if record is None:
                break
            subject = record.parent
        return path[::-1]

    def children(self, subject):
        return sorted(self.links.get(subject, ()))

    def deltas(self, subject):
        record = self.records[subject]
        parent = self.records.get(record.parent)
        return tuple(getattr(record.genome, key) - getattr(parent.genome, key)
                     if parent else None for _, key, _, _ in TRAITS)
