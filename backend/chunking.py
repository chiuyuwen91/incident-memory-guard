"""Cut the knowledge base into small, labeled pieces (chunks).

Short documents stay whole. Long ones are cut into windows of 150 words, and each
window repeats the last 30 words of the one before, so an idea at the border is not lost.
"""

import re
from dataclasses import dataclass

MAX_WORDS = 150  # 256 tokens is the embedding model's limit; 150 words stays under it
OVERLAP_WORDS = 30

# A document starts at "# INC-2084: Title", "## INC-2041: Title" or "RULE-3: Text"
_DOC_START = re.compile(r"^(?:#+ )?(?=((?:INC|RULE)-\d+): )", re.MULTILINE)


@dataclass(frozen=True)
class Chunk:
    chunk_id: str  # for example "INC-2084#2", the second piece of INC-2084
    doc_id: str  # the document this piece belongs to, for example "INC-2084"
    text: str


def split_documents(file_text: str) -> list[tuple[str, str]]:
    """Return (id, text) for each document in one file. Two files hold several."""
    starts = list(_DOC_START.finditer(file_text))
    ends = [m.start() for m in starts[1:]] + [len(file_text)]
    return [(m.group(1), file_text[m.end() : end].strip()) for m, end in zip(starts, ends)]


def chunk_document(doc_id: str, text: str) -> list[Chunk]:
    """Cut one document. Later pieces get the title added, so each piece says what it is."""
    words = list(re.finditer(r"\S+", text))
    title = text.splitlines()[0]
    chunks: list[Chunk] = []
    start = 0
    while True:
        window = words[start : start + MAX_WORDS]
        # Slice the original text, so line breaks and code samples stay as written
        piece = text[window[0].start() : window[-1].end()]
        if chunks:
            piece = f"{title} (continued)\n{piece}"
        chunks.append(Chunk(f"{doc_id}#{len(chunks) + 1}", doc_id, piece))
        if start + MAX_WORDS >= len(words):
            return chunks
        start += MAX_WORDS - OVERLAP_WORDS


def chunk_corpus(files: dict[str, str]) -> list[Chunk]:
    """Chunk every document in every file (the output of corpus.read_corpus)."""
    return [
        chunk
        for file_text in files.values()
        for doc_id, text in split_documents(file_text)
        for chunk in chunk_document(doc_id, text)
    ]
