"""Offline tests for how presentation/pre_push_check.sh finds Python.

Each test copies the script into a temporary folder and puts a MOCK python
there, so no real review runs. The MOCK prints its name and exits with a chosen code.
"""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "presentation" / "pre_push_check.sh"
NEW_VENV = ".venv"
OLD_VENV = "agentic-ai-hackathon-2"


class FindPythonTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "presentation").mkdir()
        shutil.copy(SCRIPT, self.root / "presentation")
        (self.root / "x.diff").write_text("+ a change\n", encoding="utf-8")

    def _add_mock_python(self, venv: str, exit_code: int = 0) -> None:
        python = self.root / venv / "bin" / "python"
        python.parent.mkdir(parents=True)
        python.write_text(f"#!/bin/sh\necho 'MOCK python from {venv}'\nexit {exit_code}\n", encoding="utf-8")
        python.chmod(0o755)

    def _run(self) -> subprocess.CompletedProcess:
        env = {k: v for k, v in os.environ.items() if k != "GUARD_SKIP"}
        return subprocess.run(
            ["sh", "presentation/pre_push_check.sh", "--diff-file", "x.diff"],
            cwd=self.root, env=env, capture_output=True, text=True,
        )

    def test_new_venv_is_used(self):
        self._add_mock_python(NEW_VENV)
        out = self._run()
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn(f"MOCK python from {NEW_VENV}", out.stdout)

    def test_old_venv_still_works(self):
        self._add_mock_python(OLD_VENV)
        out = self._run()
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn(f"MOCK python from {OLD_VENV}", out.stdout)

    def test_new_venv_wins_when_both_exist(self):
        self._add_mock_python(OLD_VENV)
        self._add_mock_python(NEW_VENV)
        self.assertIn(f"MOCK python from {NEW_VENV}", self._run().stdout)

    def test_high_risk_still_blocks_with_new_venv(self):
        self._add_mock_python(NEW_VENV, exit_code=1)
        out = self._run()
        self.assertEqual(out.returncode, 1, out.stderr)
        self.assertIn("PUSH BLOCKED", out.stdout)

    def test_guard_error_blocks_the_push(self):
        self._add_mock_python(NEW_VENV, exit_code=3)
        out = self._run()
        self.assertEqual(out.returncode, 3, out.stderr)
        self.assertIn("Guard error", out.stdout)

    def test_no_venv_blocks_the_push(self):
        out = self._run()
        self.assertEqual(out.returncode, 3)
        self.assertIn("venv python not found", out.stderr)


if __name__ == "__main__":
    unittest.main()
