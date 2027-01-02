"""The shared interface for search methods, plus vector search and hybrid search.

Every retriever has a name and one method: retrieve(query, k) -> list of Hit, best first.
Scores are only comparable inside one retriever. Each method uses its own scale.
"""

from dataclasses import dataclass
from typing import Protocol

from backend.chunking import Chunk

RRF_K = 60  # commonly used value, not tuned
POOL = 20  # how many results hybrid takes from each method before combining


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float


class Retriever(Protocol):
    name: str

    def retrieve(self, query: str, k: int) -> list[Hit]: ...


class VectorRetriever:
    """Find chunks with a similar meaning. The score is cosine similarity."""

    name = "vector"

    def __init__(self, embedder, store):
        self._embedder = embedder
        self._store = store

    def retrieve(self, query: str, k: int) -> list[Hit]:
        [vector] = self._embedder.embed([query])
        return self._store.search(vector, k)


def fuse(rankings: list[list[Hit]], k: int) -> list[Hit]:
    """Reciprocal rank fusion: each list gives a chunk 1 / (60 + its rank). Add them up."""
    chunks: dict[str, Chunk] = {}
    scores: dict[str, float] = {}
    for hits in rankings:
        for rank, hit in enumerate(hits, start=1):
            chunk_id = hit.chunk.chunk_id
            chunks[chunk_id] = hit.chunk
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1 / (RRF_K + rank)
    order = sorted(scores, key=lambda chunk_id: (-scores[chunk_id], chunk_id))
    return [Hit(chunks[chunk_id], scores[chunk_id]) for chunk_id in order[:k]]


class HybridRetriever:
    """Ask several retrievers the same question and combine their rankings."""

    name = "hybrid"

    def __init__(self, retrievers: list[Retriever]):
        self._retrievers = retrievers

    def retrieve(self, query: str, k: int) -> list[Hit]:
        return fuse([r.retrieve(query, max(k, POOL)) for r in self._retrievers], k)
