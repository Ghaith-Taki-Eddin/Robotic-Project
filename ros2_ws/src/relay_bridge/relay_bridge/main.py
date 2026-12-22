"""The only route between endpoints is a pair of reliable ROS 2 topics."""
import os
import socket
import uuid
import time
import rclpy
from rclpy.node import Node
from rclpy.executors import SingleThreadedExecutor, ExternalShutdownException
from std_msgs.msg import String
from .wire import Client, EVENTS


class Endpoint(Node):
    def __init__(self, role, peer, port):
        super().__init__('relay_'+role)
        self.role, self.peer = role, peer
        self.pub = self.create_publisher(String, '/relay/'+role, 10)
        self.sub = self.create_subscription(String, '/relay/'+peer, self.receive, 10)
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind((os.getenv('RELAY_BIND', '127.0.0.1'),port))
        self.server.listen(2)
        self.server.setblocking(False)
        self.client = None
        self.session = None
        self.get_logger().info(f'Listening on {port} | publishing /relay/{role}')

    def accept(self):
        if self.client is not None:
            return
        try:
            conn, _ = self.server.accept()
        except BlockingIOError:
            return
        self.client = Client(conn, self.role)
        self.get_logger().info('Webots connected')

    def receive(self, msg):
        session, _, text = msg.data.partition(' ')
        if self.client and session == self.session and text in (*EVENTS[self.peer],'FAULT 0'):
            self.client.queue(text)

    def publish_events(self):
        for text in self.client.poll():
            self.pub.publish(String(data=self.session+' '+text))
            self.get_logger().info(f'TX {text}')

    def reset(self):
        if self.client:
            self.client.close()
        self.client = self.session = None


def check_topics(executor, pair):
    """Perform the complete eight-event conversation over ROS before serving Webots."""
    clients = []
    deadline = time.monotonic() + 15
    session = 'check-' + uuid.uuid4().hex[:8]
    try:
        for endpoint in pair:
            client, server = socket.socketpair()
            client.setblocking(False)
            clients.append(client)
            endpoint.client = Client(server, endpoint.role)
            endpoint.session = session
        while not all(ep.pub.get_subscription_count() for ep in pair):
            if time.monotonic() > deadline:
                raise TimeoutError('ROS 2 subscriber discovery failed')
            executor.spin_once(timeout_sec=.03)
        sequence = [(1,'READY 0'),(0,'INBOUND 1'),(1,'OUTBOUND 1'),(0,'COLLECTED 1'),
                    (0,'INBOUND 2'),(1,'OUTBOUND 2'),(0,'COLLECTED 2'),(1,'FINISHED 2')]
        for sender, line in sequence:
            payload = (line+'\n').encode('ascii')
            clients[sender].sendall(payload)
            received = b''
            while b'\n' not in received:
                if time.monotonic() > deadline:
                    raise TimeoutError('Missing ROS 2 event: '+line)
                for endpoint in pair:
                    endpoint.publish_events()
                executor.spin_once(timeout_sec=.005)
                try:
                    data = clients[1-sender].recv(512)
                except BlockingIOError:
                    continue
                if not data:
                    raise ConnectionError('Probe disconnected')
                received += data
            if received != payload:
                raise RuntimeError(f'Unexpected probe response {received!r}')
    finally:
        for client in clients:
            client.close()
        for endpoint in pair:
            endpoint.reset()
    pair[0].get_logger().info('ROS CHECK OK 8/8 | ready for Webots')


def main():
    rclpy.init()
    executor = SingleThreadedExecutor()
    pair = [Endpoint('carrier','shuttle',18441),Endpoint('shuttle','carrier',18442)]
    for endpoint in pair:
        executor.add_node(endpoint)
    try:
        check_topics(executor, pair)
        while rclpy.ok():
            try:
                executor.spin_once(timeout_sec=.004)
                for endpoint in pair:
                    endpoint.accept()
                if not all(e.client and e.pub.get_subscription_count() for e in pair):
                    continue
                if pair[0].session is None:
                    token = uuid.uuid4().hex[:8]
                    for endpoint in pair:
                        endpoint.session = token
                for endpoint in pair:
                    endpoint.publish_events()
            except (OSError,ValueError) as err:
                pair[0].get_logger().info('Resetting pair: '+str(err))
                for endpoint in pair:
                    endpoint.reset()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        executor.shutdown()
        for endpoint in pair:
            endpoint.reset()
            endpoint.server.close()
            endpoint.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
