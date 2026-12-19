import unittest
from matcher import Matcher, signature


class Edges(unittest.TestCase):
    def pair(self, a, b, same):
        for x, y in ((a, b), (b, a)):
            m = Matcher()
            m.assign(signature(x), 1)
            self.assertEqual(m.assign(signature(y), 2)[0] == 1, same)

    def test_query_before_status(self):
        t = "ApiException: GET /orders/123?trace=abc HTTP {}\nat shop.Api.call(x)"
        self.pair(t.format(404), t.format(500), False)

    def test_status_order(self):
        self.pair(
            "ApiException: HTTP 404 GET /orders/42?key=x\nat shop.Api.call(x)",
            "ApiException: GET /orders/123?key=y HTTP 404\nat shop.Api.call(x)",
            True,
        )

    def test_status_variant(self):
        t = "Failure: PATCH /users/47?key=778 status={}\nat demo.Web.call(x)"
        self.pair(t.format(401), t.format(403), False)

    def test_business_conflict(self):
        t = "Error: timeout\nat shop.{}(x)\nat shop.Checkout.submit(x)"
        self.pair(t.format("Inventory.fetch"), t.format("Payment.charge"), False)

    def test_same_method_unrelated_classes(self):
        t = "Error: timeout\nat shop.{}.fetch(x)\nat shop.Checkout.submit(x)"
        self.pair(t.format("Inventory"), t.format("Payment"), False)

    def test_added_caller(self):
        t = "Error: invalid value\nat demo.Price.parse(a:22)"
        self.pair(t, t.replace("22", "30") + "\nat demo.Cart.submit(c:20)", True)

    def test_generic_extension(self):
        t = "Error: timeout\nat demo.Util.call(x)"
        self.pair(t, t + "\nat demo.Cart.submit(x)", False)

    def test_js(self):
        t = "TypeError: bad\nrender@bundle.js:{}:7"
        self.pair(t.format(12), t.format(99), True)

    def test_ios(self):
        t = "FatalError: bad\n0   Client  0x{} Client.Doc.draw + {}"
        self.pair(t.format(1024, 88), t.format(7777, 16), True)

    def test_different_python_calls(self):
        t = 'Error: bad\nFile "demo.py", line 12, in {}'
        self.pair(t.format("write"), t.format("read"), False)

    def test_frame_only(self):
        self.pair(
            "at abc.Widget.start(Old.kt:42)", "at abc.Widget.start(New.kt:58)", True
        )

    def test_service_role_does_not_hide_domain(self):
        t = "Error: timeout\nat shop.{}Service.fetch(x)\nat shop.Checkout.submit(x)"
        self.pair(t.format("Inventory"), t.format("Payment"), False)

    def test_matching_domain_rename(self):
        t = "Error: timeout\nat shop.User{}(x)\nat shop.Profile.open(x)"
        self.pair(t.format("Client.fetch"), t.format("Service.load"), True)

    def test_distinct_failure_contexts(self):
        for left, right in [
            ("Payment declined: card expired", "Payment declined: card stolen"),
            ("Error code 1001", "Error code 2002"),
            ("Cannot connect to billing", "Cannot connect to profile"),
            ("fault_code=0xA1", "fault_code=0xB2"),
        ]:
            with self.subTest(left=left):
                t = "Failure: {}\nat app.Network.request(Client.java:12)"
                self.pair(t.format(left), t.format(right), False)

    def test_changing_request_ids(self):
        for message in [
            "Payment declined: card expired",
            "Cannot connect to billing",
            "Error code 1001",
        ]:
            t = f"Failure: {message} request={{}}\nat app.Network.request(Client.java:12)"
            self.pair(t.format(123), t.format(456), True)
