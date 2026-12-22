"""Two explicit backends. A ROS world never falls back to local radio."""
import socket
import select


class Radio:
    def __init__(self, robot, step):
        self.sender = robot.getDevice('tx')
        self.reader = robot.getDevice('rx')
        self.reader.enable(step)

    def send(self, line):
        self.sender.send(line.encode('ascii'))

    def poll(self):
        if self.reader.getQueueLength() > 0:
            line = self.reader.getBytes().decode('ascii').strip('\0')
            self.reader.nextPacket()
            return line


class TopicLink:
    def __init__(self, role):
        self.stream = socket.create_connection(('127.0.0.1', 18441 if role=='carrier' else 18442), 4)
        self.stream.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.pending = b''

    def send(self, line):
        self.stream.sendall((line+'\n').encode('ascii'))

    def poll(self):
        if b'\n' not in self.pending:
            if not select.select([self.stream], [], [], 0)[0]:
                return None
            data = self.stream.recv(1024)
            if not data:
                raise RuntimeError('ROS 2 bridge closed its TCP connection')
            self.pending += data
            if len(self.pending) > 4096:
                raise RuntimeError('Invalid bridge stream')
        if b'\n' in self.pending:
            line, self.pending = self.pending.split(b'\n',1)
            return line.decode('ascii')
