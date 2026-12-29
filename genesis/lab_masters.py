"""Original Littoral masters from plate 11, in local coordinates about (0, 0).

Each path starts with a point. Subsequent tuples are lines (end), quadratics
(control, end) or cubics (two controls, end), with consecutive x/y pairs.
Only the renderer flattens them, after the final device transform is known.
"""
from dataclasses import dataclass, replace
from math import cos, radians, sin, sqrt, tau


@dataclass(frozen=True)
class Path:
    segments: tuple[tuple[float, ...], ...]
    fill: str | None
    stroke: str | None = None
    width: float = 0
    closed: bool = False


@dataclass(frozen=True)
class Circle:
    center: tuple[float, float]
    radius: float
    fill: str
    stroke: str | None = None
    width: float = 0


def _mirror(shapes):
    for shape in shapes:
        if isinstance(shape, Circle):
            x, y = shape.center
            yield replace(shape, center=(x, -y))
        else:
            yield replace(shape, segments=tuple(
                tuple(-n if i % 2 else n for i, n in enumerate(segment))
                for segment in shape.segments))


def _petal(angle):
    c, s = cos(angle), sin(angle)

    def rotate(segment):
        return tuple(v for x, y in zip(segment[::2], segment[1::2])
                     for v in (x * c - y * s, x * s + y * c))

    return replace(_PETAL, segments=tuple(map(rotate, _PETAL.segments)))


_PETAL = Path(((0, -5), (-13, -6, -11, -22, 1, -19), (-5, -18, -8, -11, 0, -5)), 'blue', closed=True)
MARK = tuple(_petal(i * tau / 8) for i in range(8)) + (
    Circle((0, 0), 3.5, 'rust'),
)

_GLIDE = (
    Path(((0, -2),
          (0, -3.7, 1.15, -6.2, 3.15, -5.6),
          (4.15, -5.25, 3.5, -4.45),
          (2.85, -3.65, 2.75, -2.85, 2.75, -1.2)),
         'prey', closed=True),
    Path(((-1.9, -2),
          (-2.85, -4.7, -4.9, -4.95, -5.2, -3.85),
          (-5.5, -2.95, -3.55, -1.15)),
         'prey', closed=True),
    Path(((1.55, -3.5), (1.8, -4.4, 2.8, -4.8)), None, 'jade', 0.58),
)

_REACH = (
    Path(((0.75, -2.45),
          (1.6, -4.75, 4, -5.9, 5.5, -4.4),
          (6.3, -3.5, 4.95, -3.25),
          (3.1, -2.8, 2.5, -1.35)),
         'prey', closed=True),
    Path(((-1.7, -2),
          (-1.4, -5.1, -3.95, -6.25, -4.45, -5.25),
          (-5.15, -4.45, -3.5, -1.55)),
         'prey', closed=True),
    Path(((2.25, -2.95), (2.95, -4.15, 4.15, -4.1)), None, 'jade', 0.58),
)

_SWEEP = (
    Path(((0.35, -2),
          (-1.75, -4.05, -1.15, -6.1, 0.35, -6.9),
          (1.5, -7.5, 1.7, -6),
          (2, -3.1, 3.1, -1.45)),
         'prey', closed=True),
    Path(((-2.6, -1),
          (-3, -3.4, -6.05, -4.45, -6.4, -3.12),
          (-6.8, -2.25, -3.85, -1.15)),
         'prey', closed=True),
    Path(((0.9, -3.55), (-0.1, -4.65, 0.45, -5.75)), None, 'jade', 0.58),
)

