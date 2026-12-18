"""Server component: accepts clients, pairs them up, and acts as the referee.

Threads: one to accept connections, plus a reader and a writer per client.
All shared state (waiting player, running matches) is protected by one lock.
"""

import logging
import queue
import socket
import threading

from .game import Game, InvalidMove
from .protocol import LineDecoder, ProtocolError, encode

log = logging.getLogger("server")


class Player:
    """One connected client."""

    def __init__(self, sock, address):
        self.sock = sock
        self.address = address
        self.name = None
        self.match = None
        self.outbox = queue.Queue()
        self.writer = threading.Thread(target=self._write_loop, daemon=True)
        self.writer.start()

    def send(self, message):
        # Never blocks: a slow client cannot freeze the other games.
        self.outbox.put(message)

    def _write_loop(self):
        while True:
            message = self.outbox.get()
            if message is None:
                return
            try:
                self.sock.sendall(encode(message))
            except OSError:
                return  # the reader thread will notice and clean up


class Match:
    def __init__(self, x, o):
        self.game = Game()
        self.players = {"X": x, "O": o}

    def symbol_of(self, player):
        return "X" if self.players["X"] is player else "O"

    def broadcast(self, message):
        for player in self.players.values():
            player.send(message)


class GameServer:
    def __init__(self, repository, host="0.0.0.0", port=5555, idle_timeout=20):
        self.repository = repository
        self.host, self.port = host, port
        self.idle_timeout = idle_timeout
        self.lock = threading.Lock()
        self.players = set()
        self.waiting = None
        self.running = False

    def start(self):
        self.listener = socket.create_server((self.host, self.port))
        self.listener.settimeout(0.5)
        self.port = self.listener.getsockname()[1]
        self.running = True
        self.accept_thread = threading.Thread(target=self._accept_loop, daemon=True)
        self.accept_thread.start()

    def stop(self):
        self.running = False
        self.accept_thread.join()
        self.listener.close()
        with self.lock:
            players = list(self.players)
        for player in players:
            try:
                player.sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    def _accept_loop(self):
        while self.running:
            try:
                sock, address = self.listener.accept()
            except socket.timeout:
                continue
            except OSError:
                if self.running:
                    log.exception("accept failed")
                continue

            with self.lock:
                full = len(self.players) >= 2
            if full:
                try:
                    sock.sendall(encode({"event": "error", "message": "The server is full."}))
                except OSError:
                    pass
                sock.close()
                continue

            sock.settimeout(self.idle_timeout)
            player = Player(sock, address)
            with self.lock:
                self.players.add(player)
            threading.Thread(target=self._serve, args=(player,), daemon=True).start()

    def _serve(self, player):
        log.info("connected: %s", player.address)
        decoder = LineDecoder()
        try:
            while self.running:
                data = player.sock.recv(4096)
                if not data:
                    break  # the client closed the connection
                for message in decoder.feed(data):
                    self._handle(player, message)
        except socket.timeout:
            log.info("%s was silent for too long", player.name or player.address)
        except ProtocolError as e:
            log.info("bad message from %s: %s", player.address, e)
        except OSError as e:
            log.info("connection error from %s: %s", player.name or player.address, e)
        finally:
            self._remove(player)

    def _remove(self, player):
        """Runs however the client left: quit, crash, timeout or bad input."""
        with self.lock:
            self.players.discard(player)
            if self.waiting is player:
                self.waiting = None
            match = player.match
            if match:
                me = match.symbol_of(player)
                other = "O" if me == "X" else "X"
                match.game.winner = other
                self._finish(match, "disconnect")
        player.outbox.put(None)
        player.writer.join(timeout=1)
        player.sock.close()
        log.info("disconnected: %s", player.name or player.address)

    def _handle(self, player, message):
        cmd = message.get("cmd")
        if cmd == "ping":
            player.send({"event": "pong"})
        elif cmd == "history":
            try:
                matches = self.repository.recent()
            except Exception:
                log.exception("could not read history")
                player.send({"event": "error", "message": "Match history is unavailable."})
            else:
                player.send({"event": "history", "matches": matches})
        elif cmd == "join":
            name = str(message.get("name", "")).strip()[:20]
            with self.lock:
                if player.name:
                    player.send({"event": "error", "message": "You already joined."})
                elif not name or name.lower() == "draw":
                    player.send({"event": "error", "message": "Please choose another name."})
                else:
                    player.name = name
                    self._find_opponent(player)
        elif cmd == "find":
            with self.lock:
                if not player.name:
                    player.send({"event": "error", "message": "Join with a name first."})
                elif not player.match and self.waiting is not player:
                    self._find_opponent(player)
        elif cmd == "move":
            with self.lock:
                match = player.match
                if not match:
                    player.send({"event": "error", "message": "You are not in a game."})
                    return
                try:
                    match.game.play(match.symbol_of(player),
                                    message.get("action"), message.get("cell"))
                except InvalidMove as e:
                    player.send({"event": "error", "message": str(e)})
                    return
                match.broadcast({"event": "state", **match.game.to_dict()})
                if match.game.winner:
                    self._finish(match, "draw" if match.game.winner == "draw" else "line")
        elif cmd == "chat":
            text = str(message.get("text", "")).strip()[:300]
            with self.lock:
                if not player.match:
                    player.send({"event": "error", "message": "You can chat once a game starts."})
                elif text:
                    player.match.broadcast({"event": "chat", "from": player.name, "text": text})
        else:
            player.send({"event": "error", "message": "Unknown command."})

    # The two methods below are only called while holding self.lock.

    def _find_opponent(self, player):
        if self.waiting is None:
            self.waiting = player
            player.send({"event": "waiting"})
            return
        x, o = self.waiting, player
        self.waiting = None
        match = Match(x, o)
        x.match = o.match = match
        x.send({"event": "start", "you": "X", "opponent": o.name})
        o.send({"event": "start", "you": "O", "opponent": x.name})
        match.broadcast({"event": "state", **match.game.to_dict()})
        log.info("game started: %s (X) vs %s (O)", x.name, o.name)

    def _finish(self, match, reason):
        x, o = match.players["X"], match.players["O"]
        x.match = o.match = None
        winner = match.game.winner
        winner_name = "draw" if winner == "draw" else match.players[winner].name
        try:
            self.repository.save(x.name, o.name, winner_name, reason)
        except Exception:
            log.exception("could not save the match")
        match.broadcast({"event": "game_over", "winner": winner, "reason": reason})
        log.info("game over: %s vs %s -> %s (%s)", x.name, o.name, winner_name, reason)