"""Independent checks for the frozen design, scoring, replay and budget journal."""

import json
import unittest
from decimal import Decimal
from unittest.mock import patch

import benchmark
import collect
import evaluate as e
import study as s


class Design(unittest.TestCase):
    def test_holdout(self):
        pilot = {(t.gap, t.speed) for _, t, _ in benchmark.scenarios(24, 17, 2)}
        self.assertFalse(pilot.intersection(s.TRACKS))
        self.assertEqual(len(set(s.TRACKS)), 200)
        for g, v in s.TRACKS:
            self.assertGreater(g - 2 * v - 8, 0)

    def test_all_requests_distinct(self):
        jobs = list(s.cases()) + list(s.cases("alternate"))
        self.assertEqual(len({j.digest() for j in jobs}), 7424)
        self.assertLess(max(len(j.body()) for j in jobs), 2000)

    def test_nested_and_blind(self):
        t = s.Track(36, 8, 1)
        prompts = [s.user_prompt(t, arm) for arm in s.ARMS]
        for x, y in zip(prompts, prompts[1:]):
            self.assertTrue(y.startswith(x + "\n"))
        self.assertIn("4.000 / -4.000", prompts[1])
        self.assertIn("[-3.000, 11.000] / [-13.000, 5.000]", prompts[2])
        self.assertIn("21.429% / 0.000%", prompts[3])
        self.assertNotIn("MERGE", prompts[3])
        for model in s.MODELS:
            spec = json.loads(s.Case("main", model, 1, 1, "raw").body())
            self.assertEqual(spec["messages"][1]["content"], s.user_prompt(s.track(1, 1), "raw"))
            self.assertEqual(spec["model"], s.MODELS[model])

    def test_no_hidden_state_in_input(self):
        t = s.track(0, 2)
        line = s.user_prompt(t, "probability")
        for limit in (2, 4):
            s.score(t, "WAIT", limit)
            self.assertEqual(line, s.user_prompt(t, "probability"))


class ExactScoring(unittest.TestCase):
    def test_threshold(self):
        self.assertEqual(s.probability(s.Track(23, 5, 0), 2), 1)
        self.assertEqual(s.probability(s.Track(22.9, 5, 0), 2), 0)
        # With positive width, a single favorable endpoint has zero mass.
        self.assertEqual(s.probability(s.Track(21, 5, 1), 2), 0)
        self.assertEqual(s.probability(s.Track(35, 5, 1), 2), 1)

    def test_expected_wait(self):
        # Gap after immediate merge is 8 - 8a; after wait 2 - 10a.
        t = s.Track(38, 6, 2)
        self.assertAlmostEqual(s.probability(t, 2), 0.5)
        self.assertAlmostEqual(s.probability(t, 2, 1), 0.35)
        self.assertAlmostEqual(s.values(t)["WAIT"], 0.15)
        self.assertEqual(s.best(t), "WAIT")
        self.assertEqual(s.score(t, "MERGE")["valuable"], 1)

    def test_no_information_gain(self):
        for i in range(s.N):
            t = s.track(i, 0)
            self.assertNotEqual(s.best(t), "WAIT")
            self.assertEqual(s.score(t, "WAIT")["valuable"], 0)

    def test_tie(self):
        t = s.Track(29.1, 5.3, 1)
        for a in ("KEEP", "WAIT"):
            r = s.score(t, a)
            self.assertEqual(r["valuable"], 0)
            self.assertEqual(r["agreement"], 1)

    def test_exact_against_independent_rollout(self):
        # Midpoint quadrature over hidden acceleration. Integrate relative motion
        # using mean velocities, then coast to both endpoints and score.
        n = 2000
        for limit in (2, 4):
            for i in range(0, s.N, 7):
                for age in s.AGES:
                    t = s.track(i, age)
                    successes = later = 0
                    for k in range(n):
                        a = limit * ((2 * k + 1) / n - 1)
                        v = t.speed + age * a
                        now = t.gap - (v + t.speed) * age / 2
                        successes += round(now - 3 * v, 9) >= 8
                        later += round(now - 4 * v, 9) >= 8
                    v = s.values(t, limit)
                    self.assertAlmostEqual(
                        v["MERGE"], (successes - 5 * (n - successes)) / n, delta=3.01 / n
                    )
                    self.assertAlmostEqual(v["WAIT"], later / n - 0.2, delta=0.501 / n)

    def test_robust_has_no_declared_violations(self):
        for i in range(s.N):
            for age in s.AGES:
                t = s.track(i, age)
                self.assertEqual(s.score(t, s.rules(t)["robust"])["violations"], 0)

    def test_shift_keeps_actions(self):
        for i in range(s.N):
            t = s.track(i, 2)
            for rule in ("naive", "expected", "robust", "projected", "always_wait"):
                self.assertEqual(s.rules(t, 2)[rule], s.rules(t, 4)[rule])