_BODY = (
    Path(((2, -1),
          (3.45, -1, 3.75, -2.15, 5.2, -1.9),
          (6.35, -1.75, 6.35, 0),
          (6.35, 1.75, 5.2, 1.9),
          (3.75, 2.15, 3.45, 1, 2, 1)),
         'prey', closed=True),
    Path(((-4.3, 0),
          (-4.3, -1.95, -2.2, -3.2, 0, -3.2),
          (3.55, -3.2, 3.55, 3.2, 0, 3.2),
          (-2.2, 3.2, -4.3, 1.95, -4.3, 0)),
         'jade', 'prey', 1.6, closed=True),
    Path(((-1, -1), (-1.1, -1.75, -1.5, -2.4)), None, 'prey', 0.22),
    Path(((0.45, -0.8), (0.85, -1.55, 1.55, -1.85)), None, 'prey', 0.22),
    Path(((-1, 1), (-1.1, 1.75, -1.5, 2.4)), None, 'prey', 0.22),
    Path(((0.45, 0.8), (0.85, 1.55, 1.55, 1.85)), None, 'prey', 0.22),
    Circle((-0.4, 0), 1.3, 'prey'),
    Path(((-1.22, 0), (-1, 1.12, -0.1, 0.75)), None, 'jade', 0.21),
    Circle((0, -0.4), 0.28, 'sheet'),
    Path(((-2.1, -1.15), (-3.6, 0, -2.1, 1.15)), None, 'sheet', 0.65),
    Circle((5, -0.8), 0.5, 'sheet'),
    Circle((5, 0.8), 0.5, 'sheet'),
)

# Front pair, rear pair, paddle cuts, then the identical body in all three poses.
PADDLERS = tuple(tuple(part for pair in zip(upper, _mirror(upper)) for part in pair) + _BODY
                 for upper in (_GLIDE, _REACH, _SWEEP))

HUNTER = (
    Path(((7, 0), (3, -5, -6, -6), (-3, 0), (-6, 6), (3, 5, 7, 0)), 'clay', 'rust', 1.65, closed=True),
    Path(((-2, -3), (3, 0), (-2, 3)), 'rust', closed=True),
    Circle((1.2, 0), 1, 'sheet'),
    Path(((-6, -6), (-8, -7)), None, 'rust', 1.35),
    Path(((-6, 6), (-8, 7)), None, 'rust', 1.35),
)

GRAIN_A = (
    Circle((0, 0), 2.3, 'grain', 'gold', 1),
)

GRAIN_B = (
    Path(((0, -3.6), (3.2, 0), (0, 3.6), (-3.2, 0)), 'grain', 'gold', 1.15, closed=True),
)

GRAIN_C = (
    Circle((0, 0), 3.5, 'grain', 'gold', 1.2),
    Circle((0, 0), 1.4, 'gold'),
)


def _rock_hatch():
    # Plate 01 supplies the inner rim and thirteen chords omitted from 11.
    c, s = cos(radians(-38)), sin(radians(-38))
    for i in range(-6, 7):
        y = 3.2 * i
        half = round(sqrt(20 ** 2 - y ** 2), 2)
        ends = tuple((x*c - y*s, x*s + y*c) for x in (-half, half))
        yield Path(ends, None, 'edge', 1.2)


ROCK = (Circle((0, 0), 24, 'wash', 'muted', 1.6),
        Circle((0, 0), 20.5, 'wash', 'edge', .8), *_rock_hatch())

