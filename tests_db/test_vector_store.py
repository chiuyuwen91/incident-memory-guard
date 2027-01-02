"""Tests against a real Postgres with pgvector. Run: make db, then make test-db.

They work in their own schema, so they never touch the loaded knowledge base.
The vectors are made by hand. The embedding model is not used.
"""

import os
import unittest

import psycopg
from dotenv import load_dotenv
from psycopg.conninfo import make_conninfo

from backend.chunking import Chunk
from backend.vector_store import PgVectorStore

TEST_SCHEMA = "guard_test"


def vector(x: float, y: float) -> list[float]:
    return [x, y] + [0.0] * 382


class PgVectorStoreTests(unittest.TestCase):
    def setUp(self):
        load_dotenv()
        url = os.environ["DATABASE_URL"]
        admin = psycopg.connect(url, autocommit=True, connect_timeout=5)
        self.addCleanup(admin.close)
        admin.execute("CREATE EXTENSION IF NOT EXISTS vector")
        admin.execute(f"DROP SCHEMA IF EXISTS {TEST_SCHEMA} CASCADE")
        admin.execute(f"CREATE SCHEMA {TEST_SCHEMA}")
        self.addCleanup(admin.execute, f"DROP SCHEMA {TEST_SCHEMA} CASCADE")
        self.store = PgVectorStore(make_conninfo(url, options=f"-csearch_path={TEST_SCHEMA},public"))
        self.chunks = [Chunk("A#1", "A", "it's a"), Chunk("B#1", "B", "b"), Chunk("C#1", "C", "c")]
        self.store.replace_all(self.chunks, [vector(1, 0), vector(1, 1), vector(0, 1)])

    def test_closest_first_with_cosine_similarity(self):
        found = self.store.search(vector(1, 0), 2)
        self.assertEqual([h.chunk for h in found], self.chunks[:2])
        self.assertAlmostEqual(found[0].score, 1.0, places=5)
        self.assertAlmostEqual(found[1].score, 0.70711, places=4)  # 45 degrees apart

    def test_loading_again_replaces_the_old_rows(self):
        self.store.replace_all([Chunk("D#1", "D", "d")], [vector(1, 0)])
        self.assertEqual([h.chunk.doc_id for h in self.store.search(vector(1, 0), 9)], ["D"])

    def test_failed_load_keeps_the_old_rows(self):
        duplicate = [Chunk("D#1", "D", "d")] * 2
        with self.assertRaises(psycopg.errors.UniqueViolation):
            self.store.replace_all(duplicate, [vector(1, 0)] * 2)
        self.assertEqual(len(self.store.search(vector(1, 0), 9)), 3)

    def test_empty_table_is_an_error(self):
        self.store.replace_all([], [])
        with self.assertRaisesRegex(RuntimeError, "load-vectors"):
            self.store.search(vector(1, 0), 3)


if __name__ == "__main__":
    unittest.main()
