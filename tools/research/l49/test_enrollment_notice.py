import json
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from tools.research.l49.operator_flow import AssignedCase, EnrollmentNotice, FlowStore, serve


class EnrollmentNoticeTest(unittest.TestCase):
    def test_notice_and_literal_consent_precede_slot(self):
        store = FlowStore({"P01:c01": AssignedCase("c01", "displayed", "food", "compound", "source", "PRESENT")})
        notice = EnrollmentNotice(
            "Fixture study notice", "team <example>", "Fixture retention",
            "Fixture withdrawal", "Fixture cutoff", "No compensation in this fixture",
        )
        server = serve(store, sequential_only=True, base_path="/h4", enrollment=notice)
        url = f"http://127.0.0.1:{server.server_port}/h4/"
        try:
            with urlopen(url, timeout=3) as response:
                page = response.read().decode("utf-8")
            for text in (
                "Fixture study notice", "team &lt;example&gt;", "Fixture retention",
                "Fixture withdrawal", "No compensation in this fixture",
            ):
                self.assertIn(text, page)
            self.assertNotIn("bản chạy thử cục bộ", page)
            self.assertEqual(page.count("<form id='f'"), 1)
            for payload in ({"consent": True}, {"consent": "false", "eligible": True}):
                with self.assertRaises(HTTPError) as error:
                    urlopen(Request(url + "start", data=json.dumps(payload).encode(),
                                    headers={"Content-Type": "application/json"}), timeout=3)
                self.assertEqual(error.exception.code, 403)
            self.assertEqual(store.sessions, {})
            payload = {"consent": True, "eligible": True}
            with urlopen(Request(url + "start", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"}), timeout=3) as response:
                result = json.load(response)
                self.assertNotEqual(result["sessionToken"], result["withdrawalCode"])
            with self.assertRaises(HTTPError) as error:
                urlopen(url + "next/" + result["sessionToken"], timeout=3)
            self.assertEqual(error.exception.code, 403)
            auth = {"Authorization": "Bearer " + result["sessionToken"]}
            with urlopen(Request(url + "next", headers=auth), timeout=3) as response:
                self.assertEqual(json.load(response)["caseId"], "c01")
            self.assertEqual(len(store.sessions), 1)
        finally:
            server.shutdown()
            server.server_close()
