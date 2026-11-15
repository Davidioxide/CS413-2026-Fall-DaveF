import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from solver import check_safe


class SafetyTests(unittest.TestCase):
    def result(self, column, board):
        calls = []
        check_safe(column, len(board), board,
                   lambda: calls.append("safe"),
                   lambda: calls.append("conflict"))
        self.assertEqual(len(calls), 1)
        return calls[0]

    def test_same_column_conflict(self):
        self.assertEqual(self.result(2, (2,)), "conflict")

    def test_left_diagonal_conflict(self):
        self.assertEqual(self.result(1, (0,)), "conflict")

    def test_right_diagonal_conflict(self):
        self.assertEqual(self.result(1, (2,)), "conflict")

    def test_safe_placement(self):
        self.assertEqual(self.result(3, (0,)), "safe")


if __name__ == "__main__":
    unittest.main()
