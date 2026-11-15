import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from solver import make_stream


def collect(size):
    current = make_stream(size)
    events = []
    while True:
        events.append(current.event)
        if current.event["event"] == "done":
            return events
        current = current.tail


class EventTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events = collect(4)

    def test_every_required_event_kind_occurs(self):
        kinds = {event["event"] for event in self.events}
        self.assertEqual(kinds, {"try", "place", "reject", "backtrack", "solution", "done"})

    def test_event_snapshots_and_coordinates(self):
        first_try = self.events[0]
        self.assertEqual(first_try, {"event": "try", "column": 0, "row": 0, "board": []})
        first_place = next(event for event in self.events if event["event"] == "place")
        self.assertEqual(first_place["column"], 0)
        self.assertEqual(first_place["row"], 0)
        self.assertEqual(first_place["board"], [0])

        for event in self.events:
            if event["event"] in {"try", "place", "reject", "backtrack"}:
                self.assertIsInstance(event["column"], int)
                self.assertIsInstance(event["row"], int)
                self.assertIsInstance(event["board"], list)
            elif event["event"] == "solution":
                self.assertEqual(len(event["board"]), 4)

    def test_done_is_exactly_once_and_last(self):
        done = [event for event in self.events if event["event"] == "done"]
        self.assertEqual(len(done), 1)
        self.assertEqual(self.events[-1]["event"], "done")

    def test_solutions_are_valid_and_deterministic(self):
        boards = [tuple(event["board"]) for event in self.events if event["event"] == "solution"]
        self.assertEqual(boards, [(1, 3, 0, 2), (2, 0, 3, 1)])
        for board in boards:
            self.assertEqual(len(set(board)), 4)
            for row, column in enumerate(board):
                for other_row, other_column in enumerate(board[:row]):
                    self.assertNotEqual(abs(row - other_row), abs(column - other_column))


if __name__ == "__main__":
    unittest.main()
