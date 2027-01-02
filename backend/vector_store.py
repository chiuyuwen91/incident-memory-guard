"""Store chunk embeddings in Postgres (pgvector) and find the closest ones.

Load the knowledge base with: python -m backend.vector_store
"""

import os
import sys
from pathlib import Path

import psycopg

from backend.chunking import Chunk, chunk_corpus
from backend.corpus import read_corpus
from backend.retrieval import Hit

SCHEMA = Path(__file__).resolve().parents[1] / "database" / "schema.sql"
CONNECT_TIMEOUT_SECONDS = 5
QUERY_TIMEOUT_MS = 10_000


def _to_pgvector(vector: list[float]) -> str:
    """pgvector reads a vector from text such as [0.1,0.2]."""
    return "[" + ",".join(str(x) for x in vector) + "]"


class PgVectorStore:
    def __init__(self, url: str):
        self._url = url

    def _connect(self) -> psycopg.Connection:
        conn = psycopg.connect(self._url, connect_timeout=CONNECT_TIMEOUT_SECONDS)
        conn.execute("SELECT set_config('statement_timeout', %s, false)", (str(QUERY_TIMEOUT_MS),))
        conn.commit()
        return conn

    def replace_all(self, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        """Replace the stored chunks in one transaction. If it fails, the old rows stay."""
        rows = [
            (c.chunk_id, c.doc_id, c.text, _to_pgvector(v))
            for c, v in zip(chunks, vectors, strict=True)
        ]
        with self._connect() as conn:
            conn.execute(SCHEMA.read_text(encoding="utf-8"))
            conn.execute("DELETE FROM chunks")
            with conn.cursor() as cur:
                cur.executemany(
                    "INSERT INTO chunks (chunk_id, doc_id, content, embedding)"
                    " VALUES (%s, %s, %s, %s::vector)",
                    rows,
                )

    def search(self, vector: list[float], k: int) -> list[Hit]:
        """The k closest chunks. <=> is cosine distance, so similarity is 1 minus it."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT chunk_id, doc_id, content, 1 - (embedding <=> %(v)s::vector)"
                " FROM chunks ORDER BY embedding <=> %(v)s::vector, chunk_id LIMIT %(k)s",
                {"v": _to_pgvector(vector), "k": k},
            ).fetchall()
        if not rows:
            # An empty library must be an error. Otherwise every review would look safe.
            raise RuntimeError("No chunks are stored. Run: make load-vectors")
        return [Hit(Chunk(chunk_id, doc_id, text), score) for chunk_id, doc_id, text, score in rows]


def load_chunks(chunks: list[Chunk], embedder, store: PgVectorStore) -> None:
    """Embed and store all chunks. Stops if the model would ignore the end of a chunk."""
    too_long = [c.chunk_id for c in chunks if embedder.is_too_long(c.text)]
    if too_long:
        raise ValueError(f"Chunks over the embedding model's limit: {too_long}")
    store.replace_all(chunks, embedder.embed([c.text for c in chunks]))


def store_from_env() -> PgVectorStore:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set. See .env.example")
    return PgVectorStore(url)


def main() -> int:
    from dotenv import load_dotenv

    from backend.embeddings import LocalEmbedder

    load_dotenv()
    chunks = chunk_corpus(read_corpus())
    load_chunks(chunks, LocalEmbedder(), store_from_env())
    print(f"Loaded {len(chunks)} chunks into Postgres")
    return 0


if __name__ == "__main__":
    sys.exit(main())