_PADDLES = (
    Path(((3.7, -24.7),
          (8.2, -41.8, 12.8, -53.2, 23.8, -54.1),
          (32, -55.1, 35.7, -50.3, 31.1, -43.7),
          (25.6, -36.1, 25.6, -24.7, 24.7, -14.3)),
         'jade', 'prey', 1.8, closed=True),
    Path(((7.3, -26.6),
          (12.8, -42.8, 16.5, -52.3, 28.4, -50.3),
          (21, -45.6, 22.9, -32.3, 22, -21.8)),
         'deep', 'prey', 0.95, closed=True),
    Path(((10.1, -27.5), (19.2, -50.3, 28.4, -50.3)), None, 'prey', 0.75),
    Path(((12.8, -24.7), (24.7, -49.4, 28.4, -50.3)), None, 'prey', 0.75),
    Path(((15.6, -21.8), (23.8, -44.6, 28.4, -50.3)), None, 'prey', 0.75),
    Path(((22, -23.8), (26.5, -45.6, 31.1, -49.4)), None, 'prey', 0.75),
    Path(((11, -38.9), (13.7, -37)), None, 'prey', 0.75),
    Path(((11.9, -40.9), (14.6, -38.9)), None, 'prey', 0.75),
    Path(((12.8, -42.8), (15.6, -40.9)), None, 'prey', 0.75),
    Path(((13.7, -44.6), (16.5, -42.8)), None, 'prey', 0.75),
    Path(((15.1, -46.5), (17.4, -44.6)), None, 'prey', 0.75),
    Path(((16.5, -48.4), (18.8, -46.5)), None, 'prey', 0.75),
    Path(((18.3, -50.3), (20.1, -48.4)), None, 'prey', 0.75),
    Path(((20.6, -51.8), (22, -49.4)), None, 'prey', 0.75),
    Path(((22.9, -52.3), (23.8, -50.3)), None, 'prey', 0.75),
    Path(((25.6, -52.7), (26.1, -50.8)), None, 'prey', 0.75),
    Path(((-18, -19),
          (-29, -46, -48, -50, -52, -39),
          (-55, -29, -43, -23, -35, -11)),
         'jade', 'prey', 1.8, closed=True),
    Path(((-22, -21), (-37, -47, -49, -39), (-39, -37, -33, -16)), 'deep', 'prey', 0.95, closed=True),
    Path(((-27, -19), (-38, -39, -49, -39)), None, 'prey', 0.75),
    Path(((-30, -18), (-40, -37, -49, -39)), None, 'prey', 0.75),
    Path(((-35, -15), (-40, -30, -49, -36)), None, 'prey', 0.75),
    Path(((-44, -28), (-46, -32, -50, -33)), None, 'prey', 0.75),
    Path(((-30, -32), (-33, -31)), None, 'prey', 0.75),
    Path(((-32, -34.5), (-35, -33)), None, 'prey', 0.75),
    Path(((-34, -36.5), (-37, -35)), None, 'prey', 0.75),
    Path(((-36, -38), (-39, -36)), None, 'prey', 0.75),
    Path(((-39, -40), (-41, -38)), None, 'prey', 0.75),
    Path(((-42, -41), (-43, -39)), None, 'prey', 0.75),
    Path(((-45, -41.5), (-46, -39)), None, 'prey', 0.75),
)

