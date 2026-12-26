"""Builds data/index.json from content/*.md. Run it after each change of a page."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.search import INDEX_FILE, build_index  # noqa: E402

index = build_index()
INDEX_FILE.parent.mkdir(exist_ok=True)
INDEX_FILE.write_text(json.dumps(index, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
print(f"{len(index['pages'])} pages, {len(index['passages'])} passages -> {INDEX_FILE}")
