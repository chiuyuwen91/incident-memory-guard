"""Offline test: a guard that cannot start must report an error, not high risk.

It runs in a separate process where importing cognee is blocked, the same
situation as a virtual environment made with "make setup-dev".
"""

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN_WITHOUT_COGNEE = (
    "import sys; sys.modules['cognee'] = None; "
    "from presentation.guard import main; "
    "sys.exit(main(['guard', 'review', 'database/samples/good_retry.diff']))"
)


class MissingPackageTests(unittest.TestCase):
    def test_missing_cognee_is_guard_error_not_high_risk(self):
        out = subprocess.run(
            [sys.executable, "-c", RUN_WITHOUT_COGNEE], cwd=ROOT, capture_output=True, text=True
        )
        self.assertEqual(out.returncode, 3, out.stderr)
        self.assertIn("GUARD ERROR", out.stdout)


if __name__ == "__main__":
    unittest.main()
