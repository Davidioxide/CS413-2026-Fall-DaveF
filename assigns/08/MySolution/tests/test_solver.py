import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
from solver import make_stream, solutions

class SolverTests(unittest.TestCase):
    def test_first_cell_is_lazy_try(self):
        self.assertEqual(make_stream(10).event, {'event':'try','column':0,'row':0,'board':[]})
    def test_four_queens_and_done(self):
        stream, events = make_stream(4), []
        while True:
            events.append(stream.event)
            if stream.event['event']=='done': break
            try: stream=stream.tail
            except StopIteration: break
        boards=[tuple(e['board']) for e in events if e['event']=='solution']
        self.assertEqual(boards,[(1,3,0,2),(2,0,3,1)])
        self.assertEqual(sum(e['event']=='done' for e in events),1)
    def test_eight_queens_has_92_distinct_solutions(self):
        result=list(solutions(8)); self.assertEqual(len(result),92); self.assertEqual(len(set(result)),92)

if __name__=='__main__': unittest.main()
