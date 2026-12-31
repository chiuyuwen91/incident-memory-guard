"""Cognee memory client for Incident Memory Guard.

All Cognee and LLM config comes from the environment (handled by Cognee
itself). This file never reads or prints keys.
"""

import asyncio
import sys
from typing import Any

import cognee

from backend.corpus import read_corpus

# New name for the larger knowledge base. The old "incident_guard" dataset may still
# exist on a developer's machine, and the two must not mix.
DATASET_NAME = "incident_guard_v2"


async def _load_data() -> int:
    """Store the whole knowledge base in Cognee with one remember call."""
    documents = read_corpus()
    await cognee.remember(list(documents.values()), dataset_name=DATASET_NAME)
    print(f"Loaded {len(documents)} files into dataset '{DATASET_NAME}'")
    return len(documents)


def load_data() -> int:
    """Load incidents and standards into Cognee. Returns number of files."""
    return asyncio.run(_load_data())


def _entry_text(entry: Any) -> str:
    """Pull the readable text out of one recall entry (shape depends on source)."""
    for field in ("answer", "text", "content"):
        value = getattr(entry, field, None)
        if value:
            return str(value)
    return str(entry)


async def _recall_text(question: str) -> str:
    # 'datasets' limits recall to our own dataset (checked in cognee.recall signature)
    # auto_route=False: the default router returned empty or junk answers for fact questions
    results = await cognee.recall(question, datasets=[DATASET_NAME], auto_route=False)
    return "\n\n".join(_entry_text(r) for r in results)


def recall_text(question: str) -> str:
    """Ask Cognee a question, limited to our own dataset. Plain text out."""
    return asyncio.run(_recall_text(question))


def main(argv: list[str]) -> int:
    if len(argv) >= 2 and argv[1] == "load":
        load_data()
        return 0
    if len(argv) >= 3 and argv[1] == "recall":
        print(recall_text(" ".join(argv[2:])))
        return 0
    print('Usage: python -m backend.memory load | recall "<question>"')
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
