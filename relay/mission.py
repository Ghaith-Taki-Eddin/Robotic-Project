"""Ordered hand-off. The carrier never receives an instruction to cross with cargo."""
from .layout import (AISLE, DECK, DOCK_Y, HOME, LANE, OFF, PORT, SOURCES,
                     TILES, schedule, validate)


def carrier(r):
    panel = ''.join(r.sample(x, y) for x, y in TILES)
    r.log('PANEL ' + validate(panel))
    inventory = {}
    r.move(-AISLE, LANE)
    for x, y in SOURCES:
        r.move(-AISLE, y)
        color = r.sample(x, y)
        if color in inventory:
            raise ValueError(f'Duplicate cube {color}')
        inventory[color] = x, y
        r.move(-AISLE, y)
    orders = schedule(panel, inventory)
    r.log('PLAN ' + ' '.join(o.cube+'->'+o.zone for o in orders))
    r.panel_done()
    r.wait('READY', 0)
    for n in (1, 2):
        pair = orders[2*n-2:2*n]
        for i, order in enumerate(pair):
            x, y = order.source
            r.move(-AISLE, y)
            r.move(x-OFF[i], y)
            r.pick([i], 0)
            r.log(f'PICK {order.cube} pad {i}')
            r.move(-AISLE, y)
        # Approach the platform only from the clear south corridor.
        r.move(-AISLE, LANE)
        r.move(-PORT, LANE)
        r.move(-PORT, DOCK_Y)
        r.release([0,1], DECK)
        r.move(-PORT, LANE)
        r.send('INBOUND', n)
        r.move(PORT, LANE)
        r.wait('OUTBOUND', n)
        r.move(PORT, DOCK_Y)
        r.pick([0,1], DECK)
        r.move(PORT, LANE)
        r.send('COLLECTED', n)
        r.move(AISLE, LANE)
        for i, order in enumerate(pair):
            x, y = order.target
            r.move(AISLE, y)
            r.move(x-OFF[i], y)
            r.release([i], 0)
            r.log(f'DROP {order.cube} -> {order.zone}')
            r.move(AISLE, y)
        r.move(AISLE, LANE)
        r.move(*HOME)
    r.wait('FINISHED', 2)
    r.verify(orders)
    r.log('DONE 4/4 | two paired transfers | returned empty')


def shuttle(r):
    r.send('READY', 0)
    for n in (1, 2):
        r.wait('INBOUND', n)
        r.move(-PORT, DOCK_Y)
        r.pick([0,1], DECK)
        r.move(PORT, DOCK_Y)
        r.release([0,1], DECK)
        r.move(0, DOCK_Y)
        r.send('OUTBOUND', n)
        r.wait('COLLECTED', n)
    r.send('FINISHED', 2)
    r.log('DONE | both pairs transferred')
