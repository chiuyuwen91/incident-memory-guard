"""Offline tests for backend/memory.py with a MOCK Cognee. No network, no keys."""

import sys
import types
import unittest
from types import SimpleNamespace
from unittest import mock

# Stub cognee before backend.memory is imported, so nothing real is loaded
sys.modules.setdefault("cognee", types.ModuleType("cognee"))

from backend import memory  # noqa: E402
from backend.corpus import read_corpus  # noqa: E402


class MemoryTests(unittest.TestCase):
    def test_load_sends_every_file_once_in_one_call(self):
        fake = SimpleNamespace(remember=mock.AsyncMock())
        with mock.patch.object(memory, "cognee", fake), mock.patch("builtins.print"):
            count = memory.load_data()
        fake.remember.assert_awaited_once_with(
            list(read_corpus().values()), dataset_name="incident_guard_v2"
        )
        self.assertEqual(count, 47)

    def test_recall_reads_the_dataset_that_load_writes(self):
        fake = SimpleNamespace(recall=mock.AsyncMock(return_value=[SimpleNamespace(text="fact")]))
        with mock.patch.object(memory, "cognee", fake):
            self.assertEqual(memory.recall_text("question"), "fact")
        self.assertEqual(fake.recall.await_args.kwargs["datasets"], ["incident_guard_v2"])


if __name__ == "__main__":
    unittest.main()
