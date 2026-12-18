# Protocol: Tic-Tac-Stop

Messages are JSON objects over TCP, one per line, UTF-8, at most 8,192 bytes per line

| Direction | Message | Example | Meaning |
|-----------|---------|---------|---------|
| Client → server | `join` | `{"cmd":"join","name":"Ana"}` | Enter with a name and look for an opponent |
| Client → server | `find` | `{"cmd":"find"}` | Look for a new opponent (Play again) |
| Client → server | `move` | `{"cmd":"move","action":"block","cell":4}` | `place`, `block` or `erase` on box 0–8 |
| Client → server | `chat` | `{"cmd":"chat","text":"gg"}` | Message for the current game |
| Client → server | `history` | `{"cmd":"history"}` | Ask for recent matches |
| Client → server | `ping` | `{"cmd":"ping"}` | Heartbeat, every 5 s |
| Server → client | `waiting` | `{"event":"waiting"}` | No opponent yet |
| Server → client | `start` | `{"event":"start","you":"X","opponent":"Budi"}` | A game has begun |
| Server → client | `state` | `{"event":"state","board":[...],"turn":"O",...}` | Full game state, sent after every valid move |
| Server → client | `game_over` | `{"event":"game_over","winner":"X","reason":"line"}` | Reason is `line`, `draw` or `disconnect` |
| Server → client | `chat` | `{"event":"chat","from":"Ana","text":"gg"}` | Chat, sent to both players |
| Server → client | `history` | `{"event":"history","matches":[...]}` | Recent results |
| Server → client | `error` | `{"event":"error","message":"It is not your turn."}` | Request refused, nothing changed |
| Server → client | `pong` | `{"event":"pong"}` | Heartbeat reply |

An unknown command gets an error. A line that is not valid JSON closes that client's connection and affects nobody else.