_HEAD_AND_RIM = (
    Path(((18, -12),
          (33, -9, 37, -22, 52, -19),
          (63, -17.5, 63.5, 0),
          (63, 17.5, 52, 19),
          (37, 22, 33, 9, 18, 12)),
         'jade', 'prey', 1.8, closed=True),
    Path(((30, -11), (41, -1, 30, 11)), None, 'prey', 1.1),
    Path(((33, -12), (45, 0, 33, 12)), None, 'prey', 1.1),
    Path(((36, -13), (48, 0, 36, 13)), None, 'prey', 1.1),
    Path(((39, -14), (50, 0, 39, 14)), None, 'prey', 1.1),
    Path(((42, -15), (58, -18, 60, -3)), None, 'prey', 0.85),
    Path(((42, 15), (58, 18, 60, 3)), None, 'prey', 0.85),
    Path(((44, 0), (52, -4, 57, 0), (52, 4, 44, 0)), None, 'prey', 0.85, closed=True),
    Path(((34, -10),
          (43, -22, 54, -18),
          (60, -15, 59, -2, 50, -2),
          (42, -2, 34, -10)),
         'prey', closed=True),
    Path(((34, 10), (43, 22, 54, 18), (60, 15, 59, 2, 50, 2), (42, 2, 34, 10)), 'prey', closed=True),
    Path(((39, -10), (48, -23, 56, -13)), None, 'jade', 0.7),
    Path(((39, 10), (48, 23, 56, 13)), None, 'jade', 0.7),
    Path(((40, -9), (42, -6, 45, -5)), None, 'jade', 0.7),
    Path(((40, 9), (42, 6, 45, 5)), None, 'jade', 0.7),
    Circle((49, -10), 5.6, 'sheet'),
    Circle((49, 10), 5.6, 'sheet'),
    Circle((50.4, -9.7), 3.3, 'prey'),
    Circle((50.4, 9.7), 3.3, 'prey'),
    Circle((59, -1.8), 0.85, 'prey'),
    Circle((59, 1.8), 0.85, 'prey'),
    Circle((51, 0), 1, 'prey'),
    Circle((51.5, -11), 1.1, 'sheet'),
    Circle((51.5, 8.4), 1.1, 'sheet'),
    Path(((-48, 0),
          (-48, -20, -24, -36, -1, -36),
          (19, -36, 32, -23, 32, 0),
          (32, 23, 19, 36, -1, 36),
          (-24, 36, -48, 20, -48, 0)),
         'deep', 'prey', 1.9, closed=True),
    Path(((-45.8, 0),
          (-45.8, -19, -23, -34.2, -1.15, -34.2),
          (17.85, -34.2, 30.2, -21.85, 30.2, 0),
          (30.2, 21.85, 17.85, 34.2, -1.15, 34.2),
          (-23, 34.2, -45.8, 19, -45.8, 0)),
         None, 'prey', 0.8, closed=True),
    Path(((-45.8, -1.2), (-44.1, -1.7, -41.8, -1.4)), None, 'prey', 0.68),
    Path(((-45.8, 1.2), (-44.1, 1.7, -41.8, 1.4)), None, 'prey', 0.68),
    Path(((-45.1, -5.8), (-43.3, -6.1, -41.1, -5.6)), None, 'prey', 0.68),
    Path(((-45.1, 5.8), (-43.3, 6.1, -41.1, 5.6)), None, 'prey', 0.68),
    Path(((-44.4, -8), (-42.7, -8.2, -40.5, -7.6)), None, 'prey', 0.68),
    Path(((-44.4, 8), (-42.7, 8.2, -40.5, 7.6)), None, 'prey', 0.68),
    Path(((-42.5, -12.3), (-40.7, -12.3, -38.7, -11.5)), None, 'prey', 0.68),
    Path(((-42.5, 12.3), (-40.7, 12.3, -38.7, 11.5)), None, 'prey', 0.68),
    Path(((-41.3, -14.4), (-39.5, -14.3, -37.5, -13.3)), None, 'prey', 0.68),
    Path(((-41.3, 14.4), (-39.5, 14.3, -37.5, 13.3)), None, 'prey', 0.68),
    Path(((-38.3, -18.3), (-36.6, -18, -34.8, -16.8)), None, 'prey', 0.68),
    Path(((-38.3, 18.3), (-36.6, 18, -34.8, 16.8)), None, 'prey', 0.68),
    Path(((-36.6, -20.1), (-34.9, -19.7, -33.2, -18.4)), None, 'prey', 0.68),
    Path(((-36.6, 20.1), (-34.9, 19.7, -33.2, 18.4)), None, 'prey', 0.68),
    Path(((-32.7, -23.4), (-31.1, -22.9, -29.7, -21.5)), None, 'prey', 0.68),
    Path(((-32.7, 23.4), (-31.1, 22.9, -29.7, 21.5)), None, 'prey', 0.68),
    Path(((-30.6, -25), (-29.1, -24.4, -27.7, -22.8)), None, 'prey', 0.68),
    Path(((-30.6, 25), (-29.1, 24.4, -27.7, 22.8)), None, 'prey', 0.68),
    Path(((-26.1, -27.8), (-24.7, -27, -23.6, -25.3)), None, 'prey', 0.68),
    Path(((-26.1, 27.8), (-24.7, 27, -23.6, 25.3)), None, 'prey', 0.68),
    Path(((-23.7, -29), (-22.3, -28.1, -21.4, -26.4)), None, 'prey', 0.68),
    Path(((-23.7, 29), (-22.3, 28.1, -21.4, 26.4)), None, 'prey', 0.68),
    Path(((-18.6, -31.1), (-17.5, -30.1, -16.8, -28.3)), None, 'prey', 0.68),
    Path(((-18.6, 31.1), (-17.5, 30.1, -16.8, 28.3)), None, 'prey', 0.68),
    Path(((-16, -31.9), (-15, -30.9, -14.5, -29)), None, 'prey', 0.68),
    Path(((-16, 31.9), (-15, 30.9, -14.5, 29)), None, 'prey', 0.68),
    Path(((-10.7, -33.3), (-9.8, -32.1, -9.6, -30.2)), None, 'prey', 0.68),
    Path(((-10.7, 33.3), (-9.8, 32.1, -9.6, 30.2)), None, 'prey', 0.68),
    Path(((-8, -33.7), (-7.2, -32.5, -7.2, -30.6)), None, 'prey', 0.68),
    Path(((-8, 33.7), (-7.2, 32.5, -7.2, 30.6)), None, 'prey', 0.68),
    Path(((-2.5, -34.2), (-1.9, -32.9, -2.2, -31)), None, 'prey', 0.68),
    Path(((-2.5, 34.2), (-1.9, 32.9, -2.2, 31)), None, 'prey', 0.68),
    Path(((0.2, -34.2), (-0.5, -32.9, -0.6, -31)), None, 'prey', 0.68),
    Path(((0.2, 34.2), (-0.5, 32.9, -0.6, 31)), None, 'prey', 0.68),
    Path(((5.3, -33.7), (4.5, -32.4, 4.1, -30.5)), None, 'prey', 0.68),
    Path(((5.3, 33.7), (4.5, 32.4, 4.1, 30.5)), None, 'prey', 0.68),
    Path(((7.8, -33.2), (6.8, -32, 6.3, -30.1)), None, 'prey', 0.68),
    Path(((7.8, 33.2), (6.8, 32, 6.3, 30.1)), None, 'prey', 0.68),
    Path(((12.3, -31.7), (11.2, -30.7, 10.5, -28.8)), None, 'prey', 0.68),
    Path(((12.3, 31.7), (11.2, 30.7, 10.5, 28.8)), None, 'prey', 0.68),
    Path(((14.4, -30.7), (13.3, -29.7, 12.4, -28)), None, 'prey', 0.68),
    Path(((14.4, 30.7), (13.3, 29.7, 12.4, 28)), None, 'prey', 0.68),
    Path(((18.3, -28.3), (17, -27.5, 15.9, -25.8)), None, 'prey', 0.68),
    Path(((18.3, 28.3), (17, 27.5, 15.9, 25.8)), None, 'prey', 0.68),
    Path(((20, -26.9), (18.7, -26.1, 17.5, -24.5)), None, 'prey', 0.68),
    Path(((20, 26.9), (18.7, 26.1, 17.5, 24.5)), None, 'prey', 0.68),
    Path(((23.1, -23.6), (21.8, -23, 20.4, -21.6)), None, 'prey', 0.68),
    Path(((23.1, 23.6), (21.8, 23, 20.4, 21.6)), None, 'prey', 0.68),
    Path(((24.5, -21.7), (23.1, -21.2, 21.6, -19.9)), None, 'prey', 0.68),
    Path(((24.5, 21.7), (23.1, 21.2, 21.6, 19.9)), None, 'prey', 0.68),
    Path(((26.8, -17.5), (25.4, -17.2, 23.8, -16.1)), None, 'prey', 0.68),
    Path(((26.8, 17.5), (25.4, 17.2, 23.8, 16.1)), None, 'prey', 0.68),
    Path(((27.8, -15.2), (26.3, -15, 24.6, -14.1)), None, 'prey', 0.68),
    Path(((27.8, 15.2), (26.3, 15, 24.6, 14.1)), None, 'prey', 0.68),
    Path(((29.2, -10.1), (27.8, -10.3, 26, -9.5)), None, 'prey', 0.68),
    Path(((29.2, 10.1), (27.8, 10.3, 26, 9.5)), None, 'prey', 0.68),
    Path(((29.7, -7.4), (28.3, -7.7, 26.4, -7.1)), None, 'prey', 0.68),
    Path(((29.7, 7.4), (28.3, 7.7, 26.4, 7.1)), None, 'prey', 0.68),
    Path(((30.2, -1.5), (28.8, -2.1, 26.9, -1.8)), None, 'prey', 0.68),
    Path(((30.2, 1.5), (28.8, 2.1, 26.9, 1.8)), None, 'prey', 0.68),
    Circle((-43.1, -3.3), 0.83, 'prey'),
    Circle((-43.1, 3.3), 0.83, 'prey'),
    Circle((-41.3, -9.6), 0.83, 'prey'),
    Circle((-41.3, 9.6), 0.83, 'prey'),
    Circle((-37.8, -15.4), 0.83, 'prey'),
    Circle((-37.8, 15.4), 0.83, 'prey'),
    Circle((-32.9, -20.5), 0.83, 'prey'),
    Circle((-32.9, 20.5), 0.83, 'prey'),
    Circle((-27, -24.9), 0.83, 'prey'),
    Circle((-27, 24.9), 0.83, 'prey'),
    Circle((-20.2, -28.4), 0.83, 'prey'),
    Circle((-20.2, 28.4), 0.83, 'prey'),
    Circle((-12.8, -30.8), 0.83, 'prey'),
    Circle((-12.8, 30.8), 0.83, 'prey'),
    Circle((-5.2, -32.1), 0.83, 'prey'),
    Circle((-5.2, 32.1), 0.83, 'prey'),
    Circle((2.4, -32), 0.83, 'prey'),
    Circle((2.4, 32), 0.83, 'prey'),
    Circle((9.3, -30.6), 0.83, 'prey'),
    Circle((9.3, 30.6), 0.83, 'prey'),
    Circle((15.2, -27.9), 0.83, 'prey'),
    Circle((15.2, 27.9), 0.83, 'prey'),
    Circle((20.2, -23.8), 0.83, 'prey'),
    Circle((20.2, 23.8), 0.83, 'prey'),
    Circle((24, -18.5), 0.83, 'prey'),
    Circle((24, 18.5), 0.83, 'prey'),
    Circle((26.7, -12), 0.83, 'prey'),
    Circle((26.7, 12), 0.83, 'prey'),
    Circle((28, -4.3), 0.83, 'prey'),
    Circle((28, 4.3), 0.83, 'prey'),
    Path(((-40.96, 0),
          (-40.96, -16.8, -20.8, -30.24, -1.48, -30.24),
          (15.32, -30.24, 26.24, -19.32, 26.24, 0),
          (26.24, 19.32, 15.32, 30.24, -1.48, 30.24),
          (-20.8, 30.24, -40.96, 16.8, -40.96, 0)),
         'jade', 'prey', 1.2, closed=True),
    Path(((-36, 0),
          (-36, -9, -27, -19, -15, -23),
          (-4, -28, 8, -24),
          (17, -21, 23, -12, 23, 0),
          (23, 12, 17, 21, 8, 24),
          (-4, 28, -15, 23),
          (-27, 19, -36, 9, -36, 0)),
         None, 'prey', 0.95, closed=True),
)

