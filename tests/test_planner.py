import math
import unittest
from retry_planner import Outcome, Policy, decide


class RetryTests(unittest.TestCase):
    def setUp(self):
        self.policy = Policy(max_attempts=5, base_delay=1, max_delay=4)

    def plan(self, outcome=Outcome.TRANSIENT, **kw):
        args = {'attempts': 1, 'idempotent': True, 'elapsed': 0, 'deadline': 100, 'policy': self.policy}
        args.update(kw)
        return decide(outcome, **args)

    def test_exponential_and_cap(self):
        self.assertEqual([self.plan(attempts=x).delay for x in (1, 2, 3, 4)], [1, 2, 4, 4])

    def test_rate_limit_honors_minimum_above_cap(self):
        self.assertEqual(self.plan(Outcome.RATE_LIMIT, retry_after=8).delay, 8)

    def test_rate_limit_deadline(self):
        self.assertEqual(self.plan(Outcome.RATE_LIMIT, retry_after=8, deadline=8).reason, 'deadline_exhausted')

    def test_non_idempotent_needs_reconcile(self):
        self.assertEqual(self.plan(idempotent=False).action, 'reconcile')

    def test_unknown_never_retry(self):
        self.assertEqual(self.plan(Outcome.UNKNOWN).action, 'reconcile')

    def test_permanent(self):
        self.assertEqual(self.plan(Outcome.PERMANENT).reason, 'permanent_failure')

    def test_attempt_limit_includes_first(self):
        self.assertEqual(self.plan(attempts=5).reason, 'attempt_limit')

    def test_exact_deadline_is_exhausted(self):
        self.assertEqual(self.plan(deadline=1).reason, 'deadline_exhausted')

    def test_invalid_inputs(self):
        for vals in ({'attempts': 0}, {'attempts': True}, {'idempotent': 1}, {'deadline': math.inf}, {'retry_after': -1}):
            with self.subTest(vals=vals), self.assertRaises(ValueError):
                self.plan(**vals)

    def test_bad_policy(self):
        for opts in ({'max_attempts': 0}, {'base_delay': 5, 'max_delay': 1}, {'max_delay': math.nan}):
            with self.subTest(opts=opts), self.assertRaises(ValueError):
                Policy(**opts)

    def test_huge_attempt_does_not_overflow(self):
        result = self.plan(attempts=5000, policy=Policy(max_attempts=5001))
        self.assertEqual(result.delay, 30)

    def test_retry_after_ignored_for_other_failure_types(self):
        self.assertEqual(self.plan(retry_after=20).delay, 1)
