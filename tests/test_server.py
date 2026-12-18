"""Cross tests for the server: scripted clients against the real server,
over real sockets. Includes failure tests and a multithreaded test."""

import os
import socket
import struct
import tempfile
import threading
import time
import unittest

from ttt.protocol import LineDecoder, encode
from ttt.repository import SqliteMatchRepository
from ttt.server import GameServer


class ScriptedClient:
    def __init__(self, port, name=None):
        self.sock = socket.create_connection(("127.0.0.1", port), timeout=5)
        self.decoder, self.inbox = LineDecoder(), []
        if name:
            self.send(cmd="join", name=name)

    def send(self, **message):
        self.sock.sendall(encode(message))

    def expect(self, event):
        """Read until an event of this type arrives, and return it."""
        while True:
            while self.inbox:
                message = self.inbox.pop(0)
                if message["event"] == event:
                    return message
            data = self.sock.recv(4096)
            if not data:
                raise AssertionError(f"connection closed while waiting for {event}")
            self.inbox += self.decoder.feed(data)

    def move(self, cell, action="place"):
        self.send(cmd="move", action=action, cell=cell)

    def close(self):
        self.sock.close()


class ServerTestCase(unittest.TestCase):
    idle_timeout = 20

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = SqliteMatchRepository(os.path.join(self.tmp.name, "test.db"))
        self.server = GameServer(self.repo, "127.0.0.1", 0, self.idle_timeout)
        self.server.start()
        self.clients = []

    def tearDown(self):
        for c in self.clients:
            c.close()
        self.server.stop()
        deadline = time.time() + 3
        while self.server.players and time.time() < deadline:
            time.sleep(0.02)
        self.tmp.cleanup()

    def connect(self, name=None):
        c = ScriptedClient(self.server.port, name)
        self.clients.append(c)
        return c

    def pair(self):
        x = self.connect("Ana")
        x.expect("waiting")
        o = self.connect("Budi")
        for c in (x, o):
            c.expect("start")
            c.expect("state")
        return x, o


class GameplayTest(ServerTestCase):
    def test_two_players_are_paired(self):
        x = self.connect("Ana")
        x.expect("waiting")
        o = self.connect("Budi")
        self.assertEqual(x.expect("start")["opponent"], "Budi")
        self.assertEqual(o.expect("start")["you"], "O")

    def test_both_players_see_a_move(self):
        x, o = self.pair()
        x.move(4)
        self.assertEqual(x.expect("state")["board"][4], "X")
        self.assertEqual(o.expect("state")["board"][4], "X")

    def test_server_refuses_wrong_turn(self):
        x, o = self.pair()
        o.move(4)
        self.assertIn("not your turn", o.expect("error")["message"])

    def test_block_over_the_network(self):
        x, o = self.pair()
        x.move(4, "block")
        self.assertEqual(o.expect("state")["closed"], 4)
        o.move(4)
        self.assertIn("closed", o.expect("error")["message"])

    def test_erase_over_the_network(self):
        x, o = self.pair()
        x.move(4)
        o.expect("state")
        o.move(4, "erase")
        self.assertEqual(o.expect("state")["board"][4], "")

    def test_full_game_is_saved(self):
        x, o = self.pair()
        for player, cell in [(x, 0), (o, 3), (x, 1), (o, 4), (x, 2)]:
            player.move(cell)
            x.expect("state")
            o.expect("state")
        self.assertEqual(o.expect("game_over")["winner"], "X")
        self.assertEqual(self.repo.recent()[0]["winner"], "Ana")

    def test_chat_reaches_both(self):
        x, o = self.pair()
        x.send(cmd="chat", text="gg")
        self.assertEqual(o.expect("chat")["text"], "gg")
        self.assertEqual(x.expect("chat")["from"], "Ana")

    def test_history(self):
        self.repo.save("Ana", "Budi", "draw", "draw")
        c = self.connect()
        c.send(cmd="history")
        self.assertEqual(len(c.expect("history")["matches"]), 1)


class FailureTest(ServerTestCase):
    def test_opponent_disconnects(self):
        x, o = self.pair()
        o.close()
        over = x.expect("game_over")
        self.assertEqual((over["winner"], over["reason"]), ("X", "disconnect"))

    def test_client_crashes(self):
        x, o = self.pair()
        # SO_LINGER 0 sends a TCP reset, like a process that was killed
        x.sock.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
        x.close()
        self.assertEqual(o.expect("game_over")["winner"], "O")

    def test_waiting_player_leaves(self):
        ghost = self.connect("Ghost")
        ghost.expect("waiting")
        ghost.close()
        deadline = time.time() + 3
        while self.server.waiting and time.time() < deadline:
            time.sleep(0.02)
        self.connect("Ana").expect("waiting")

    def test_garbage_does_not_crash_the_server(self):
        bad = self.connect()
        bad.sock.sendall(b"this is not json\n")
        self.assertEqual(bad.sock.recv(100), b"")
        self.pair()

    def test_unknown_command(self):
        c = self.connect()
        c.send(cmd="dance")
        self.assertIn("Unknown", c.expect("error")["message"])


class TimeoutTest(ServerTestCase):
    idle_timeout = 0.5

    def test_silent_client_is_dropped(self):
        c = self.connect()
        self.assertEqual(c.sock.recv(100), b"")


class ConcurrencyTest(ServerTestCase):
    def test_ten_games_at_once(self):
        pairs = [self.pair() for _ in range(10)]
        errors = []

        def play(x, o):
            try:
                for player, cell in [(x, 0), (o, 3), (x, 1), (o, 4), (x, 2)]:
                    player.move(cell)
                    x.expect("state")
                    o.expect("state")
                assert x.expect("game_over")["winner"] == "X"
            except Exception as e:
                errors.append(repr(e))

        threads = [threading.Thread(target=play, args=p) for p in pairs]
        for t in threads:
            t.start()
        for t in threads:
            t.join(15)
        self.assertEqual(errors, [])
        self.assertEqual(len(self.repo.recent(50)), 10)


if __name__ == "__main__":
    unittest.main()