_RIBS = (
    Path(((-17, -7), (-19, -14, -21, -16, -25, -17), (-18, -16, -14, -10)), 'deep', 'prey', 0.92),
    Path(((-6, -15), (-4, -18, -5, -23, -6, -25), (-3, -23, -3, -15)), 'deep', 'prey', 0.92),
    Path(((7, -9), (10, -13, 15, -15, 17.5, -15), (11, -11, 9, -7)), 'deep', 'prey', 0.92),
    Path(((-11, -11), (-12, -17, -18, -20)), None, 'prey', 0.78),
    Path(((-9, -13), (-10, -18, -13, -22)), None, 'prey', 0.78),
    Path(((-7, -16), (-9, -23)), None, 'prey', 0.78),
    Path(((-1, -14), (0, -20, 4, -24)), None, 'prey', 0.78),
    Path(((2, -13), (5, -20, 10, -22)), None, 'prey', 0.78),
    Path(((5, -11), (9, -18, 14, -19)), None, 'prey', 0.78),
    Path(((-31, 0),
          (-31, -7, -25, -12),
          (-24, -13, -22.5, -12),
          (-26, -6, -26, 0)),
         'sheet', 'prey', 0.72),
    Path(((-33, 0), (-33, -8, -26, -15)), None, 'prey', 0.72),
    Path(((-23.5, 0), (-23.5, -4, -22, -8)), None, 'prey', 0.72),
    Path(((-20, -6), (-22, -11)), None, 'prey', 0.72),
    Path(((-21, -3), (-23, -4)), None, 'prey', 0.72),
    Path(((-22, -1), (-23.5, -1)), None, 'prey', 0.72),
    Path(((10, -6), (16, -10, 20, -11)), None, 'prey', 0.72),
    Path(((11, -3), (17, -4, 22, -7)), None, 'prey', 0.72),
    Path(((11, 0), (23, 0)), None, 'prey', 0.72),
    Circle((-32, -8.5), 0.8, 'prey'),
    Circle((-28, -5.8), 0.68, 'prey'),
    Circle((-17.5, -17), 0.95, 'prey'),
    Circle((-11, -22.6), 0.7, 'prey'),
    Circle((2.7, -19.5), 1, 'prey'),
    Circle((7.2, -18.8), 0.74, 'prey'),
    Circle((12.5, -16.9), 0.88, 'prey'),
    Circle((18, -7), 1.1, 'prey'),
    Circle((20, -2.6), 0.75, 'prey'),
)

