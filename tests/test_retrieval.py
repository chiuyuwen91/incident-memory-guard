"""Offline tests for BM25, vector and hybrid search. The embedder and the store are MOCK."""

import math
import unittest
from unittest import mock

from backend import eval_retrieval
from backend.bm25 import BM25Retriever, tokenize
from backend.chunking import Chunk
from backend.retrieval import Hit, HybridRetriever, VectorRetriever, fuse
from backend.vector_store import load_chunks, store_from_env


def chunk(doc_id: str, text: str = "", part: int = 1) -> Chunk:
    return Chunk(f"{doc_id}#{part}", doc_id, text)


def hits(*doc_ids: str) -> list[Hit]:
    return [Hit(chunk(d), 1.0) for d in doc_ids]


def ids(found: list[Hit]) -> list[str]:
    return [h.chunk.doc_id for h in found]


class FakeRetriever:
    """MOCK: always returns the same ranking."""

    def __init__(self, name: str, *doc_ids: str):
        self.name, self._hits = name, hits(*doc_ids)

    def retrieve(self, query, k):
        return self._hits[:k]


class BM25Tests(unittest.TestCase):
    def test_code_names_are_split(self):
        self.assertEqual(tokenize("maxRetries, max_retries=5"), ["max", "retries", "max", "retries", "5"])

    def test_score_matches_a_hand_calculation(self):
        # 2 chunks of 2 words each, so the length factor is exactly K1 = 1.2.
        # "timeout" is in 1 of 2 chunks: rarity = ln(1 + 1.5 / 1.5) = ln 2.
        # It occurs once: ln 2 * 1 * 2.2 / (1 + 1.2) = ln 2.
        bm25 = BM25Retriever([chunk("RULE-9", "timeout missing"), chunk("RULE-3", "sql missing")])
        [hit] = bm25.retrieve("timeout", 5)
        self.assertEqual(hit.chunk.doc_id, "RULE-9")
        self.assertAlmostEqual(hit.score, math.log(2))

    def test_length_repeats_and_query_words_match_a_hand_calculation(self):
        # Lengths 3 and 1, average 2. Length factor: 1.2 * (0.25 + 0.75 * 3 / 2) = 1.65.
        # "retry" occurs twice: ln 2 * 2 * 2.2 / (2 + 1.65). Repeating it in the query adds nothing.
        bm25 = BM25Retriever([chunk("RULE-7", "retry retry delay"), chunk("RULE-3", "sql")])
        [hit] = bm25.retrieve("retry retry", 5)
        self.assertAlmostEqual(hit.score, math.log(2) * 4.4 / 3.65)

    def test_rare_word_beats_common_word(self):
        bm25 = BM25Retriever([chunk("A", "error timeout"), chunk("B", "error error"), chunk("C", "error x")])
        self.assertEqual(ids(bm25.retrieve("error timeout", 3))[0], "A")

    def test_no_shared_word_gives_no_result(self):
        self.assertEqual(BM25Retriever([chunk("A", "cache expiry")]).retrieve("timeout", 3), [])


class FusionTests(unittest.TestCase):
    def test_matches_the_example_in_the_plan(self):
        # A is 1st and 4th: 1/61 + 1/64. B is 2nd and 2nd: 1/62 + 1/62. B wins.
        vector, bm25 = hits("A", "B", "X", "Y"), hits("Z", "B", "W", "A")
        result = fuse([vector, bm25], 2)
        self.assertEqual(ids(result), ["B", "A"])
        self.assertAlmostEqual(result[0].score, 2 / 62)
        self.assertAlmostEqual(result[1].score, 1 / 61 + 1 / 64)

    def test_hybrid_looks_deeper_than_k(self):
        # B is 2nd in both lists. Asking each list for only 1 result would miss it.
        hybrid = HybridRetriever([FakeRetriever("one", "A", "B"), FakeRetriever("two", "C", "B")])
        self.assertEqual(ids(hybrid.retrieve("q", 1)), ["B"])


    def test_hybrid_reads_20_results_from_each_method(self):
        one = FakeRetriever("one", *[f"X{i}" for i in range(19)], "B")
        two = FakeRetriever("two", *[f"Y{i}" for i in range(19)], "B")
        self.assertEqual(ids(HybridRetriever([one, two]).retrieve("q", 1)), ["B"])


class VectorTests(unittest.TestCase):
    def test_searches_with_the_embedded_query(self):
        embedder = mock.Mock(embed=mock.Mock(return_value=[[0.1, 0.2]]))
        store = mock.Mock(search=mock.Mock(return_value=hits("INC-2102")))
        self.assertEqual(ids(VectorRetriever(embedder, store).retrieve("hang", 3)), ["INC-2102"])
        embedder.embed.assert_called_once_with(["hang"])
        store.search.assert_called_once_with([0.1, 0.2], 3)

    def test_loading_stops_if_a_chunk_is_too_long_for_the_model(self):
        embedder, store = mock.Mock(is_too_long=mock.Mock(return_value=True)), mock.Mock()
        with self.assertRaisesRegex(ValueError, "RULE-1#1"):
            load_chunks([chunk("RULE-1", "text")], embedder, store)
        store.replace_all.assert_not_called()

    def test_missing_database_url_is_a_clear_error(self):
        with mock.patch.dict("os.environ", clear=True):
            with self.assertRaisesRegex(RuntimeError, "DATABASE_URL"):
                store_from_env()


class EvalRetrievalTests(unittest.TestCase):
    def test_query_has_changed_lines_only(self):
        diff = "--- a/x.py\n+++ b/x.py\n@@ -1,2 +1,2 @@ def f\n same\n-old()\n+new()\n"
        self.assertEqual(eval_retrieval.changed_lines(diff), "old()\nnew()")

    def test_removed_sql_comment_is_not_a_file_name(self):
        diff = "--- a/x.sql\n+++ b/x.sql\n@@ -1 +1 @@\n--- old note\n+SELECT 1\n"
        self.assertEqual(eval_retrieval.changed_lines(diff), "-- old note\nSELECT 1")

    def test_only_diffs_with_expected_ids_are_scored(self):
        cases = eval_retrieval.load_cases()
        self.assertEqual(len(cases), 5)
        self.assertEqual(sum(len(c["expected"]) for c in cases), 9)

    def test_scores_match_a_hand_count(self):
        ranks = [{"INC-1": 1, "RULE-1": 5}, {"RULE-2": None}]
        self.assertEqual(eval_retrieval.score(ranks, 3), {"hit_rate": "1/2", "recall": "1/3"})
        self.assertEqual(eval_retrieval.score(ranks, 8), {"hit_rate": "1/2", "recall": "2/3"})

    def test_a_chunk_that_only_mentions_the_id_does_not_count(self):
        retriever = mock.Mock(retrieve=mock.Mock(return_value=[Hit(chunk("INC-2041", "See RULE-7"), 1.0)]))
        ranks = eval_retrieval.find_ranks(retriever, {"query": "q", "expected": ["RULE-7"]})
        self.assertEqual(ranks, {"RULE-7": None})

    def test_report_names_every_retriever(self):
        cases = [{"diff": "a.diff", "expected": ["RULE-1"], "query": "q"}]
        results = eval_retrieval.evaluate([FakeRetriever("one", "RULE-1"), FakeRetriever("two")], cases)
        report = eval_retrieval.to_markdown(results)
        self.assertIn("| one | 1/1 | 1/1 | 1/1 | 1/1 |", report)
        self.assertIn("| a.diff | RULE-1 | 1 | - |", report)


if __name__ == "__main__":
    unittest.main()
