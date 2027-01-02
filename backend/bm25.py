"""BM25: rank chunks by the words they share with the query.

score = sum over query words of: rarity * frequency, where
- rarity (IDF): a word found in few chunks is worth more than a common one,
- frequency: more occurrences help, but less and less each time (K1),
- long chunks are discounted, because they contain more words by chance (B).
"""

import math
import re
from collections import Counter

from backend.chunking import Chunk
from backend.retrieval import Hit

K1 = 1.2  # common default, not tuned
B = 0.75  # common default, not tuned


def tokenize(text: str) -> list[str]:
    """Lowercase words and numbers. Code names are split: maxRetries and max_retries match."""
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    return re.findall(r"[a-z0-9]+", text.lower())


class BM25Retriever:
    name = "bm25"

    def __init__(self, chunks: list[Chunk]):
        if not chunks:
            raise ValueError("BM25 needs at least one chunk")
        self._chunks = chunks
        self._counts = [Counter(tokenize(c.text)) for c in chunks]
        self._lengths = [sum(counts.values()) for counts in self._counts]
        self._average_length = sum(self._lengths) / len(chunks)
        # For each word, in how many chunks does it appear?
        self._chunks_with = Counter(word for counts in self._counts for word in counts)

    def _rarity(self, word: str) -> float:
        n = self._chunks_with[word]
        return math.log(1 + (len(self._chunks) - n + 0.5) / (n + 0.5))

    def _score(self, words: set[str], i: int) -> float:
        length_factor = K1 * (1 - B + B * self._lengths[i] / self._average_length)
        total = 0.0
        for word in words:
            count = self._counts[i][word]
            total += self._rarity(word) * count * (K1 + 1) / (count + length_factor)
        return total

    def retrieve(self, query: str, k: int) -> list[Hit]:
        words = set(tokenize(query))  # a word repeated in the query counts once
        hits = [Hit(c, self._score(words, i)) for i, c in enumerate(self._chunks)]
        hits = [h for h in hits if h.score > 0]  # no shared word means no match
        return sorted(hits, key=lambda h: (-h.score, h.chunk.chunk_id))[:k]
