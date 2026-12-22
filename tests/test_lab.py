import itertools
from pathlib import Path
import sys
import unittest
import socket
from xml.etree import ElementTree
from relay.layout import (COLORS,DEFAULT,EDGE,SOURCES,ZONE_X,TARGETS,WIDTH,DECK_SIDE,
                          classify, schedule,validate)
from relay.transport import TopicLink
from tools.make_world import generate
from tools.verify_run import audit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ros2_ws'/'src'/'relay_bridge'))
from relay_bridge.wire import Client


class Planning(unittest.TestCase):
    def test_all_6144_panels(self):
        inv = dict(zip(COLORS, SOURCES[::-1]))
        count = 0
        for perm in itertools.permutations(COLORS):
            for destinations in itertools.product(COLORS,repeat=4):
                orders = schedule(''.join(perm+destinations),inv)
                used = []
                for item, color, target in zip(orders,perm,destinations):
                    self.assertEqual((item.cube,item.zone,item.source),(color,target,inv[color]))
                    x,y = item.target
                    self.assertLess(abs(x-ZONE_X)+EDGE/2,.49)
                    self.assertEqual(y,TARGETS[target])
                    self.assertTrue(all(y!=yy or abs(x-xx)>EDGE for xx,yy in used))
                    used.append((x,y))
                count += 1
        self.assertEqual(count,6144)

    def test_observed_samples(self):
        self.assertEqual(''.join(map(classify,[(237,214,58),(57,199,74),(232,59,60),(58,84,235)])),'YGRB')
        for bad in ((0,0,0),(255,255,255),(155,155,150),(200,10,200)):
            with self.assertRaises(ValueError):
                classify(bad)

    def test_invalid_input(self):
        for value in ('','YGBR','YYBRBRYG','YGBRBRYX','YYRRBBBB','YGRBBGYRG'):
            with self.assertRaises(ValueError):
                validate(value)
        with self.assertRaises(ValueError):
            schedule(DEFAULT, {'Y':(1,1)})

    def test_scene_devices(self):
        for mode in ('ros2','radio'):
            scene = generate(DEFAULT,mode)
            self.assertEqual(scene.count('VacuumGripper {'),4)
            self.assertEqual(scene.count(' Robot {'),2)
            self.assertEqual(scene.count('DEF TILE_'),8)
            self.assertEqual(scene.count('DEF CUBE_'),4)
            self.assertEqual(scene.count('DEF ZONE_'),4)
            self.assertEqual(scene.count('Emitter {'),2 if mode=='radio' else 0)
            self.assertNotIn('supervisor TRUE',scene)
            self.assertGreaterEqual(DECK_SIDE,3*WIDTH)
            self.assertEqual(scene.count('{'),scene.count('}'))
        ElementTree.parse(ROOT/'ros2_ws/src/relay_bridge/package.xml')


class Protocol(unittest.TestCase):
    def setUp(self):
        source, target = socket.socketpair()
        self.web = TopicLink.__new__(TopicLink)
        self.web.stream, self.web.pending = source,b''
        self.bridge = Client(target,'carrier')

    def tearDown(self):
        self.web.stream.close()
        self.bridge.close()

    def test_fragmented_and_combined_packets(self):
        self.web.stream.sendall(b'INBO')
        self.assertFalse(self.bridge.poll())
        self.web.stream.sendall(b'UND 1\nCOLLECTED 1\n')
        self.assertEqual(self.bridge.poll(),['INBOUND 1','COLLECTED 1'])
        self.bridge.queue('READY 0')
        self.bridge.queue('OUTBOUND 1')
        self.bridge.poll()
        self.assertEqual(self.web.poll(),'READY 0')
        self.assertEqual(self.web.poll(),'OUTBOUND 1')
        self.assertIsNone(self.web.poll())

    def test_out_of_order(self):
        self.web.send('INBOUND 2')
        with self.assertRaises(ValueError):
            self.bridge.poll()

    def test_closed(self):
        self.web.stream.close()
        with self.assertRaises(ConnectionError):
            self.bridge.poll()

    def test_fault(self):
        self.web.send('FAULT 0')
        self.assertEqual(self.bridge.poll(),['FAULT 0'])


class Evidence(unittest.TestCase):
    def test_recorded_ros2_run(self):
        folder = ROOT/'evidence'/'ros2'
        for file in ('carrier.log', 'shuttle.log'):
            self.assertIn('MODE ros2',(folder/file).read_text().splitlines()[0])
        self.assertEqual(audit(folder), DEFAULT)

    def test_example(self):
        self.assertEqual(audit(ROOT/'evidence'/'example'),DEFAULT)

    def test_repeated(self):
        self.assertEqual(audit(ROOT/'evidence'/'repeated'),'BRYGRRRR')


if __name__=='__main__':
    unittest.main()
