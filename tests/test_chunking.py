"""Offline tests for backend/chunking.py."""

import unittest

from backend.chunking import MAX_WORDS, OVERLAP_WORDS, chunk_corpus, chunk_document, split_documents
from backend.corpus import read_corpus


class ChunkDocumentTests(unittest.TestCase):
    def test_short_document_stays_whole(self):
        text = "RULE-1: Keep it short.\n\nException: none."
        [chunk] = chunk_document("RULE-1", text)
        self.assertEqual((chunk.chunk_id, chunk.doc_id, chunk.text), ("RULE-1#1", "RULE-1", text))

    def test_long_document_is_cut_with_overlap_and_title(self):
        body = " ".join(f"w{i}" for i in range(300))
        chunks = chunk_document("INC-1", f"# INC-1: Title\n{body}")
        self.assertEqual([c.chunk_id for c in chunks], ["INC-1#1", "INC-1#2", "INC-1#3"])
        self.assertTrue(chunks[1].text.startswith("# INC-1: Title (continued)\n"))
        first, second = chunks[0].text.split(), chunks[1].text.split("\n", 1)[1].split()
        self.assertEqual(len(first), MAX_WORDS)
        self.assertEqual(first[-OVERLAP_WORDS:], second[:OVERLAP_WORDS])

    def test_exactly_the_maximum_is_one_chunk(self):
        text = "RULE-1: " + " ".join(["w"] * (MAX_WORDS - 1))
        self.assertEqual(len(chunk_document("RULE-1", text)), 1)


class ChunkCorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = read_corpus()
        cls.chunks = chunk_corpus(cls.files)

    def test_all_54_documents_are_present(self):
        self.assertEqual(len({c.doc_id for c in self.chunks}), 54)
        self.assertEqual(len({c.chunk_id for c in self.chunks}), len(self.chunks))

    def test_no_text_is_lost(self):
        for file_text in self.files.values():
            for doc_id, text in split_documents(file_text):
                with self.subTest(doc_id=doc_id):
                    words: list[str] = []
                    for i, chunk in enumerate(c for c in self.chunks if c.doc_id == doc_id):
                        piece = chunk.text.split("\n", 1)[1].split() if i else chunk.text.split()
                        words += piece[OVERLAP_WORDS:] if i else piece
                    self.assertEqual(words, text.split())

    def test_only_the_file_titles_are_left_out(self):
        for path, file_text in self.files.items():
            with self.subTest(path=path):
                kept = sum(len(text.split()) for _, text in split_documents(file_text))
                title = file_text.split("\n\n")[0] if path in ("incidents.md", "standards.md") else ""
                # "## " before an ID is a heading mark, not text
                marks = sum(line.startswith("#") and "INC-" in line or line.startswith("# RULE-")
                            for line in file_text.splitlines())
                self.assertEqual(kept + len(title.split()) + marks, len(file_text.split()))


if __name__ == "__main__":
    unittest.main()
