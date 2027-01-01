"""Synthetic, temporary-only tests. These images never qualify as a real cohort."""
import base64
import csv
import json
import secrets
import struct
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import zlib
from datetime import datetime, timezone, timedelta
from pathlib import Path

import server

HERE = Path(__file__).resolve().parent


def png(red):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", 1, 1, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes([0, red, 0, 0]))) + chunk(b"IEND", b""))


class WorkstationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="m02-synthetic-test-")
        self.addCleanup(self.temp.cleanup)
        self.store = server.Store(self.temp.name, HERE / "protocol/local-cpu-runtime-pinned.json",
                                  HERE / "protocol/excluded-historical-sha256.txt")

    def metadata(self, group="test-group"):
        return {"captured_at": (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat(),
                "capture_method": "full_camera_frame", "source_use_basis_ref": "synthetic-test-only",
                "capture_origin": "synthetic-test-only", "capture_group_id": group,
                "permission_confirmed": True, "food_only_confirmed": True}

    def labels(self):
        labels = {c: "unknown" for c in server.cohort.CLASSES}
        labels["chicken"] = "present"
        return {"labels": labels, "form_scope": "supported_raw",
                "oos_target_description": "", "oos_target_verified": False}

    def labeled(self, red=1, group="test-group"):
        record = self.store.capture(png(red), "image/png", self.metadata(group))
        self.store.label(record["image_id"], {**self.labels(), "labeler_token": "labeler",
                                             "blind_to_predictions": True})
        return record["image_id"]

    def review(self, **changes):
        return {**self.labels(), "reviewer_token": "reviewer", "independent_review": True,
                "duplicates_checked": True, "selected": True, **changes}

    def test_capture_rejects_missing_permission_old_time_and_non_image(self):
        for metadata, raw, kind in [
            ({**self.metadata(), "permission_confirmed": False}, png(1), "image/png"),
            ({**self.metadata(), "captured_at": "2020-01-01T00:00:00Z"}, png(1), "image/png"),
            (self.metadata(), b"not an image", "image/png"),
            ({**self.metadata(), "capture_method": "download"}, png(1), "image/png"),
        ]:
            with self.assertRaises(ValueError):
                self.store.capture(raw, kind, metadata)
        self.assertEqual(self.store.list(), [])

    def test_review_requires_another_person_and_explicit_checks(self):
        image_id = self.labeled()
        for changes in ({"reviewer_token": "labeler"}, {"independent_review": False},
                        {"duplicates_checked": False}):
            with self.assertRaises(ValueError):
                self.store.review(image_id, self.review(**changes))
        with self.assertRaises(ValueError):
            self.store.export()
        self.store.review(image_id, self.review(selected=False))
        with self.assertRaises(ValueError):
            self.store.export()

    def test_export_preserves_reviewed_labels_and_hash(self):
        image_id = self.labeled()
        self.store.review(image_id, self.review())
        result = self.store.export()
        with Path(result["file"]).open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["truth_chicken"], "present")
        self.assertEqual(rows[0]["labeler_token"], "labeler")
        self.assertEqual(rows[0]["reviewer_token"], "reviewer")
        self.assertEqual(result["counts"]["selected_images"], 1)

    def test_duplicate_groups_cannot_be_exported(self):
        for red in (1, 2):
            self.store.review(self.labeled(red), self.review())
        with self.assertRaisesRegex(ValueError, "capture group"):
            self.store.export()

    def test_oos_requires_all_verified_absences(self):
        data = {**self.labels(), "form_scope": "oos_only", "oos_target_verified": True,
                "oos_target_description": "synthetic control"}
        with self.assertRaises(ValueError):
            server.checked_labels(data)
        data["labels"] = {c: "absent" for c in server.cohort.CLASSES}
        self.assertEqual(server.checked_labels(data)["form_scope"], "oos_only")

    def test_http_origin_and_token(self):
        http = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        http.store, http.token = self.store, secrets.token_urlsafe(32)
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(http.server_close)
        self.addCleanup(http.shutdown)
        base = "http://127.0.0.1:" + str(http.server_port)
        with urllib.request.urlopen(base + "/") as response:
            self.assertIn(http.token.encode(), response.read())
        def send(origin, token):
            request = urllib.request.Request(base + "/api/export", data=b"{}", method="POST",
                headers={"Content-Type": "application/json", "Origin": origin, "X-M02-Token": token})
            return urllib.request.urlopen(request)
        for origin, token in (("https://example.org", http.token), (base, "incorrect")):
            with self.assertRaises(urllib.error.HTTPError) as error:
                send(origin, token)
            self.assertEqual(error.exception.code, 403)


if __name__ == "__main__":
    unittest.main()
