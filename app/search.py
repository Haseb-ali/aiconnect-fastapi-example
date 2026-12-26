"""Cuts the Markdown pages into passages under headings and searches them with BM25."""

import json
import re
from pathlib import Path

from rank_bm25 import BM25Okapi

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT / "content"
INDEX_FILE = ROOT / "data" / "index.json"
MAX_PASSAGE_CHARS = 900
PAGE_CHUNK_CHARS = 6000

STOPWORDS = set(
    "a an and are as at be by can do does for from how i if in is it me my of on or our "
    "that the this to we what when where which who will with you your".split()
)


def tokenize(text: str) -> list[str]:
    words = re.findall(r"\w+", text.lower())
    # A light plural rule, so "invoices" finds "invoice".
    return [
        w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in words if w not in STOPWORDS
    ]


def split_text(text: str) -> list[str]:
    """Groups paragraphs into parts of at most MAX_PASSAGE_CHARS."""
    parts: list[str] = []
    for paragraph in re.split(r"\n\s*\n", text.strip()):
        for start in range(0, len(paragraph), MAX_PASSAGE_CHARS):
            piece = paragraph[start : start + MAX_PASSAGE_CHARS]
            if parts and len(parts[-1]) + len(piece) + 2 <= MAX_PASSAGE_CHARS:
                parts[-1] += "\n\n" + piece
            else:
                parts.append(piece)
    return [part for part in parts if part.strip()]


def build_index(content_dir: Path = CONTENT_DIR) -> dict:
    pages, passages = {}, []
    for file in sorted(content_dir.glob("*.md")):
        source = file.read_text(encoding="utf-8").strip()
        title_line, _, body = source.partition("\n")
        title, path = title_line.removeprefix("# ").strip(), f"/docs/{file.stem}"
        pages[path] = {"title": title, "text": body.strip()}
        # re.split with one group gives [intro, heading, text, heading, text, ...]
        sections = re.split(r"^## +(.+)$", body, flags=re.M)
        headed = [(title, sections[0]), *zip(sections[1::2], sections[2::2], strict=True)]
        for heading, text in headed:
            for part in split_text(text):
                passages.append({"path": path, "title": title, "heading": heading.strip(), "text": part})
    return {"pages": pages, "passages": passages}


class DocsIndex:
    def __init__(self, index: dict):
        self.pages: dict[str, dict] = index["pages"]
        self.passages: list[dict] = index["passages"]
        # The title and the heading count twice, since they say what a passage is about.
        self._tokens = [tokenize(f"{p['title']} {p['heading']} " * 2 + p["text"]) for p in self.passages]
        self._bm25 = BM25Okapi(self._tokens)

    def search(self, query: str, limit: int = 5) -> list[dict]:
        words = set(tokenize(query))
        scores = self._bm25.get_scores(list(words))
        # A passage must share a word with the query. BM25Okapi can score a very common word at 0 or below,
        # so the score alone does not tell a match from a miss.
        hits = [i for i, tokens in enumerate(self._tokens) if words.intersection(tokens)]
        hits.sort(key=lambda i: scores[i], reverse=True)
        return [self.passages[i] for i in hits[:limit]]

    def read(self, path: str, offset: int = 0) -> dict | None:
        page = self.pages.get(path)
        if page is None:
            return None
        end = offset + PAGE_CHUNK_CHARS
        return {
            "path": path,
            "title": page["title"],
            "text": page["text"][offset:end],
            "next_offset": end if end < len(page["text"]) else None,
        }


def load_index() -> DocsIndex:
    return DocsIndex(json.loads(INDEX_FILE.read_text(encoding="utf-8")))
