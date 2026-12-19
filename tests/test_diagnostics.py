"""Instrumentation should not absorb unrelated paths without other evidence."""

from unittest import TestCase

from matcher import Matcher, signature


class Diagnostics(TestCase):
    def test_message_free_reporting_sites(self):
        for top in [
            "events.Reporter.capture",
            "errors.CrashHandler.record",
            "core.Guard.check",
            "app.Metrics.log",
        ]:
            with self.subTest(top=top):
                engine = Matcher()

                def assign(site, offset):
                    trace = f"StateError\nat {top}(a:{offset})\nat events.Queue.dispatch(b)\nat {site}.submit(c)"
                    return engine.assign(signature(trace), offset)[0]

                self.assertEqual(assign("app.Player", 1), assign("app.Player", 2))
                self.assertNotEqual(assign("app.Player", 3), assign("app.Tickets", 4))

    def test_ordinary_site_can_change_entrypoint(self):
        m = Matcher()
        for index, caller in enumerate(["Browser", "Widget"]):
            trace = f"RangeError\nat app.Map.zoom(a)\nat app.{caller}.open(b)"
            self.assertEqual(m.assign(signature(trace), index)[0], 1)
