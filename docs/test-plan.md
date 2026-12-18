# Test: Tic-Tac-Stop

Tests follow the interfaces: scripted clients test the server, because the client uses the server’s functions, and a stub server tests the client.

| Test type | File | Tests | Example cases | Result |
|-----------|------|-------|---------------|--------|
| Unit: game rules | `test_game.py` | 24 | Wins, draw, wrong turn, block lasts one turn, only 2 erases | Pass |
| Unit: protocol | `test_protocol.py` | 6 | Message split in two, invalid JSON, message too long | Pass |
| Database | `test_repository.py` | 3 | Newest first, data survives a restart | Pass |
| Stub-based: client | `test_client.py` | 6 | Server closes, server goes silent, nobody answers | Pass |
| Integration: server | `test_server.py` | 8 | Pairing, moves reach both players, block, erase, chat, history | Pass |
| Failure: server | `test_server.py` | 6 | Opponent disconnects, client crashes, garbage input, idle client | Pass |
| Multithreaded | `test_server.py` | 1 | 10 games (20 clients) played at the same time, all 10 results saved | Pass |
| Distributed | Manual | - | Server on one laptop, client on another, same Wi-Fi | Not yet run |

The tests are run with python -m unittest discover -t . -s tests.