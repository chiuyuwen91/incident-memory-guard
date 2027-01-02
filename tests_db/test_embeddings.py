"""Tests with the real embedding model. The first run downloads it (about 90 MB)."""

import unittest

from backend.chunking import chunk_corpus
from backend.corpus import read_corpus
from backend.embeddings import DIMENSIONS, LocalEmbedder


class EmbeddingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.embedder = LocalEmbedder()

    def test_every_chunk_fits_the_model(self):
        self.assertTrue(self.embedder.is_too_long("word " * 400))  # the check itself works
        too_long = [c.chunk_id for c in chunk_corpus(read_corpus()) if self.embedder.is_too_long(c.text)]
        self.assertEqual(too_long, [])

    def test_size_matches_the_database_column(self):
        [vector] = self.embedder.embed(["timeout"])
        self.assertEqual(len(vector), DIMENSIONS)


if __name__ == "__main__":
    unittest.main()