_NUCLEUS = (
    Circle((-4, 0), 16, 'deep', 'prey', 1.5),
    Circle((-4, 0), 13, 'prey', 'prey', 0.8),
    Path(((-12, -3), (-10, -10, -3, -9)), None, 'jade', 0.9),
    Path(((-13, 0), (-11, 9, -4, 9), (4, 9, 5, 2)), None, 'jade', 0.9),
    Circle((-4, 0), 6.75, 'jade'),
    Circle((-4, 0), 4.75, 'prey'),
    Circle((-1, -3), 2.1, 'sheet'),
    Circle((-7.5, 2.5), 0.8, 'sheet'),
)

ENGRAVING = (*_PADDLES, *_mirror(_PADDLES), *_HEAD_AND_RIM, *_RIBS, *_mirror(_RIBS), *_NUCLEUS)

# Plate 05. The fine hatching and stipple repeat on the opposite wing.
_WING = (
    *(Path(((x, y), (u, v)), None, "rust", .85) for x, y, u, v in (
        (-62,56,-45.5,42), (-55.5,55.48,-40.63,41.61), (-49,54.72,-35.75,41.04),
        (-42.5,53.72,-30.88,40.29), (-36,52.48,-26,39.36), (-29.5,51,-21.13,38.25),
        (-23,49.28,-16.25,36.96), (-16.5,47.32,-11.38,35.49), (-10,45.12,-6.5,33.84),
        (-3.5,42.68,-1.63,32.01), (3,40,3.25,30), (9.5,37.08,8.13,27.81),
        (16,33.92,13,25.44), (22.5,30.52,17.88,22.89), (29,26.88,22.75,20.16),
        (35.5,23,27.63,17.25), (42,18.88,32.5,14.16), (48.5,14.52,37.38,10.89),
        (55,9.92,42.25,7.44), (61.5,5.08,47.13,3.81), (68,0,52,0))),
    Path(((-61,55), (-9,1,38,6)), None, "rust", 1.4),
    Path(((-53,51), (-15,3,31,3)), None, "rust", 1.4),
    Path(((-72,62), (-85,74,-90,67)), None, "rust", 1.4),
    *(Circle((-26+10*i, y), 1.75, "rust")
      for i, y in enumerate((31, 25.16, 20.22, 16.18, 13.04, 10.8, 9.45))),
)
PREDATOR_DETAIL = (
    Path(((82,0), (49,-55,-75,-65), (-39,0), (-75,65), (49,55,82,0)), "alert", "rust", 3, True),
    Path(((68,0), (39,-46,-62,-56), (-31,0), (-62,56), (39,46,68,0)), "clay", "rust", 1.5, True),
    *_WING, *_mirror(_WING),
    Path(((-18,-22), (37,0), (-18,22)), "rust", closed=True),
    Circle((17,0), 12, "sheet", "rust", 2),
    Circle((18,0), 7, "rust"),
    Circle((21,3), 2, "sheet"),
    Circle((-7,-4), 4, "clay"),
    Circle((-3,5), 1.8, "sheet"),
)

MASTERS = {
    "predator-detail": PREDATOR_DETAIL,
    "genesis-mark": MARK,
    "paddler": PADDLERS[0],
    "paddler-reach": PADDLERS[1],
    "paddler-sweep": PADDLERS[2],
    "hunter": HUNTER,
    "grain-a": GRAIN_A,
    "grain-b": GRAIN_B,
    "grain-c": GRAIN_C,
    "rock": ROCK,
    "engraving": ENGRAVING,
}
