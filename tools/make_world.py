"""Create a self-contained R2025a scene. No remote PROTOs or texture assets."""
import argparse
import math
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from relay.layout import (COLORS, DEFAULT, PIGMENT, EDGE, DECK, TILES, SOURCES,
                          TARGETS, OFF, PORT, DOCK_Y, HIGH, STEP, ZONE_X, validate)

NAVY = (.028,.065,.115)
SLATE = (.095,.157,.215)
STEEL = (.36,.47,.54)
WHITE = (.86,.915,.92)
CYAN = (.015,.68,.74)
ORANGE = (1,.255,.035)
BLACK = (.008,.02,.036)


def vec(v):
    return ' '.join(f'{x:.7g}' for x in v)


def material(col, glow=0):
    extra = f'emissiveColor {vec(col)} emissiveIntensity {glow}' if glow else ''
    return f'PBRAppearance {{ baseColor {vec(col)} roughness .63 metalness 0 {extra} }}'


def shape(pos, size, col, glow=0, rot='', cylinder=False):
    orient = 'rotation '+rot if rot else ''
    geom = (f'Cylinder {{ radius {size[0]} height {size[1]} subdivision 24 }}'
            if cylinder else f'Box {{ size {vec(size)} }}')
    return f'Pose {{ translation {vec(pos)} {orient} children [ Shape {{ appearance {material(col,glow)} geometry {geom} }} ] }}'


def block(name, pos, size, col, physical=False, movable=False, glow=0):
    geom = f'Box {{ size {vec(size)} }}'
    bounding = 'boundingObject '+geom if physical else ''
    physics = 'physics Physics { density -1 mass .095 }' if movable else ''
    rim = ''
    if movable:
        # Contrast a cube with its own destination, while leaving its top centre visible.
        for sign in (-1, 1):
            rim += shape((0,sign*.061,.0704),(.13,.009,.001),WHITE)
            rim += shape((sign*.061,0,.0704),(.009,.13,.001),WHITE)
    return f'''DEF {name} Solid {{
  translation {vec(pos)}
  name "{name}"
  children [ Shape {{ appearance {material(col,glow)} geometry {geom} }} {rim} ]
  {bounding} {physics}
}}'''


def viewpoint():
    # Optical +X points slightly north and down. Screen right is world east.
    angle = math.atan2(7.75, 4.65)
    a, b = math.cos(angle/2), math.sin(angle/2)
    s = math.sqrt(1 - a*a/2)
    rotation = (-b/math.sqrt(2)/s,b/math.sqrt(2)/s,a/math.sqrt(2)/s,2*math.acos(a/math.sqrt(2)))
    return f'''#VRML_SIM R2025a utf8
WorldInfo {{
  title "Relay Lab | Two-robot materials handling"
  basicTimeStep {STEP}
  coordinateSystem "ENU"
  randomSeed 13
  CFM 0.000002
  ERP 0.35
}}
Viewpoint {{
  orientation {vec(rotation)}
  position 0 -4.65 7.75
  fieldOfView 1.045
  exposure 1.05
}}
Background {{ skyColor [ .037 .063 .103 ] }}
DirectionalLight {{ direction .35 .35 -1 ambientIntensity .65 intensity 2.1 castShadows TRUE }}
DirectionalLight {{ direction -.55 -.7 -.8 intensity 1.25 }}
'''


def field(code):
    pieces = [viewpoint(),block('FLOOR',(0,0,-.055),(6.8,4.8,.11),(.48,.57,.63),True),
              block('TABLE',(0,0,DECK/2),(2,2,DECK),SLATE,True)]
    for s, suffix in [(-1,'L'), (1,'R')]:
        pieces += [block('WALL_'+suffix,(s*3.44,0,.065),(.08,4.96,.13),NAVY,True),
                   block('END_'+suffix,(0,s*2.44,.065),(6.8,.08,.13),NAVY,True),
                   shape((s*3.44,0,.131),(.033,4.91,.004),STEEL),
                   shape((0,s*2.44,.131),(6.78,.033,.004),STEEL),
                   shape((0,s*1.7,.001),(.038,1.4,.001),BLACK),
                   shape((s*.986,0,.161),(.022,1.97,.002),STEEL),
                   shape((0,s*.986,.161),(1.99,.022,.002),STEEL),
                   shape((s*PORT,DOCK_Y,.161),(.505,.295,.001),NAVY)]
        for dx in OFF:
            pieces.append(shape((s*PORT+dx,DOCK_Y,.162),(.178,.178,.001),STEEL))
        for i in range(13):
            pieces.append(shape((s*1.46,-1.16+i*.25,.001),(.01,.12,.001),(.33,.42,.49)))
    pieces += [shape((0,0,.162),(.033,1.98,.001),WHITE),
               shape((-2.03,-1.46,.003),(2.25,.354,.006),NAVY),
               shape((-2.03,-1.46,.007),(.015,.342,.003),WHITE)]
    for i, (x,y) in enumerate(TILES):
        for j in range((i%4)+1):
            pieces.append(shape((x+(j-(i%4)*.5)*.032,y-.145,.008),(.017,.017,.002),WHITE))
        pieces.append(block('TILE_%02d'%(i+1),(x,y,.013),(.218,.23,.012),PIGMENT[code[i]],glow=.36))
    for (x,y), c in zip(SOURCES, COLORS):
        pieces += [shape((x,y,.001),(.367,.367,.002),SLATE),
                   shape((x,y,.0025),(.32,.32,.001),WHITE),
                   block('CUBE_'+c,(x,y,EDGE/2+.001),(EDGE,)*3,PIGMENT[c],True,True,.28)]
    for c, y in TARGETS.items():
        pieces += [shape((ZONE_X,y,.001),(1.04,.584,.002),NAVY),
                   block('ZONE_'+c,(ZONE_X,y,.003),(.98,.524,.002),PIGMENT[c],glow=.15)]
    for i in range(14):
        pieces.append(shape((-.93+.143*i,.887,.162),(.08,.069,.002),ORANGE if i%2 else NAVY))
    return '\n'.join(pieces)


