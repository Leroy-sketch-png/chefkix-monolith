import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

from tools.research.l49 import h4_service


class H4ServiceEnrollmentGateTest(unittest.TestCase):
    def _invoke_enrollment(self, state_dir):
        args = [
            "h4_service",
            "--inventory", "inventory.json",
            "--inventory-sha256", "0" * 64,
            "--source-archive", "source.zip",
            "--profile", "profile.json",
            "--profile-provenance", "provenance.json",
            "--seed", "1",
            "--schedule-sha256", "1" * 64,
            "--state-dir", str(state_dir),
            "--mode", "enrollment",
        ]
        stderr = io.StringIO()
        with patch.object(sys, "argv", args), patch.dict(os.environ, {}, clear=True), \
                redirect_stderr(stderr):
            with self.assertRaises(SystemExit) as result:
                h4_service.main()
        return result.exception.code, stderr.getvalue()

    def test_enrollment_fails_closed_without_verifiable_private_storage(self):
        with tempfile.TemporaryDirectory() as directory:
            if os.name == "posix":
                os.chmod(directory, 0o700)
            code, stderr = self._invoke_enrollment(Path(directory))

        self.assertEqual(code, 2)
        expected = (
            "enrollment_disabled_by_default"
            if os.name == "posix"
            else "enrollment_private_storage_permissions_unverified"
        )
        self.assertIn(expected, stderr)

    @unittest.skipUnless(os.name == "posix", "POSIX mode bits are unavailable on Windows")
    def test_enrollment_rejects_group_or_other_readable_state_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            os.chmod(directory, 0o750)
            code, stderr = self._invoke_enrollment(Path(directory))

        self.assertEqual(code, 2)
        self.assertIn("enrollment_state_dir_not_private", stderr)


if __name__ == "__main__":
    unittest.main()