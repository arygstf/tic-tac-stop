# Design: Tic-Tac-Stop

Tic-Tac-Stop is a two-player game over a network: the server keeps the game state and enforces the rules, and each client shows the board and sends moves. It needs a network because two people play from different windows or laptops and must see each other's actions live.

## 1. Spesification

| ID | Feature | Counts as working when |
|----|---------|------------------------|
| F1 | Matchmaking | Two players who enter a name are paired automatically, as X and O |
| F2 | Place | The player puts their mark in an open, empty box and both screens update |
| F3 | Block (2 per player) | The player closes an empty box for the opponent's next turn; the last empty box cannot be blocked |
| F4 | Erase (2 per player) | The player removes any X or O, and that box is closed for the next turn |
| F5 | Win or draw | Three equal marks in a line win; a full board with no line is a draw |
| F6 | Chat | Both players in a game see each other's messages |
| F7 | Match history | The last 10 results are shown and survive a server restart |
| F8 | Failure handling | A player is told when the opponent disconnects; a client is told when the server is down and retries by itself |

## 2. Components and job descriptions

| Component | Files | Offers | Needs |
|-----------|-------|--------|-------|
| Server | `server.py`, `game.py`, `protocol.py` | Matchmaking, rule checking, message routing | A `MatchRepository` |
| Client | `client.py` | `start()`, `send()`, `close()` and a queue of events | Server address and port |
| DB and connectivity | `repository.py` | `save()` and `recent()` | SQLite (built into Python) |
| GUI | `gui.py` | Login screen, board, chat, history window | The client's methods and events |
| Testing and documentation | `tests/`, this report | 54 automated tests | All other components |

## 3. Components and job descriptions
Client to server: the protocol in section 1.4.
Server to database: the abstract class MatchRepository, with save(player_x, player_o, winner, reason) and recent(limit=10).
GUI to client (view model): the GUI calls client.send(message), which returns False when offline, and reads events from client.events, a thread-safe queue.

## 4. Flowchart
![Flowchart](images/flowchart.png)