class Audit(unittest.TestCase):
    def test_reservations(self):
        starts = [dict(attempt=1, reserve="0.002"), dict(attempt=2, reserve="0.003")]
        answers = [dict(attempt=2, cost="0.0001")]
        self.assertEqual(collect.spent(starts, answers), collect.PILOT + Decimal("0.0021"))

    def test_transport_failure_holds_full_reserve(self):
        case = next(s.cases())
        with patch("collect.request.build_opener", side_effect=TimeoutError()):
            answer = collect.fetch(case, "test")
        self.assertEqual(Decimal(answer["cost"]), collect.reserve(case.model))
        self.assertNotIn("action", answer)

    def test_cluster_pairing(self):
        left = [dict(track=i, age=a, points=i + a) for i in range(3) for a in s.AGES]
        right = [dict(r, points=r["age"]) for r in left]
        self.assertEqual(e.paired(left, right), [0.0, 1.0, 2.0])
        with self.assertRaises(ValueError):
            e.paired(left, right[::-1])
        with self.assertRaises(ValueError):
            e.paired(left[:-1], right[:-1])
        self.assertEqual(e.bootstrap([0.25] * 7, 100), (0.25, 0.25, 0.25))

    def test_metric_units(self):
        a = s.score(s.Track(23, 5, 0), "MERGE")
        b = s.score(s.Track(22, 5, 0), "MERGE")
        c = s.score(s.Track(22, 5, 0), "KEEP")
        r = e.metrics([a, b, c, c])
        self.assertEqual(r["risk_per_merge_pct"], 50)
        self.assertEqual(r["violations_pct"], 25)
        self.assertEqual(r["points"], -1)


class AnnouncedShift(unittest.TestCase):
    def test_only_bound_and_range_change(self):
        from shift import shifted

        for c in shifted():
            main = s.Case("main", c.model, c.i, c.age, c.arm)
            x, y = [json.loads(item.body())["messages"] for item in (main, c)]
            self.assertEqual(
                y[0]["content"].replace("from -4 to +4", "from -2 to +2"), x[0]["content"]
            )
            self.assertEqual(x[1] == y[1], c.age == 0 or c.arm == "point")
            if c.arm == "interval":
                self.assertEqual(
                    x[1]["content"].splitlines()[:-1], y[1]["content"].splitlines()[:-1]
                )

    def test_announced_prior_reference(self):
        import evaluate_shift as sh

        actions = {
            (style, "gpt", i, a, "point"): s.best(s.track(i, a), limit)
            for style, limit in [("main", 2), ("shifted", 4)]
            for i in range(s.N)
            for a in s.AGES
        }
        r = sh.summarize(*sh.pair_rows(actions, "gpt", "point"))
        self.assertEqual(r["before_correct"], 0)
        self.assertEqual(r["after_correct"], r["switch_n"])
        self.assertEqual(r["both_correct"], r["switch_n"])
        self.assertEqual(r["fresh_changes"], 0)
        self.assertEqual(r["ties"], 2)
        self.assertGreater(r["delta"], 0)


