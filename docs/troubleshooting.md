# Troubleshooting: Tic-Tac-Stop

| Situation | How it is detected | What happens |
|-----------|--------------------|--------------|
| A player closes the window or crashes | The server's `recv()` returns no data or raises `OSError` | The `finally` block removes the player, closes the socket and gives the opponent the win |
| A client goes silent | No data for 20 s (the client normally pings every 5 s) | The server's socket timeout fires and the same cleanup runs |
| A client sends garbage | `LineDecoder` raises `ProtocolError` | Only that connection is closed |
| The server stops | The client's `recv()` ends, or nothing arrives for 15 s | The GUI shows that the server is not reachable, and the client retries after 1, 2, 4, 8 and 15 s |
| The server stays down | All retries fail | The GUI says so and shows a **Reconnect** button |
| Text was typed but not sent | `send()` returns `False` while offline | The chat box is cleared only after a successful send, so the text is kept |