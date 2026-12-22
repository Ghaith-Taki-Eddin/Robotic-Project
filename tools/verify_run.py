"""Audit a Webots observation. Each row represents six simulation ticks."""
from pathlib import Path
import csv
import math
import re
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from relay.layout import EDGE, PORT, DOCK_Y, OFF, DECK, TARGETS, ZONE_X, WIDTH


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def audit(folder):
    log = (folder/'carrier.log').read_text(encoding='utf-8')
    peer = (folder/'shuttle.log').read_text(encoding='utf-8')
    panel = re.search(r'PANEL ([YRGB]{8})',log).group(1)
    require('DONE 4/4' in log and 'DONE |' in peer, 'Incomplete mission')
    require('STOP' not in log+peer, 'Controller stopped')
    require(''.join(re.findall('PICK ([YRGB]) pad',log)) == panel[:4],'Unexpected pickup order')
    require(re.findall(r'DROP (.) -> (.)',log)==list(zip(panel[:4],panel[4:])),'Drop order')
    for sender,receiver in ((log,peer),(peer,log)):
        tx = re.findall(r'TX (\w+ \d+)',sender)
        require(len(tx)==4 and tx==re.findall(r'RX (\w+ \d+)',receiver),'Missing message')
    with (folder/'positions.csv').open() as f:
        rows = [dict((k,float(v)) for k,v in row.items()) for row in csv.DictReader(f)]
    def cube(row, c):
        return tuple(row[c+'_'+k] for k in 'xyz')
    crossings = [b for a,b in zip(rows,rows[1:]) if (a['x']<0) != (b['x']<0)]
    require(len(crossings)==4 and all(b['pads']==0 for b in crossings),'Empty crossings')
    require(all(abs(row['x'])>WIDTH/2 for row in rows if row['pads']), 'Load near line')
    for start in [0,2]:
        pair = panel[start:start+2]
        for side in (-1,1):
            require(any(all(math.dist(cube(row,c),(side*PORT+OFF[i], DOCK_Y,DECK+EDGE/2))<.015
                            for i,c in enumerate(pair)) for row in rows),f'Pair not staged: {pair}')
        require(any(all(abs(cube(row,c)[0]-OFF[i])<.09 and cube(row,c)[2]>.37
                        for i,c in enumerate(pair)) for row in rows),f'Pair not airborne: {pair}')
    for c,zone in zip(panel[:4],panel[4:]):
        x,y,z = cube(rows[-1],c)
        require(abs(x-ZONE_X)<.49-EDGE/2 and abs(y-TARGETS[zone])<.262-EDGE/2
                and abs(z-EDGE/2)<.01, 'Wrong final placement: '+c)
    print(f'{panel}: {len(rows)} samples, {len(crossings)} empty crossings, two paired relays, 4/4 in zones')
    return panel


if __name__ == '__main__':
    audit(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'evidence'/'example')