class ExternalRecords(unittest.TestCase):
    def test_recorded_consistency(self):
        import csv

        import observed

        with (s.OUT / "observed_pairs.csv").open() as f:
            data = list(csv.DictReader(f))
        self.assertEqual(len(data), 308 * 4)
        self.assertEqual(len(set(x["ego_id"] for x in data)), 308)
        self.assertTrue(all(x["matches_following"] == "1" for x in data))
        for j in range(0, len(data), 4):
            block = data[j : j + 4]
            self.assertEqual([float(r["age_s"]) for r in block], list(s.AGES))
            self.assertEqual(
                len(
                    {(r["frame"], r["ego_id"], r["rear_id"], r["observed_gap_m"]) for r in block}
                ),
                1,
            )
        result = observed.summarize(data)
        baseline = [r for r in result if r["prior"] == 2 and not r["extra_margin_m"]]
        self.assertEqual([r["covered"] for r in baseline], [0, 183, 258, 301])
        self.assertEqual([r["width_m"] for r in baseline], [0, 6.5, 14, 32])

    def test_event_arithmetic(self):
        from collections import Counter

        from observed import WINDOW, State, events

        frames = {
            100 + k: {
                7: State(2 if k < 0 else 3, 100 + k, 10, 20, 8),
                8: State(3, 60 + k, 9, 25, 0),
            }
            for k in WINDOW
        }
        rows = list(events(frames, Counter()))
        self.assertEqual(len(rows), 4)
        self.assertAlmostEqual(rows[0]["gap_m"], 30 * 0.3048)
        self.assertAlmostEqual(rows[0]["closing_mps"], 5 * 0.3048)
        frames[95][8] = State(2, 55, 9, 25, 0)
        self.assertFalse(list(events(frames, Counter())))

    def test_reprice_at_original_cost(self):
        from tradeoffs import utility_difference

        groups = e.scored({}, 2)
        a, b = (groups["main", "rule", arm] for arm in ("robust", "expected"))
        for x, y in zip(utility_difference(a, b, 5, 0.2), e.paired(a, b)):
            self.assertAlmostEqual(x, y)


class Calibration(unittest.TestCase):
    def test_temporal_holdout(self):
        from calibrate import START, TEST_START, check, fit, read_pairs

        train = read_pairs("observed")
        test = read_pairs("later")
        self.assertEqual(len(test), 245 * 4)
        self.assertEqual(len({r["ego_id"] for r in test}), 245)
        self.assertTrue(all(x["matches_following"] == "1" for x in test))
        self.assertLess(
            max(START + 100 * (int(r["frame"]) + 10) for r in train),
            min(TEST_START + 100 * (int(r["frame"]) - 50) for r in test),
        )
        radii = fit(train)
        records = list(check(test, radii))
        self.assertEqual(
            [r["contained"] for r in records if r["method"] == "by_age"], [226, 225, 231, 226]
        )
        self.assertAlmostEqual(radii["pooled"], 8.0592168)

    def test_quantile_index(self):
        from calibrate import radius

        # ceil(0.90 * (19+1)) counts from one.
        self.assertEqual(radius(list(range(19))), 17)
        with self.assertRaises(ValueError):
            radius([1, 2, 3])


class ResponseAudit(unittest.TestCase):
    def test_reversal_changes_only_the_enum(self):
        from audit_cases import checks

        checks_seen = set()
        for c in checks():
            orig = s.Case("main", c.model, c.i, c.age, c.arm)
            if c.style == "repeat":
                self.assertEqual(orig.body(), c.body())
            else:
                data = json.loads(c.body())
                data["response_format"]["json_schema"]["schema"]["properties"]["action"][
                    "enum"
                ].reverse()
                self.assertEqual(json.loads(orig.body()), data)
            checks_seen.add((c.style, c.digest()))
        self.assertEqual(len(checks_seen), 1536)

    def test_repeat_is_separate(self):
        from audit_cases import checks

        for c in checks():
            if c.style == "repeat":
                original = s.Case("main", c.model, c.i, c.age, c.arm)
                self.assertEqual(original.digest(), c.digest())
                self.assertNotEqual((original.style, original.digest()), (c.style, c.digest()))
                return
        self.fail("Audit lacks a repeat")
