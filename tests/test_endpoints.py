"""Contract tests with in-memory topic delivery. No ROS runtime is emulated or required."""
import importlib
from pathlib import Path
import socket
import sys
import types
from unittest import TestCase
from unittest.mock import patch, Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ros2_ws/src/relay_bridge'))


class Publisher:
    def __init__(self, executor, topic):
        self.target, self.topic = executor, topic

    def get_subscription_count(self):
        return int(self.topic in self.target.subscriptions)

    def publish(self, message):
        self.target.pending.append((self.topic,message))


class Bus:
    def __init__(self):
        self.pending, self.history = [], []
        self.subscriptions = {}

    def spin_once(self, timeout_sec):
        if self.pending:
            topic, msg = self.pending.pop(0)
            self.history.append((topic,msg.data.partition(' ')[2]))
            self.subscriptions[topic](msg)


class Contracts(TestCase):
    def test_two_topic_contract_with_memory_bus(self):
        bus = Bus()

        class TestNode:
            def __init__(self,name):
                self.name = name

            def create_publisher(self,kind,topic,depth):
                return Publisher(bus,topic)

            def create_subscription(self,kind,topic,callback,depth):
                bus.subscriptions[topic] = callback
                return callback

            def get_logger(self):
                return Mock()

        modules = {
            'rclpy': types.ModuleType('rclpy'),
            'rclpy.node': types.SimpleNamespace(Node=TestNode),
            'rclpy.executors': types.SimpleNamespace(SingleThreadedExecutor=Bus,ExternalShutdownException=Exception),
            'std_msgs': types.ModuleType('std_msgs'),
            'std_msgs.msg': types.SimpleNamespace(String=types.SimpleNamespace)
        }
        with patch.dict(sys.modules,modules):
            bridge = importlib.import_module('relay_bridge.main')
            with patch.object(socket,'socket',return_value=Mock()):
                pair = [bridge.Endpoint('carrier','shuttle',18441),bridge.Endpoint('shuttle','carrier',18442)]
            bridge.check_topics(bus,pair)
            self.assertEqual(len(bus.history),8)
            self.assertEqual(bus.history[0],('/relay/shuttle','READY 0'))
            self.assertEqual(bus.history[-2],('/relay/carrier','COLLECTED 2'))
            self.assertEqual(bus.history[-1],('/relay/shuttle','FINISHED 2'))
            self.assertTrue(all(ep.client is None and ep.session is None for ep in pair))
            self.assertFalse(bus.pending)