def joint(axis, pos, name, endpoint, speed, force):
    return f'''SliderJoint {{
  jointParameters JointParameters {{ axis {axis} position {pos} }}
  device [
    LinearMotor {{ name "{name}" maxVelocity {speed} maxForce {force} controlPID 13 0 0 sound "" }}
    PositionSensor {{ name "{name}_sense" }}
  ]
  endPoint {endpoint}
}}'''


def head(i, color):
    name = f'pad{i}'
    parts = [shape((0,0,.012),(.085,.085,.024),BLACK),
             shape((0,0,.037),(.048,.026),color,cylinder=True),
             shape((0,0,.265),(.017,.44),STEEL,cylinder=True),
             shape((0,0,.487),(.023,.026),BLACK,cylinder=True)]
    return joint('0 0 1', HIGH, f'z{i}', f'''VacuumGripper {{
    translation {OFF[i]} 0 {HIGH}
    name "{name}"
    contactPoints 1
    children [ {' '.join(parts)} ]
    boundingObject Pose {{ translation 0 0 .012 children [ Box {{ size .085 .085 .024 }} ] }}
    physics Physics {{ density -1 mass .18 centerOfMass [ 0 0 .025 ] inertiaMatrix [ .0008 .0008 .0005 0 0 0 ] }}
  }}''',.52,28)


def robot(role, link, record):
    a = role == 'carrier'
    s, color = (-1,CYAN) if a else (1,ORANGE)
    x,y = TILES[0] if a else (0,0)
    parts = [shape((0,s*.42,.10),(.455,.245,.144),NAVY),
             shape((0,s*.42,.168),(.46,.25,.035),color),
             shape((0,s*.42,.207),(.35,.176,.05),WHITE),
             shape((0,s*.42,.238),(.18,.12,.018),SLATE),
             shape((0,s*.42,.25),(.115,.029,.008),color,.6),
             shape((0,s*.42,.425),(.097,.107,.37),SLATE),
             shape((0,s*.21,.615),(.082,.50,.062),WHITE),
             shape((0,0,.616),(.36,.073,.068),color)]
    for sign in (-1,1):
        for dy in (-.075,.075):
            parts.append(shape((sign*.22, s*.42+dy,.06),(.054,.039),BLACK,
                               rot='0 1 0 1.57079633',cylinder=True))
        parts += [shape((sign*.125,0,.62),(.048,.11),NAVY,cylinder=True),
                  shape((sign*.125,0,.677),(.035,.008),color,cylinder=True)]
    if a:
        parts += [shape((0,0,.547),(.066,.065,.068),NAVY),
                  'Camera { translation 0 0 .508 rotation 0 1 0 1.570796327 name "eye" width 32 height 32 fieldOfView .28 near .01 far .85 }']
    parts += [head(i,color) for i in range(2)]
    body = f'''Solid {{
      translation 0 {y} 0
      name "{role} chassis"
      children [ {chr(10).join(parts)} ]
      boundingObject Pose {{ translation 0 {s*.42} .105 children [ Box {{ size .46 .244 .16 }} ] }}
      physics Physics {{ density -1 mass 3 centerOfMass [ 0 {s*.25} .25 ] inertiaMatrix [ .21 .18 .13 0 0 0 ] }}
    }}'''
    if a:
        lengthwise = joint('0 1 0', y,'y',body,1.1,70)
        body = f'''Solid {{
      translation {x} 0 0
      name "x carriage"
      children [ {lengthwise} ]
      physics Physics {{ density -1 mass 1.5 centerOfMass [ 0 0 0 ] inertiaMatrix [ .2 .2 .2 0 0 0 ] }}
    }}'''
    root = joint('1 0 0',x,'x',body,1.1,98)
    origin = (0,0,0) if a else (0, DOCK_Y, DECK)
    radio = ('Emitter { name "tx" channel 31 } Receiver { name "rx" channel 32 }' if a else
             'Emitter { name "tx" channel 32 } Receiver { name "rx" channel 31 }') if link=='radio' else ''
    monitor = 'supervisor TRUE' if record and a else ''
    extra = ' "observe"' if monitor else ''
    return f'''DEF {role.upper()} Robot {{
  translation {vec(origin)}
  name "{role}"
  controller "{role}"
  controllerArgs [ "{link}"{extra} ]
  {monitor}
  children [
    {radio}
    {root}
  ]
}}'''


def generate(code, link, record=False):
    validate(code)
    return '\n'.join([field(code),robot('carrier',link,record),robot('shuttle',link,False),''])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('code', nargs='?', default=DEFAULT, help='8 letters, e.g. YGRBBGYR')
    parser.add_argument('--observe',action='store_true',help='enable separate read-only verification and frame export')
    args = parser.parse_args()
    for mode,name in [('radio','practice'),('ros2','relay')]:
        path = ROOT/'worlds'/(name+'.wbt')
        path.write_text(generate(args.code.upper(), mode, args.observe), encoding='utf-8')
        print(path)
