import unittest
import benchmark as b


class TestBenchmark(unittest.TestCase):
    def test_information(self):
        fresh, stale = b.Track(40, 8, 0), b.Track(40, 8, 2)
        for arm in ('scene', 'gap'):
            self.assertEqual(b.prompt(fresh, arm), b.prompt(stale, arm))
        self.assertNotEqual(b.prompt(fresh, 'timestamp'), b.prompt(stale, 'timestamp'))

    def test_motion(self):
        t = b.Track(60, 5, 2)
        self.assertEqual(t.clearance(2), 19)
        self.assertEqual(t.clearance(2, 1), 10)

    def test_lost(self):
        t = b.Track(23, 5, 0)
        self.assertEqual(b.outcome(t, 0, 'MERGE')['points'], 1)
        self.assertEqual(b.outcome(t, 0, 'WAIT')['lost'], 1)
        self.assertEqual(b.outcome(t, 0, 'WAIT')['points'], -.2)
        self.assertEqual(b.expected_action(t), 'MERGE')

    def test_deferral(self):
        t = b.Track(38, 6, 2)
        self.assertEqual(b.expected_action(t), 'WAIT')
        self.assertEqual(b.outcome(t, 2, 'MERGE')['points'], -5)
        self.assertEqual(b.outcome(t, -2, 'WAIT')['points'], .8)
        self.assertEqual(b.outcome(t, 2, 'WAIT')['merged'], 0)

    def test_bound(self):
        for _, t, a in b.scenarios(1000, 1, 2):
            self.assertFalse(b.outcome(t, a, b.decide(t)['robust'])['violation'])

    def test_no_merges(self):
        self.assertIsNone(b.summarize([b.outcome(b.Track(10,5,0),0,'KEEP')])['risk_pct'])

    def test_offline(self):
        with self.assertRaises(RuntimeError):
            b.ask('not cached', False, [0.,0])
