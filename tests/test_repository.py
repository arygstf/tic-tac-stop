"""Tests for the database component."""

import os
import tempfile
import unittest

from ttt.repository import SqliteMatchRepository


class RepositoryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "test.db")
        self.repo = SqliteMatchRepository(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_empty(self):
        self.assertEqual(self.repo.recent(), [])

    def test_newest_first(self):
        self.repo.save("Ana", "Budi", "Ana", "line")
        self.repo.save("Ana", "Budi", "draw", "draw")
        self.assertEqual([m["winner"] for m in self.repo.recent()], ["draw", "Ana"])

    def test_survives_a_restart(self):
        self.repo.save("Ana", "Budi", "Budi", "line")
        again = SqliteMatchRepository(self.path)
        self.assertEqual(again.recent()[0]["winner"], "Budi")


if __name__ == "__main__":
    unittest.main()
