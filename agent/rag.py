"""Lightweight local retrieval for long brand context.

This intentionally uses simple lexical scoring for v1 so the app can run
without embedding keys. The interface can be swapped for a vector store later.
"""

from __future__ import annotations

from pathlib import Path


def retrieve_brand_context(query: str, docs_dir: Path | str, limit: int = 3) -> list[dict[str, str]]:
    docs_path = Path(docs_dir)
    if not docs_path.exists():
        return []
    terms = {word.lower() for word in query.split() if len(word) > 3}
    scored = []
    for path in docs_path.glob("*.md"):
        text = path.read_text()
        score = sum(text.lower().count(term) for term in terms)
        if score:
            scored.append((score, path.name, text[:1200]))
    scored.sort(reverse=True)
    return [{"source": name, "excerpt": excerpt} for _, name, excerpt in scored[:limit]]
