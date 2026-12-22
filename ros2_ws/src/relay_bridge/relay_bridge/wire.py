"""Small bounded, newline-delimited protocol. No commands or evaluations."""

EVENTS = {
    'carrier': ('INBOUND 1','COLLECTED 1','INBOUND 2','COLLECTED 2'),
    'shuttle': ('READY 0','OUTBOUND 1','OUTBOUND 2','FINISHED 2'),
}


class Client:
    def __init__(self, stream, role):
        self.socket = stream
        self.socket.setblocking(False)
        self.expected = iter(EVENTS[role])
        self.incoming = b''
        self.outgoing = bytearray()

    def queue(self, message):
        if len(self.outgoing) > 1024:
            raise ConnectionError('Peer not reading')
        self.outgoing.extend((message+'\n').encode('ascii'))

    def poll(self):
        try:
            if self.outgoing:
                n = self.socket.send(self.outgoing)
                del self.outgoing[:n]
            packet = self.socket.recv(512)
        except BlockingIOError:
            return []
        if not packet:
            raise ConnectionError('End of stream')
        self.incoming += packet
        if len(self.incoming) > 1024:
            raise ValueError('Oversized packet')
        messages = []
        while b'\n' in self.incoming:
            line, self.incoming = self.incoming.split(b'\n',1)
            message = line.decode('ascii')
            if message != 'FAULT 0' and message != next(self.expected, None):
                raise ValueError('Out of order event: '+message)
            messages.append(message)
        return messages

    def close(self):
        self.socket.close()
