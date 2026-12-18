"""Unit tests for the rules"""

import unittest

from ttt.game import Game, InvalidMove


class GameTest(unittest.TestCase):
    def setUp(self):
        self.g = Game()

    def place(self, *cells):
        for cell in cells:
            self.g.play(self.g.turn, "place", cell)

    def test_x_starts(self):
        self.assertEqual(self.g.turn, "X")

    def test_turns_alternate(self):
        self.place(0)
        self.assertEqual(self.g.turn, "O")

    def test_wrong_turn(self):
        with self.assertRaises(InvalidMove):
            self.g.play("O", "place", 0)

    def test_taken_box(self):
        self.place(0)
        with self.assertRaises(InvalidMove):
            self.place(0)

    def test_box_out_of_range(self):
        for cell in (-1, 9, None, "4", 1.5, True):
            with self.assertRaises(InvalidMove):
                self.g.play("X", "place", cell)

    def test_unknown_action(self):
        with self.assertRaises(InvalidMove):
            self.g.play("X", "explode", 0)

    def test_row_win(self):
        self.place(0, 3, 1, 4, 2)
        self.assertEqual(self.g.winner, "X")

    def test_column_win_for_o(self):
        self.place(0, 1, 3, 4, 8, 7)
        self.assertEqual(self.g.winner, "O")

    def test_diagonal_win(self):
        self.place(0, 1, 4, 2, 8)
        self.assertEqual(self.g.winner, "X")

    def test_draw(self):
        self.place(0, 1, 2, 4, 3, 5, 7, 6, 8)
        self.assertEqual(self.g.winner, "draw")

    def test_no_moves_after_game_over(self):
        self.place(0, 3, 1, 4, 2)
        with self.assertRaises(InvalidMove):
            self.g.play("O", "place", 5)


class BlockTest(unittest.TestCase):
    def setUp(self):
        self.g = Game()
        self.g.play("X", "block", 4)

    def test_block_uses_the_turn(self):
        self.assertEqual(self.g.turn, "O")
        self.assertEqual(self.g.blocks["X"], 1)

    def test_enemy_cannot_use_blocked_box(self):
        with self.assertRaises(InvalidMove):
            self.g.play("O", "place", 4)

    def test_enemy_cannot_block_a_blocked_box(self):
        with self.assertRaises(InvalidMove):
            self.g.play("O", "block", 4)

    def test_block_lasts_only_one_turn(self):
        self.g.play("O", "place", 0)
        self.g.play("X", "place", 4)
        self.assertEqual(self.g.board[4], "X")

    def test_only_two_blocks(self):
        self.g.play("O", "place", 0)
        self.g.play("X", "block", 1)
        self.g.play("O", "place", 2)
        with self.assertRaises(InvalidMove):
            self.g.play("X", "block", 3)

    def test_three_blocks_in_a_row_do_not_win(self):
        self.g.play("O", "block", 0)
        self.assertIsNone(self.g.winner)
        self.assertEqual(self.g.board, [""] * 9)

    def test_cannot_block_the_last_empty_box(self):
        g = Game()
        for cell in (0, 1, 2, 4, 3, 5, 7, 6):
            g.play(g.turn, "place", cell)
        with self.assertRaises(InvalidMove):
            g.play(g.turn, "block", 8)


class EraseTest(unittest.TestCase):
    def setUp(self):
        self.g = Game()
        self.g.play("X", "place", 0)

    def test_erase_enemy_mark(self):
        self.g.play("O", "erase", 0)
        self.assertEqual(self.g.board[0], "")
        self.assertEqual(self.g.erases["O"], 1)

    def test_erase_own_mark(self):
        self.g.play("O", "place", 1)
        self.g.play("X", "erase", 0)
        self.assertEqual(self.g.board[0], "")

    def test_cannot_erase_empty_box(self):
        with self.assertRaises(InvalidMove):
            self.g.play("O", "erase", 5)
        self.assertEqual(self.g.erases["O"], 2)

    def test_erased_box_is_closed_for_one_turn(self):
        self.g.play("O", "erase", 0)
        with self.assertRaises(InvalidMove):
            self.g.play("X", "place", 0)
        self.g.play("X", "place", 1)
        self.g.play("O", "place", 0)
        self.assertEqual(self.g.board[0], "O")

    def test_only_two_erases(self):
        self.g.play("O", "erase", 0)
        self.g.play("X", "place", 1)
        self.g.play("O", "erase", 1)
        self.g.play("X", "place", 2)
        with self.assertRaises(InvalidMove):
            self.g.play("O", "erase", 2)

    def test_illegal_move_changes_nothing(self):
        before = self.g.to_dict()
        with self.assertRaises(InvalidMove):
            self.g.play("O", "place", 0)
        self.assertEqual(self.g.to_dict(), before)


if __name__ == "__main__":
    unittest.main()
