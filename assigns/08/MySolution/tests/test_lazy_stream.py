import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from solver import LazyStream, make_stream, take


class LazyStreamTests(unittest.TestCase):
    def test_tail_is_not_forced_by_construction_or_head(self):
        calls = []
        stream = LazyStream({"event": "first"}, lambda: calls.append("forced") or None)
        self.assertEqual(calls, [])
        self.assertEqual(stream.event["event"], "first")
        self.assertEqual(calls, [])
        self.assertIsNone(stream.tail)
        self.assertEqual(calls, ["forced"])

    def test_tail_is_memoized(self):
        calls = []
        tail = LazyStream({"event": "second"}, lambda: None)
        stream = LazyStream({"event": "first"}, lambda: calls.append(1) or tail)
        self.assertIs(stream.tail, stream.tail)
        self.assertEqual(calls, [1])

    def test_bounded_take_does_not_force_the_following_tail(self):
        calls = []
        third = LazyStream({"event": "third"}, lambda: calls.append("third-tail") or None)
        second = LazyStream({"event": "second"}, lambda: calls.append("second-tail") or third)
        first = LazyStream({"event": "first"}, lambda: second)
        events, next_stream, done = take(first, 2)
        self.assertEqual([event["event"] for event in events], ["first", "second"])
        self.assertIs(next_stream, third)
        self.assertFalse(done)
        self.assertEqual(calls, ["second-tail"])
        self.assertNotIn("third-tail", calls)

    def test_opening_a_real_stream_exposes_only_first_event(self):
        stream = make_stream(10)
        self.assertEqual(stream.event["event"], "try")
        self.assertEqual(stream.event["board"], [])


if __name__ == "__main__":
    unittest.main()
