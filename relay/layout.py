"""Coordinates are in metres, ENU. A pose is the midpoint between suction pads."""
from collections import Counter
from typing import NamedTuple

COLORS = "YRGB"
PIGMENT = {
    "Y": (1.0, .76, .006), "R": (.94, .012, .012),
    "G": (.007, .66, .065), "B": (.012, .11, .96),
}
DEFAULT = "YGRBBGYR"
TILES = tuple((round(-2.975 + i*.27, 4), -1.46) for i in range(8))
ROWS = (1.72, .98, .24, -.50)
SOURCES = tuple((-2.37, y) for y in ROWS)
TARGETS = dict(zip("BRYG", ROWS))
OFF = (-.125, .125)
EDGE = .14
DECK = .16
PORT = .58
DOCK_Y = -.82
AISLE = 1.46
LANE = -1.52
HOME = (-1.46, LANE)
HIGH = .52
WIDTH = .48
DECK_SIDE = 2.
ZONE_X = 2.38
STEP = 16


class Order(NamedTuple):
    cube: str
    zone: str
    source: tuple
    target: tuple


def validate(code):
    if len(code) != 8 or set(code[:4]) != set(COLORS) or set(code[4:]) - set(COLORS):
        raise ValueError(f'Invalid panel {code!r}. First row of four must contain Y,R,G,B once each.')
    return code


def schedule(code, inventory):
    code = validate(code)
    if set(inventory) != set(COLORS):
        raise ValueError(f'Invalid inventory: {inventory}')
    count, seen = Counter(code[4:]), Counter()
    orders = []
    for cube, zone in zip(code[:4], code[4:]):
        x = ZONE_X + .205 * (seen[zone] - (count[zone]-1)/2)
        orders.append(Order(cube, zone, inventory[cube], (x, TARGETS[zone])))
        seen[zone] += 1
    return orders


def classify(rgb):
    """Classify a small median RGB sample. Reject grey, black and doubtful colours."""
    r, g, b = rgb
    hi, lo = max(rgb), min(rgb)
    if hi < 38 or hi - lo < .29*hi:
        raise ValueError(f'Low contrast sample: {rgb}')
    if min(r, g) >= .64*hi and b < .54*hi:
        return 'Y'
    if r > 1.38*max(g, b):
        return 'R'
    if g > 1.28*max(r, b):
        return 'G'
    if b > 1.28*max(r, g):
        return 'B'
    raise ValueError(f'Uncertain sample: {rgb}')
