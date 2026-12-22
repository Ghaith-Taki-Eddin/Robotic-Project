"""Optional camera capture and independent final position check; no scene edits."""
from pathlib import Path
from math import dist
import csv
from .layout import EDGE


class Observer:
    def __init__(self, robot):
        self.robot = robot
        self.out = Path(__file__).resolve().parents[1]/'observation'
        self.out.mkdir(exist_ok=True)
        self.frame = 0
        self.enabled = (self.out/'capture.txt').exists()
        self.cubes = {c: robot.getFromDef('CUBE_'+c) for c in 'YRGB'}
        self.file = (self.out/'positions.csv').open('w',newline='')
        self.csv = csv.writer(self.file)
        self.csv.writerow(['time','x','y','pads']+[c+'_'+k for c in self.cubes for k in 'xyz'])

    def record(self, t, x, y, holding):
        values = [round(v,5) for c in self.cubes.values() for v in c.getPosition()]
        self.csv.writerow([round(t,4),round(x,4),round(y,4),len(holding)]+values)
        if self.frame == 2:
            self.robot.exportImage(str(self.out/'arena.png'),100)
        if self.enabled:
            self.robot.exportImage(str(self.out/f'frame{self.frame:05d}.jpg'),93)
        self.frame += 1

    def verify(self, orders, log):
        self.file.flush()
        for order in orders:
            pos = self.cubes[order.cube].getPosition()
            error = dist(pos, (*order.target, EDGE/2))
            log(f'CHECK {order.cube} -> {order.zone} actual={tuple(round(p,4) for p in pos)} error={error:.4f} m')
            if error > .045:
                raise RuntimeError('Cube outside placement tolerance')
