-- One row per chunk of the knowledge base. backend/vector_store.py runs this file.
-- 384 is the size of the all-MiniLM-L6-v2 embeddings.
-- There is no vector index on purpose: with about 100 rows, comparing all is fast and exact.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS chunks (
    chunk_id  text PRIMARY KEY,
    doc_id    text NOT NULL,
    content   text NOT NULL,
    embedding vector(384) NOT NULL
);
