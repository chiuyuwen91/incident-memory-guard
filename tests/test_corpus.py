"""Offline checks that the knowledge base is complete and consistent.

These check the files only. They say nothing about how well the agent uses them.
"""

import hashlib
import re
import unittest

from backend.corpus import BASE_FILES, DATA_DIR, read_corpus

HEADING = re.compile(r"^(?:#+ )?((?:INC|RULE)-\d+):", re.MULTILINE)
ANY_ID = re.compile(r"\b(?:INC|RULE)-\d+\b")

# Fingerprints of the two original files. The recorded results used exactly this text.
BASE_SHA256 = {
    "incidents.md": "ee42fe55610ae3c62f4e9646aea952a9c6032b82bcd198932f330c3b8db72ea5",
    "standards.md": "5f66a29467ec64cf76c4f9bb225bc205f382fe846394e7affb0003abb9ad3097",
}


class CorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = read_corpus()
        cls.ids = [i for text in cls.docs.values() for i in HEADING.findall(text)]

    def test_counts(self):
        self.assertEqual(sum(i.startswith("INC-") for i in self.ids), 36)
        self.assertEqual(sum(i.startswith("RULE-") for i in self.ids), 18)

    def test_ids_are_unique(self):
        self.assertEqual(len(self.ids), len(set(self.ids)))

    def test_new_files_hold_one_document_named_after_its_id(self):
        for path, text in self.docs.items():
            if path in BASE_FILES:
                continue
            with self.subTest(path=path):
                folder = "incidents" if "INC-" in path else "standards"
                self.assertEqual([path], [f"{folder}/{i}.md" for i in HEADING.findall(text)])

    def test_every_mentioned_id_exists(self):
        for path, text in self.docs.items():
            with self.subTest(path=path):
                self.assertEqual(set(ANY_ID.findall(text)) - set(self.ids), set())

    def test_no_markdown_file_is_left_out(self):
        on_disk = {p.relative_to(DATA_DIR).as_posix() for p in DATA_DIR.rglob("*.md")}
        self.assertEqual(on_disk, set(self.docs))

    def test_original_files_are_unchanged(self):
        for name, expected in BASE_SHA256.items():
            with self.subTest(name=name):
                actual = hashlib.sha256((DATA_DIR / name).read_bytes()).hexdigest()
                self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
