import unittest

from member_verify_authenticated_graph_reads import digest, required_reads_available


class GraphReadEvidenceTest(unittest.TestCase):
    def test_digest_is_canonical_for_object_keys(self):
        self.assertEqual(digest({"a": 1, "b": 2}), digest({"b": 2, "a": 1}))
        self.assertNotEqual(digest([1, 2]), digest([2, 1]))

    def test_unavailable_or_failed_reads_cannot_pass(self):
        legacy = {"suggestions": {"httpStatus": 200, "success": True}}
        reads = {
            "legacyGraph": {"httpStatus": 200, "success": True},
            "researchSnapshot": {"httpStatus": 200, "state": "AVAILABLE"},
            "researchPair": {"httpStatus": 200, "state": "AVAILABLE"},
            "productExplorer": {"httpStatus": 200, "success": True},
        }
        self.assertTrue(required_reads_available(legacy, reads, legacy))
        reads["researchPair"] = {"httpStatus": 503, "state": "UNAVAILABLE"}
        self.assertFalse(required_reads_available(legacy, reads, legacy))
        reads["researchPair"] = {"httpStatus": 200, "state": "AVAILABLE"}
        reads["productExplorer"] = {"httpStatus": 200, "success": False}
        self.assertFalse(required_reads_available(legacy, reads, legacy))


if __name__ == "__main__":
    unittest.main()
