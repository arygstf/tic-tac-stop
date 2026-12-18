"""Cross tests for the client, against a stub server: a tiny fake that
gives fixed answers."""

import socket
import time
import unittest

from ttt.client import GameClient
from ttt.protocol import encode


class ClientTest(unittest.TestCase):
    def setUp(self):
        self.stub = socket.create_server(("127.0.0.1", 0))
        self.stub.settimeout(5)
        self.client = GameClient("127.0.0.1", self.stub.getsockname()[1], "Ana",
                                 retry_waits=(0.1, 0.1), connect_timeout=1,
                                 ping_every=0.2, server_timeout=0.8)

    def tearDown(self):
        self.client.close()
        self.stub.close()

    def wait_for(self, event):
        deadline = time.time() + 6
        while time.time() < deadline:
            message = self.client.events.get(timeout=6)
            if message["event"] == event:
                return message
        self.fail(f"never got {event}")

    def test_joins_with_its_name(self):
        self.client.start()
        conn, _ = self.stub.accept()
        with conn:
            conn.settimeout(5)
            self.assertIn(b'"name": "Ana"', conn.recv(200))

    def test_passes_server_events_on(self):
        self.client.start()
        conn, _ = self.stub.accept()
        with conn:
            conn.sendall(encode({"event": "waiting"}))
            self.wait_for("waiting")

    def test_notices_the_server_closing(self):
        self.client.start()
        conn, _ = self.stub.accept()
        self.wait_for("connected")
        conn.close()
        self.wait_for("offline")

    def test_notices_a_silent_server(self):
        self.client.start()
        conn, _ = self.stub.accept()
        with conn:
            self.wait_for("offline")

    def test_gives_up_when_nobody_answers(self):
        self.stub.close()
        self.client.start()
        self.wait_for("gave_up")

    def test_cannot_send_while_offline(self):
        self.assertFalse(self.client.send({"cmd": "chat", "text": "hi"}))


if __name__ == "__main__":
    unittest.main()
