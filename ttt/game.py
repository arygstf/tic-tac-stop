"""The rules of the game. No sockets, no GUI.

Cells are numbered like this:
     0 | 1 | 2
    ---+---+---
     3 | 4 | 5
    ---+---+---
     6 | 7 | 8
"""

WIN_LINES = [
    (0, 1, 2), (3, 4, 5), (6, 7, 8),  # rows
    (0, 3, 6), (1, 4, 7), (2, 5, 8),  # columns
    (0, 4, 8), (2, 4, 6),             # diagonals
]

BLOCKS_PER_PLAYER = 5
ERASES_PER_PLAYER = 4


class InvalidMove(Exception):
    """A move that breaks the rules. The message is shown to the player."""


class Game:
    def __init__(self):
        self.board = [""] * 9        # each cell is "", "X" or "O"
        self.turn = "X"              # X always starts
        self.closed = None           # the one cell nobody can use this turn
        self.closed_by = None        # why it is closed: "block" or "erase"
        self.blocks = {"X": BLOCKS_PER_PLAYER, "O": BLOCKS_PER_PLAYER}
        self.erases = {"X": ERASES_PER_PLAYER, "O": ERASES_PER_PLAYER}
        self.winner = None           # None while playing, then "X", "O" or "draw"

    def play(self, player, action, cell):
        """Validate and apply one turn. Raises InvalidMove and changes nothing
        if the move is not allowed."""
        if self.winner:
            raise InvalidMove("The game is already over.")
        if player != self.turn:
            raise InvalidMove("It is not your turn.")
        if type(cell) is not int or not 0 <= cell <= 8:
            raise InvalidMove("That box does not exist.")

        if action == "place":
            self._check_free(cell)
            self.board[cell] = player
            new_closed = (None, None)
        elif action == "block":
            if self.blocks[player] == 0:
                raise InvalidMove("You have no blocks left.")
            self._check_free(cell)
            if self.board.count("") < 2:
                raise InvalidMove("You cannot block the last empty box.")
            self.blocks[player] -= 1
            new_closed = (cell, "block")
        elif action == "erase":
            if self.erases[player] == 0:
                raise InvalidMove("You have no erases left.")
            if self.board[cell] == "":
                raise InvalidMove("There is nothing to erase in that box.")
            self.erases[player] -= 1
            self.board[cell] = ""
            new_closed = (cell, "erase")
        else:
            raise InvalidMove("Unknown action.")

        # A closed box lasts for one turn, so the old one opens now.
        self.closed, self.closed_by = new_closed
        self.winner = self._find_winner()
        if not self.winner:
            self.turn = "O" if player == "X" else "X"

    def _check_free(self, cell):
        if self.board[cell] != "":
            raise InvalidMove("That box is already taken.")
        if cell == self.closed:
            raise InvalidMove("That box is closed for this turn.")

    def _find_winner(self):
        for a, b, c in WIN_LINES:
            if self.board[a] and self.board[a] == self.board[b] == self.board[c]:
                return self.board[a]
        if "" not in self.board:
            return "draw"
        return None

    def to_dict(self):
        return {
            "board": list(self.board), "turn": self.turn,
            "closed": self.closed, "closed_by": self.closed_by,
            "blocks": dict(self.blocks), "erases": dict(self.erases),
            "winner": self.winner,
        }
