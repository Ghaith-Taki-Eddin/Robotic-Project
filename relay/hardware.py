"""Only the optional observer uses Supervisor. Motion uses feedback and vacuum."""
import traceback
from pathlib import Path
from statistics import median
from .layout import DECK, DOCK_Y, EDGE, HIGH, STEP, WIDTH, classify
from .transport import Radio, TopicLink
from .mission import carrier, shuttle


class Rig:
    def __init__(self, robot, role, backend, observer=None):
        self.sim, self.role, self.observer = robot, role, observer
        self.first = role == 'carrier'
        self.holding = set()
        self.step = int(robot.getBasicTimeStep())
        if self.step != STEP:
            raise ValueError('Unexpected basicTimeStep')
        self.ticks = 0
        self.motor, self.encoder = {}, {}
        self.logfile = (Path(__file__).resolve().parents[1]/(role+'.log')).open('w',encoding='utf-8')
        for name in (['x','y'] if self.first else ['x']) + ['z0','z1']:
            self.motor[name] = robot.getDevice(name)
            self.encoder[name] = robot.getDevice(name+'_sense')
            self.encoder[name].enable(self.step)
        self.pads = [robot.getDevice(f'pad{i}') for i in range(2)]
        for pad in self.pads:
            pad.enablePresence(self.step)
            pad.turnOff()
        if self.first:
            self.eye = robot.getDevice('eye')
            self.eye.enable(self.step * 3)
        self.log('MODE '+backend)
        if backend == 'ros2':
            self.link = TopicLink(role)
        elif backend == 'radio':
            self.link = Radio(robot, self.step)
        else:
            raise ValueError('Expected ros2 or radio')
        self.advance(12)

    def log(self, message):
        line = f'[{self.sim.getTime():6.2f}] {self.role} | {message}'
        print(line,flush=True)
        print(line,file=self.logfile,flush=True)

    def pos(self, key):
        return self.encoder[key].getValue()

    def advance(self, steps=1):
        for _ in range(steps):
            if self.sim.step(self.step) == -1:
                raise SystemExit
            self.ticks += 1
            if self.ticks < 2:
                continue
            x = self.pos('x')
            if self.first and self.holding and abs(x) <= WIDTH/2:
                raise RuntimeError('Payload approached the divider')
            if any(not self.pads[i].getPresence() for i in self.holding):
                raise RuntimeError('Vacuum seal lost')
            if self.observer and self.ticks % 6 == 0:
                self.observer.record(self.sim.getTime(),x,self.pos('y'),self.holding)

    def drive(self, targets, speed, timeout=9):
        for k, v in targets.items():
            self.motor[k].setVelocity(speed)
            self.motor[k].setPosition(v)
        stable = 0
        for _ in range(round(1000*timeout/self.step)):
            self.advance()
            if all(abs(self.pos(k)-v) <= .0015 for k,v in targets.items()):
                stable += 1
                if stable == 4:
                    return
            else:
                stable = 0
        raise RuntimeError(f'Motion timeout at {[(k,self.pos(k),v) for k,v in targets.items()]}')

    def move(self, x, y):
        if self.first:
            if self.holding and (x*self.pos('x') <= 0 or abs(x) <= WIDTH/2):
                raise RuntimeError('Carrier must be empty to cross')
            if min(x,self.pos('x')) < 0 < max(x,self.pos('x')) and max(y,self.pos('y')) > -1.30:
                raise RuntimeError('Crossing outside the corridor')
            goals = {'x':x, 'y':y}
        else:
            if y != DOCK_Y or abs(x) > .61:
                raise RuntimeError('Shuttle out of platform bounds')
            goals = {'x':x}
        self.drive(goals,.85 if self.holding else 1.05)

    def sample(self,x,y):
        self.move(x,y)
        width = self.eye.getWidth()
        height = self.eye.getHeight()
        rgb_samples = []
        for _ in range(3):
            self.advance(3)
            frame = self.eye.getImage()
            if not frame:
                raise RuntimeError('No camera image. Enable rendering in Webots.')
            indices = [4*(j*width+i) for j in range(height//2-3, height//2+4)
                       for i in range(width//2-3, width//2+4)]
            rgb_samples.append(tuple(median(frame[p+c] for p in indices) for c in (2,1,0)))
        sample = tuple(median(v) for v in zip(*rgb_samples))
        result = classify(sample)
        self.log(f'CAM {x:.3f},{y:.2f} {sample} = {result}')
        return result

    def panel_done(self):
        self.eye.disable()

    def heights(self, slots, level):
        return {f'z{i}':level for i in slots}

    def surface(self, floor):
        return floor + EDGE - (0 if self.first else DECK)

    def pick(self, slots, floor):
        if self.holding.intersection(slots):
            raise RuntimeError('Pad already in use')
        top = self.surface(floor)
        self.drive(self.heights(slots,top+.025), .48)
        for i in slots:
            self.pads[i].turnOn()
            motor = self.motor[f'z{i}']
            motor.setVelocity(.055)
            motor.setPosition(top-.006)
        for _ in range(85):
            self.advance()
            if all(self.pads[i].getPresence() for i in slots):
                break
        else:
            raise RuntimeError(f'No contact at {self.pos("x"):.3f} pad(s) {slots}')
        self.holding.update(slots)
        self.drive(self.heights(slots,HIGH), .42)
        self.log(f'LIFT pads={slots} surface={floor:.2f}')

    def release(self, slots, floor):
        if not set(slots).issubset(self.holding):
            raise RuntimeError('Tried to release an empty pad')
        self.drive(self.heights(slots,self.surface(floor)+.009),.39)
        self.holding.difference_update(slots)
        for i in slots:
            self.pads[i].turnOff()
        self.advance(18)
        if any(self.pads[i].getPresence() for i in slots):
            raise RuntimeError('Pad failed to detach')
        self.drive(self.heights(slots,HIGH),.5)
        self.log(f'RELEASE pads={slots} surface={floor:.2f}')

    def send(self, event, batch):
        self.log(f'TX {event} {batch}')
        self.link.send(f'{event} {batch}')

    def wait(self, event, batch):
        expected = f'{event} {batch}'
        for _ in range(15000):
            line = self.link.poll()
            if line is not None:
                if line != expected:
                    raise RuntimeError(f'Expected {expected}, received {line}')
                self.log('RX '+line)
                return
            self.advance()
        raise TimeoutError('No peer response: '+expected)

    def verify(self, orders):
        if self.holding:
            raise RuntimeError('Still loaded at end')
        if self.observer:
            self.observer.verify(orders, self.log)


def start(role, args):
    from controller import Robot, Supervisor
    observe = 'observe' in args
    robot = Supervisor() if observe else Robot()
    rig = None
    try:
        observer = None
        if observe:
            from .observe import Observer
            observer = Observer(robot)
        rig = Rig(robot,role,args[0],observer)
        (carrier if role=='carrier' else shuttle)(rig)
    except Exception as error:
        if rig:
            rig.log('STOP '+str(error))
            try:
                rig.send('FAULT',0)
            except Exception:
                pass
        traceback.print_exc()
    if observe:
        robot.simulationSetMode(Supervisor.SIMULATION_MODE_PAUSE)
    while robot.step(int(robot.getBasicTimeStep())) != -1:
        pass
