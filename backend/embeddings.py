"""Turn text into embeddings with a small model that runs on this machine. No API key."""

from fastembed import TextEmbedding

# The same model that Cognee uses (see .env.example). Changing it breaks stored data.
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
DIMENSIONS = 384


class LocalEmbedder:
    def __init__(self) -> None:
        self._model = TextEmbedding(MODEL_NAME)  # downloads about 90 MB the first time

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [vector.tolist() for vector in self._model.embed(texts)]

    def is_too_long(self, text: str) -> bool:
        """True if the model would silently ignore the end of this text (over 256 tokens)."""
        return bool(self._model.model.tokenizer.encode(text).overflowing)
