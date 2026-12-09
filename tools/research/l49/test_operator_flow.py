import json
import urllib.error
import urllib.request
import unittest

from operator_flow import AssignedCase, FlowStore, serve


class OperatorFlowTest(unittest.TestCase):
    def setUp(self):
        self.store = FlowStore({
            "p1:c01": AssignedCase("c01", "displayed", "Garlic", "L-Tyrosine", "FooDB record", "PRESENT"),
            "p1:c02": AssignedCase("c02", "withheld", "Eggs", "Theobromine", "FooDB record", "PRESENT"),
        })
        self.server = serve(self.store)
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown(); self.server.server_close()

    def get(self, path):
        with urllib.request.urlopen(self.base + path) as response:
            return response.status, json.load(response)

    def post(self, path, body):
        request = urllib.request.Request(self.base + path, data=json.dumps(body).encode(), method="POST",
                                         headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request) as response:
            return response.status, json.load(response)

    def test_only_assigned_record_is_rendered_and_both_arms_work(self):
        _, shown = self.get("/case/p1/assigned/c01/displayed")
        self.assertEqual(shown["record"], "PRESENT")
        _, hidden = self.get("/case/p1/assigned/c02/withheld")
        self.assertIsNone(hidden["record"])
        self.assertEqual(self.post("/case/p1/answer/c01/displayed", {"answer": "1", "usefulness": 4})[0], 200)
        self.assertEqual(self.post("/case/p1/answer/c02/withheld", {"answer": "8", "confidence": 5})[0], 200)

    def test_wrong_condition_duplicate_and_unknown_case_refuse(self):
        for path in ("/case/p1/assigned/c01/withheld", "/case/p1/assigned/c99/displayed"):
            with self.assertRaises(urllib.error.HTTPError) as ctx: self.get(path)
            self.assertEqual(ctx.exception.code, 403)
        self.post("/case/p1/answer/c01/displayed", {"answer": None})
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.post("/case/p1/answer/c01/displayed", {"answer": "1"})
        self.assertEqual(ctx.exception.code, 403)


if __name__ == "__main__":
    unittest.main()
