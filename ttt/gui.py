"""GUI component. It only draws things and forwards clicks to GameClient"""

import queue
import tkinter as tk

from .client import GameClient

BG, PANEL, LINE = "#D7D4D4", "#EBEBEB", "#FFFFFF"
TEXT, MUTED, ACCENT = "#000000", "#26961C", "#FFFFFF"
COLORS = {"X": "#F55454", "O": "#4193F0"}
SIZE = 360
CELL = SIZE // 3
FONT = "Helvetica"


class FlatButton(tk.Label):
    """A Label that acts as a button (macOS ignores colours on tk.Button)."""

    def __init__(self, master, text, command, **kwargs):
        super().__init__(master, text=text, bg=PANEL, fg=TEXT, padx=12, pady=7,
                         font=(FONT, 11, "bold"), cursor="hand2", **kwargs)
        self.bind("<Button-1>", lambda e: command())

    def set_active(self, active):
        self.config(bg=ACCENT if active else PANEL)


class App:
    def __init__(self, root, host="127.0.0.1", port=5555):
        self.root = root
        self.client = None
        root.title("Tic-Tac-Stop")
        root.configure(bg=BG)
        root.resizable(False, False)
        root.protocol("WM_DELETE_WINDOW", self.quit)
        self._build_login(host, port)
        self._build_game()
        self._reset_game()
        self.login.pack(padx=50, pady=40)
        self._poll()

    # layout

    def _build_login(self, host, port):
        f = self.login = tk.Frame(self.root, bg=BG)
        tk.Label(f, text="Tic-Tac-Stop", bg=BG, fg=TEXT,
                 font=(FONT, 24, "bold")).pack(pady=(0, 24))
        self.entries = {}
        for label, default in [("Your name", ""), ("Server address", host), ("Port", str(port))]:
            tk.Label(f, text=label, bg=BG, fg=TEXT, anchor="w").pack(fill="x")
            e = tk.Entry(f, width=24, bg=PANEL, fg=TEXT, insertbackground=TEXT,
                         relief="flat", font=(FONT, 13))
            e.insert(0, default)
            e.pack(ipady=6, pady=(3, 14))
            e.bind("<Return>", lambda ev: self.connect())
            self.entries[label] = e
        b = FlatButton(f, "Play", self.connect)
        b.set_active(True)
        b.pack(fill="x", pady=(8, 8))
        self.login_error = tk.Label(f, text="", bg=BG, fg=COLORS["X"])
        self.login_error.pack()
        self.entries["Your name"].focus_set()

    def _build_game(self):
        f = self.game_frame = tk.Frame(self.root, bg=BG, padx=20, pady=16)
        left = tk.Frame(f, bg=BG)
        left.pack(side="left")
        self.players_label = tk.Label(left, bg=BG, fg=TEXT, font=(FONT, 12))
        self.players_label.pack()
        self.status = tk.Label(left, bg=BG, fg=TEXT, font=(FONT, 16, "bold"),
                               width=28, height=2, wraplength=SIZE)
        self.status.pack()
        self.canvas = tk.Canvas(left, width=SIZE, height=SIZE, bg=PANEL,
                                highlightthickness=0)
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self.on_click)
        row = tk.Frame(left, bg=BG, pady=12)
        row.pack()
        self.action_buttons = {}
        for action in ("place", "block", "erase"):
            b = FlatButton(row, "", lambda a=action: self.select(a), width=9)
            b.pack(side="left", padx=4)
            self.action_buttons[action] = b
        self.message = tk.Label(left, bg=BG, fg=COLORS["X"], height=2, wraplength=SIZE)
        self.message.pack()
        bottom = tk.Frame(left, bg=BG)
        bottom.pack()
        self.again = FlatButton(bottom, "Play again", self.play_again, width=11)
        self.again.pack(side="left", padx=4)
        FlatButton(bottom, "Match history", self.ask_history, width=11).pack(side="left", padx=4)
        self.retry = FlatButton(bottom, "Reconnect", self.reconnect, width=11)

        right = tk.Frame(f, bg=BG, padx=20)
        right.pack(side="left", fill="y")
        tk.Label(right, text="Chat", bg=BG, fg=TEXT, font=(FONT, 14, "bold"),
                 anchor="w").pack(fill="x", pady=(0, 8))
        self.chat_log = tk.Text(right, width=28, height=24, bg=PANEL, fg=TEXT,
                                relief="flat", padx=10, pady=8, wrap="word",
                                state="disabled", font=(FONT, 11))
        self.chat_log.pack()
        self.chat_log.tag_config("system", foreground=TEXT)
        self.chat_entry = tk.Entry(right, bg=PANEL, fg=TEXT, insertbackground=TEXT,
                                   relief="flat", font=(FONT, 12))
        self.chat_entry.pack(fill="x", ipady=7, pady=(8, 6))
        self.chat_entry.bind("<Return>", lambda e: self.send_chat())
        b = FlatButton(right, "Send", self.send_chat)
        b.set_active(True)
        b.pack(fill="x")

    def _reset_game(self):
        self.me = self.opponent = None
        self.state = None
        self.playing = False
        self.action = "place"

    # things the user does

    def connect(self):
        if self.client:
            return
        name = self.entries["Your name"].get().strip()[:20]
        host = self.entries["Server address"].get().strip()
        port = self.entries["Port"].get().strip()
        if not name or name.lower() == "draw":
            self.login_error.config(text="Please enter a name.")
            return
        if not host or not port.isdecimal() or not 0 < int(port) < 65536:
            self.login_error.config(text="Please check the server address and port.")
            return
        self.name, self.host, self.port = name, host, int(port)
        self.login.pack_forget()
        self.game_frame.pack()
        self.reconnect()

    def reconnect(self):
        if self.client:
            self.client.close()
        self.retry.pack_forget()
        self.status.config(text="Connecting...")
        self.client = GameClient(self.host, self.port, self.name)
        self.client.start()
        self.draw()

    def select(self, action):
        self.action = action
        self.message.config(text="")
        self.draw()

    def on_click(self, event):
        if not self.playing:
            return
        col, row = event.x // CELL, event.y // CELL
        if 0 <= col < 3 and 0 <= row < 3:
            self.message.config(text="")
            self.client.send({"cmd": "move", "action": self.action, "cell": row * 3 + col})

    def send_chat(self):
        text = self.chat_entry.get().strip()
        if not text:
            return
        if not self.playing:
            self.message.config(text="You can chat once a game is running.")
        elif self.client.send({"cmd": "chat", "text": text}):
            self.chat_entry.delete(0, "end")  # only cleared if it was really sent

    def play_again(self):
        if not self.playing and self.client and self.client.send({"cmd": "find"}):
            self._reset_game()
            self.message.config(text="")
            self.draw()

    def ask_history(self):
        if not (self.client and self.client.send({"cmd": "history"})):
            self.message.config(text="Match history needs a connection to the server.")

    def quit(self):
        if self.client:
            self.client.close()
        self.root.destroy()

    # things the server says

    def _poll(self):
        # widgets. It fills a queue, and this method empties it on the GUI thread.
        if self.client:
            try:
                while True:
                    self.handle(self.client.events.get_nowait())
            except queue.Empty:
                pass
        self.root.after(50, self._poll)

    def handle(self, e):
        kind = e.get("event")
        if kind == "connected":
            self.retry.pack_forget()
            self.message.config(text="")
            self.status.config(text="Connected")
        elif kind == "offline":
            if self.playing:
                self._log("Connection lost. That game has ended.")
            self._reset_game()
            self.status.config(text="The game server is not reachable.")
            self.message.config(text=f"Retrying in {e['retry_in']} s...")
        elif kind == "gave_up":
            self._reset_game()
            self.status.config(text="Could not reach the server.")
            self.message.config(text="Check that it is running, then press Reconnect.")
            self.retry.pack(side="left", padx=4)
        elif kind == "waiting":
            self._reset_game()
            self.status.config(text="Waiting for another player...")
        elif kind == "start":
            self._reset_game()
            self.me, self.opponent, self.playing = e["you"], e["opponent"], True
            self._log(f"New game against {self.opponent}.")
        elif kind == "state":
            self.state = e
            self.action = "place"
            if not e["winner"]:
                mine = e["turn"] == self.me
                self.status.config(text="Your turn" if mine else f"{self.opponent}'s turn")
            self.message.config(text="")
        elif kind == "game_over":
            self.playing = False
            if e["winner"] == "draw":
                text = "It's a draw."
            elif e["winner"] == self.me:
                text = ("Opponent disconnected. You win!" if e["reason"] == "disconnect"
                        else "You win!")
            else:
                text = f"{self.opponent} wins."
            self.status.config(text=text)
            self._log(text)
        elif kind == "chat":
            self._log(f"{e['from']}: {e['text']}", system=False)
        elif kind == "history":
            self.show_history(e["matches"])
        elif kind == "error":
            self.message.config(text=e["message"])
        self.draw()

    def _log(self, text, system=True):
        self.chat_log.config(state="normal")
        self.chat_log.insert("end", text + "\n", ("system",) if system else ())
        self.chat_log.config(state="disabled")
        self.chat_log.see("end")

    def show_history(self, matches):
        win = self.history_window = tk.Toplevel(self.root, bg=BG, padx=20, pady=16)
        win.title("Match history")
        tk.Label(win, text="Last 10 matches", bg=BG, fg=TEXT,
                 font=(FONT, 14, "bold")).pack(anchor="w", pady=(0, 10))
        if not matches:
            tk.Label(win, text="No matches yet.", bg=BG, fg=TEXT).pack(anchor="w")
        for m in matches:
            if m["winner"] == "draw":
                result = "draw"
            else:
                result = f"{m['winner']} won"
                if m["reason"] == "disconnect":
                    result += " (opponent disconnected)"
            tk.Label(win, text=f"{m['played_at']}   {m['player_x']} vs {m['player_o']}   {result}",
                     bg=BG, fg=TEXT, font=(FONT, 11)).pack(anchor="w", pady=2)

    # drawing

    def draw(self):
        s = self.state
        if self.me:
            self.players_label.config(text=f"You ({self.me})  vs  {self.opponent}")
        else:
            self.players_label.config(text=getattr(self, "name", ""))
        left = {"block": "", "erase": ""}
        if s and self.me:
            left = {"block": f" ({s['blocks'][self.me]})", "erase": f" ({s['erases'][self.me]})"}
        for action, b in self.action_buttons.items():
            b.config(text=action.capitalize() + left.get(action, ""))
            b.set_active(action == self.action)

        c = self.canvas
        c.delete("all")
        for i in (1, 2):
            c.create_line(i * CELL, 12, i * CELL, SIZE - 12, fill=LINE, width=3)
            c.create_line(12, i * CELL, SIZE - 12, i * CELL, fill=LINE, width=3)
        if not s:
            return
        p, w = 32, 9
        for i, mark in enumerate(s["board"]):
            x, y = (i % 3) * CELL, (i // 3) * CELL
            if mark == "X":
                style = {"fill": COLORS["X"], "width": w, "capstyle": "round"}
                c.create_line(x + p, y + p, x + CELL - p, y + CELL - p, **style)
                c.create_line(x + p, y + CELL - p, x + CELL - p, y + p, **style)
            elif mark == "O":
                c.create_oval(x + p, y + p, x + CELL - p, y + CELL - p,
                              outline=COLORS["O"], width=w)
            elif i == s["closed"] and not s["winner"]:
                c.create_rectangle(x + 10, y + 10, x + CELL - 10, y + CELL - 10,
                                   outline=MUTED, dash=(4, 4))
                c.create_line(x + p, y + CELL // 2, x + CELL - p, y + CELL // 2,
                              fill=MUTED, width=w, capstyle="round")
                label = "blocked" if s["closed_by"] == "block" else "just erased"
                c.create_text(x + CELL // 2, y + CELL - 26, text=label,
                              fill=TEXT, font=(FONT, 9))


def main(host="127.0.0.1", port=5555):
    root = tk.Tk()
    App(root, host, port)
    root.mainloop()
