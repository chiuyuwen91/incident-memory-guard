"""List and read the knowledge base files. No Cognee, no network, no keys.

Every retriever should read its documents from here, so they all search the
same library. All documents are synthetic (fictional company).
"""

from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "database" / "data"

# The first 9 documents (4 incidents, 5 rules) share two files. These stay unchanged.
BASE_FILES = ("incidents.md", "standards.md")


def corpus_files() -> list[Path]:
    """All knowledge base files: the two original files, then one file per document."""
    return [
        *(DATA_DIR / name for name in BASE_FILES),
        *sorted((DATA_DIR / "incidents").glob("INC-*.md")),
        *sorted((DATA_DIR / "standards").glob("RULE-*.md")),
    ]


def read_corpus() -> dict[str, str]:
    """Map each file's path inside database/data/ to its text."""
    return {
        path.relative_to(DATA_DIR).as_posix(): path.read_text(encoding="utf-8")
        for path in corpus_files()
    }
