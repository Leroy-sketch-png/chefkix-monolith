import json
import urllib.error
import urllib.request
import unittest
import tempfile

from operator_flow import AssignedCase, FlowStore, serve


class OperatorFlowTest(unittest.TestCase):
    def test_page_accepts_participant_query_and_renders_all_eight_options(self):
        with urllib.request.urlopen(self.base + "/?p=p1") as response:
            page = response.read().decode("utf-8")
        self.assertIn("Chỉ dựa vào màn hình này, bạn biết được điều gì?", page)
        for option in range(1, 9):
            self.assertIn(f"name='answer' value='{option}'", page)
        self.assertIn("document.querySelector('#f').reset()", page)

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

    def test_server_owns_sequence_and_persists_coded_response(self):
        with tempfile.TemporaryDirectory() as folder:
            store = FlowStore(self.store.assignments, f"{folder}/answers.jsonl")
            server = serve(store); base = f"http://127.0.0.1:{server.server_port}"
            with urllib.request.urlopen(base + "/next/p1") as response: self.assertEqual(json.load(response)["caseId"], "c01")
            request = urllib.request.Request(base + "/answer/p1", data=json.dumps({"caseId": "c01", "answer": "1", "usefulness": 5, "confidence": 4}).encode(), method="POST", headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(request) as response: self.assertEqual(response.status, 200)
            with urllib.request.urlopen(base + "/next/p1") as response: self.assertEqual(json.load(response)["caseId"], "c02")
            server.shutdown(); server.server_close()
            reloaded = FlowStore(self.store.assignments, f"{folder}/answers.jsonl")
            self.assertIn(("p1", "c01"), reloaded.answers)

    def test_server_rejects_out_of_range_rating(self):
        request = urllib.request.Request(self.base + "/answer/p1", data=json.dumps({"caseId": "c01", "answer": "1", "usefulness": 6}).encode(), method="POST", headers={"Content-Type": "application/json"})
        with self.assertRaises(urllib.error.HTTPError) as ctx: urllib.request.urlopen(request)
        self.assertEqual(ctx.exception.code, 403)

    def test_consent_allocates_unpredictable_session_and_server_owns_case(self):
        assignments = {
            "P01:c01": AssignedCase("c01", "displayed", "Garlic", "L-Tyrosine", "FooDB", "PRESENT"),
            "P01:c02": AssignedCase("c02", "withheld", "Eggs", "Theobromine", "FooDB", "PRESENT"),
        }
        store = FlowStore(assignments); server = serve(store, sequential_only=True)
        base = f"http://127.0.0.1:{server.server_port}"
        request = urllib.request.Request(base + "/start", data=json.dumps({"consent": False}).encode(), method="POST", headers={"Content-Type": "application/json"})
        with self.assertRaises(urllib.error.HTTPError) as ctx: urllib.request.urlopen(request)
        self.assertEqual(ctx.exception.code, 403)
        request = urllib.request.Request(base + "/start", data=json.dumps({"consent": True}).encode(), method="POST", headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request) as response: token = json.load(response)["sessionToken"]
        self.assertGreaterEqual(len(token), 24)
        with urllib.request.urlopen(base + "/next/" + token) as response: self.assertEqual(json.load(response)["caseId"], "c01")
        with self.assertRaises(urllib.error.HTTPError): urllib.request.urlopen(base + "/next/p1")
        server.shutdown(); server.server_close()

    def test_forwarded_https_same_origin_is_allowed_foreign_origin_rejected(self):
        store = FlowStore({"P01:c01": AssignedCase("c01", "displayed", "Garlic", "L-Tyrosine", "FooDB", "PRESENT")})
        server = serve(store, sequential_only=True); base = f"http://127.0.0.1:{server.server_port}"
        start = urllib.request.Request(base + "/start", data=b'{"consent":true}', method="POST", headers={"Content-Type":"application/json", "Origin":"https://study.example", "Host":"study.example", "X-Forwarded-Proto":"https"})
        with urllib.request.urlopen(start) as response: token = json.load(response)["sessionToken"]
        with urllib.request.urlopen(base + "/next/" + token) as response: self.assertEqual(json.load(response)["caseId"], "c01")
        bad = urllib.request.Request(base + "/answer/" + token, data=b'{"caseId":"c01","answer":"1"}', method="POST", headers={"Content-Type":"application/json", "Origin":"https://evil.example", "Host":"study.example", "X-Forwarded-Proto":"https"})
        with self.assertRaises(urllib.error.HTTPError) as ctx: urllib.request.urlopen(bad)
        self.assertEqual(ctx.exception.code, 403)
        good = urllib.request.Request(base + "/answer/" + token, data=b'{"caseId":"c01","answer":"1"}', method="POST", headers={"Content-Type":"application/json", "Origin":"https://study.example", "Host":"study.example", "X-Forwarded-Proto":"https"})
        with urllib.request.urlopen(good) as response: self.assertEqual(response.status, 200)
        server.shutdown(); server.server_close()

    def test_base_path_serves_root_and_start_without_leaking_outside_prefix(self):
        store = FlowStore({"P01:c01": AssignedCase("c01", "displayed", "Garlic", "L-Tyrosine", "FooDB", "PRESENT")})
        server = serve(store, sequential_only=True, base_path="/h4")
        base = f"http://127.0.0.1:{server.server_port}"
        with urllib.request.urlopen(base + "/h4/") as response:
            self.assertEqual(response.status, 200)
        request = urllib.request.Request(base + "/h4/start", data=b'{"consent":true}', method="POST", headers={"Content-Type":"application/json", "Origin":base, "X-Forwarded-Proto":"http"})
        with urllib.request.urlopen(request) as response:
            self.assertIn("sessionToken", json.load(response))
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(base + "/start")
        self.assertEqual(ctx.exception.code, 404)
        server.shutdown(); server.server_close()

    def test_withdrawal_code_removes_answers_but_preserves_slot(self):
        with tempfile.TemporaryDirectory() as folder:
            path = f"{folder}/answers.jsonl"
            store = FlowStore({"P01:c01": AssignedCase("c01", "displayed", "Garlic", "L-Tyrosine", "FooDB", "PRESENT")}, path)
            token, code = store.start_session_with_withdrawal(True)
            participant = store.participant_for(token)
            store.submit(participant, "c01", "displayed", {"answer": "1"})
            self.assertEqual(store.withdraw(code), participant)
            self.assertIsNone(store.next_case(participant))
            with open(path, encoding="utf-8") as ledger:
                self.assertTrue(all("response" not in json.loads(line) for line in ledger))
            reloaded = FlowStore(store.assignments, path)
            self.assertIn(participant, reloaded.withdrawn)
            self.assertEqual(reloaded.answers, {})


if __name__ == "__main__":
    unittest.main()
