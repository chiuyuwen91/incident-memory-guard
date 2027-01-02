"""Measure search only: does each retriever find the documents the labels expect?

No LLM and no API key. Run: python -m backend.eval_retrieval (needs Postgres).

The query is the changed lines of the diff. That is NOT the final setup: a review sends
a one-sentence LLM summary, which needs a key. Cognee also needs a key, so it is missing.
"""

import csv
import json
import sys
from pathlib import Path
from typing import Any

from backend.bm25 import BM25Retriever
from backend.chunking import chunk_corpus
from backend.corpus import read_corpus
from backend.retrieval import HybridRetriever, Retriever, VectorRetriever
from backend.vector_store import load_chunks, store_from_env

ROOT = Path(__file__).resolve().parents[1]
LABELS = ROOT / "database" / "draft_labels.csv"  # the 8 original diffs, all in the dev split
SAMPLES = ROOT / "database" / "samples"
OUT_DIR = ROOT / "database" / "evals"
KS = (3, 8)  # the two context sizes that Part B will compare


def changed_lines(diff_text: str) -> str:
    """Only the added and removed lines, without the + and - marks or the file names."""
    changed: list[str] = []
    in_hunk = False  # file names (--- and +++) come before the first @@ line of each file
    for line in diff_text.splitlines():
        if line.startswith("diff --git"):
            in_hunk = False
        elif line.startswith("@@"):
            in_hunk = True
        elif in_hunk and line.startswith(("+", "-")):
            changed.append(line[1:].strip())
    return "\n".join(changed)


def load_cases() -> list[dict[str, Any]]:
    """The labeled diffs that name at least one expected ID. Others cannot be scored here."""
    with LABELS.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    return [
        {
            "diff": row["diff_file"],
            "expected": row["expected_citations"].split(";"),
            "query": changed_lines((SAMPLES / row["diff_file"]).read_text(encoding="utf-8")),
        }
        for row in rows
        if row["expected_citations"].strip()
    ]


def find_ranks(retriever: Retriever, case: dict[str, Any]) -> dict[str, int | None]:
    """For each expected ID, the rank of its first chunk. None if not in the top 8.

    Only a chunk that belongs to the document counts, not one that just mentions its ID.
    """
    found = [hit.chunk.doc_id for hit in retriever.retrieve(case["query"], max(KS))]
    return {i: found.index(i) + 1 if i in found else None for i in case["expected"]}


def score(ranks_per_case: list[dict[str, int | None]], k: int) -> dict[str, str]:
    """Hit rate: diffs with at least one expected ID in the top k. Recall: share of all IDs."""
    found = [[r is not None and r <= k for r in ranks.values()] for ranks in ranks_per_case]
    return {
        "hit_rate": f"{sum(any(f) for f in found)}/{len(found)}",
        "recall": f"{sum(sum(f) for f in found)}/{sum(len(f) for f in found)}",
    }


def evaluate(retrievers: list[Retriever], cases: list[dict[str, Any]]) -> dict[str, Any]:
    results: dict[str, Any] = {}
    for retriever in retrievers:
        ranks = [find_ranks(retriever, case) for case in cases]
        results[retriever.name] = {
            **{f"top_{k}": score(ranks, k) for k in KS},
            "ranks": {case["diff"]: r for case, r in zip(cases, ranks)},
        }
    return results


def to_markdown(results: dict[str, Any]) -> str:
    lines = [
        "# Retrieval on the dev split",
        "",
        "Query: the changed lines of each diff, not the LLM summary used in reviews.",
        "Top 3 and top 8 count chunks, not documents. Two chunks can come from one document.",
        "Cognee is not measured here, because it needs an API key.",
        "This is a small check that search works. It is too small to pick a winner.",
        "",
        "| retriever | " + " | ".join(f"hit rate top {k} | recall top {k}" for k in KS) + " |",
        "|---|" + "---|---|" * len(KS),
    ]
    for name, r in results.items():
        cells = [r[f"top_{k}"][m] for k in KS for m in ("hit_rate", "recall")]
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    lines += [
        "",
        f"Rank of each expected document (- means not in the top {max(KS)}):",
        "",
        "| diff | expected | " + " | ".join(results) + " |",
        "|---|---|" + "---|" * len(results),
    ]
    first = next(iter(results.values()))["ranks"]
    for diff, ranks in first.items():
        for doc_id in ranks:
            cells = [str(r["ranks"][diff][doc_id] or "-") for r in results.values()]
            lines.append(f"| {diff} | {doc_id} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def main() -> int:
    from dotenv import load_dotenv

    from backend.embeddings import LocalEmbedder

    load_dotenv()
    chunks = chunk_corpus(read_corpus())
    embedder, store = LocalEmbedder(), store_from_env()
    load_chunks(chunks, embedder, store)  # fresh, so results always match the current files
    cases = load_cases()
    for case in cases:
        if embedder.is_too_long(case["query"]):
            print(f"NOTICE: vector search ignores the end of the query for {case['diff']}")

    bm25 = BM25Retriever(chunks)
    vector = VectorRetriever(embedder, store)
    results = evaluate([bm25, vector, HybridRetriever([vector, bm25])], cases)
    report = to_markdown(results)
    (OUT_DIR / "retrieval_dev.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    (OUT_DIR / "retrieval_dev.md").write_text(report, encoding="utf-8")
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
