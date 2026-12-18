"""Client component: talks to the server on a background thread.

Interface for the GUI (the "view model"):
    client.start()                 connect, and keep reconnecting if it drops
    client.send(message) -> bool   False if we are offline (nothing was sent)
    client.events                  a queue.Queue of dicts for the GUI to read
    client.close()                 stop for good

Besides the server's own events, the client produces:
    {"event": "connected"}
    {"event": "offline", "retry_in": seconds}
    {"event": "gave_up"}
"""

import queue
import socket
import threading
import time

from .protocol import LineDecoder, ProtocolError, encode


class GameClient:
    def __init__(self, host, port, name, retry_waits=(1, 2, 4, 8, 15),
                 connect_timeout=5, ping_every=5, server_timeout=15):
        self.host, self.port, self.name = host, port, name
        self.retry_waits = retry_waits
        self.connect_timeout = connect_timeout
        self.ping_every = ping_every
        self.server_timeout = server_timeout
        self.events = queue.Queue()
        self._outbox = queue.Queue()
        self._connected = threading.Event()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self._thread.start()

    def send(self, message):
        if not self._connected.is_set():
            return False
        self._outbox.put(message)
        return True

    def close(self):
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout=self.connect_timeout + 1)

    def _run(self):
        failures = 0
        while not self._stop.is_set():
            try:
                sock = socket.create_connection((self.host, self.port),
                                                timeout=self.connect_timeout)
            except (OSError, UnicodeError):
                sock = None
            if sock:
                failures = 0
                with sock:
                    self._session(sock)
                if self._stop.is_set():
                    return
            if failures >= len(self.retry_waits):
                self.events.put({"event": "gave_up"})
                return
            wait = self.retry_waits[failures]
            failures += 1
            self.events.put({"event": "offline", "retry_in": wait})
            self._stop.wait(wait)

    def _session(self, sock):
        self._outbox = queue.Queue()  # never replay messages from an old session
        decoder = LineDecoder()
        last_heard = last_ping = time.monotonic()
        try:
            sock.sendall(encode({"cmd": "join", "name": self.name}))
            self._connected.set()
            self.events.put({"event": "connected"})
            while not self._stop.is_set():
                while not self._outbox.empty():
                    sock.settimeout(self.connect_timeout)
                    sock.sendall(encode(self._outbox.get()))
                now = time.monotonic()
                if now - last_ping >= self.ping_every:
                    sock.settimeout(self.connect_timeout)
                    sock.sendall(encode({"cmd": "ping"}))
                    last_ping = now
                if now - last_heard > self.server_timeout:
                    return  # the server has gone silent
                sock.settimeout(0.05)
                try:
                    data = sock.recv(4096)
                except socket.timeout:
                    continue
                if not data:
                    return  # the server closed the connection
                last_heard = time.monotonic()
                for message in decoder.feed(data):
                    if message.get("event") != "pong":
                        self.events.put(message)
        except (OSError, ProtocolError):
            return
        finally:
            self._connected.clear()
