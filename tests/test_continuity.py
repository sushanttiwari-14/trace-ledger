"""Positive and adversarial cases for cross-release candidate lookup."""

from unittest import TestCase

from matcher import Matcher, signature


class Continuity(TestCase):
    def check(self, a, b, same):
        for first, second in [(a, b), (b, a)]:
            engine = Matcher()
            engine.assign(signature(first), 1)
            self.assertEqual(engine.assign(signature(second), 2)[0] == 1, same)

    def test_http_extension_requires_full_operation(self):
        trace = "TransportError: POST /trips/123 HTTP 429\nat async send (main.js:5:4)"
        longer = trace + "\nat retry (index.js:6:2)"
        self.check(trace, longer, True)
        for left, right in [("POST", "GET"), ("429", "403"), ("trips", "tickets")]:
            self.check(trace, longer.replace(left, right), False)
        self.check(
            trace.replace(" HTTP 429", ""), longer.replace(" HTTP 429", ""), False
        )

    def test_python_module_move_and_distinct_operations(self):
        trace = 'Error: invalid currency\nFile "cash.py", line 17, in refund\nFile "api.py", line 2, in confirm'
        self.check(trace, trace.replace("cash.py", "billing.py"), True)
        self.check(trace, trace.replace("refund", "debit"), False)

    def test_helper_requires_application_caller(self):
        old = "Failure: invalid address\nat one.Guard.check(x)\nat one.Shipping.save(y)"
        new = old.replace("one.", "two.")
        self.check(old, new, True)
        self.check(old, new.replace("Shipping", "Billing"), False)
        self.check(old, new.splitlines()[0] + "\nat two.Guard.check(x)", False)

    def test_moved_context_requires_ordered_pair(self):
        old = "Failure: coordinate outside grid\nat old.Chart.draw(x)\nat old.Layer.render(y)\nat old.Viewport.update(z)"
        new = old.replace("old.", "new.").replace("Chart.draw", "Axis.plot")
        self.check(old, new, True)
        self.check(old, new.replace("Layer.render", "Tile.paint"), False)
        a, b, c, d = new.splitlines()
        self.check(old, "\n".join([a, b, d, c]), False)
        self.check(old, new.replace("outside", "inside"), False)


class RegressionBudgets(TestCase):
    def test_weekly_pair_errors(self):
        from field_eval import ROOT, run

        for folder, wrong_limit, missed_limit in [
            ("field", 0, 0),
            ("holdout/exports", 0, 0),
            ("expedition", 0, 16),
            ("foundry", 1, 51),
        ]:
            with self.subTest(fixture=folder):
                wrong, missed = run(ROOT.parent / folder)
                self.assertLessEqual(wrong, wrong_limit)
                self.assertLessEqual(missed, missed_limit)
