"""Optional file-search extension for the AI-Memory-Book adapter.

Supply --repo with one trusted, authorized source tree. Build an in-memory
DocumentIndex of regular UTF-8 Python files, using the relative path as an
opaque document key. No filename matching, AST extraction, query rewriting
or client reranking. File search and the ordinary memory door use separate
stores. Rebuild after file or permission changes. Use the file-search
extension only from a source checkout of ADEBench.
"""
from __future__ import annotations

import os
from pathlib import Path

from adebench.ai_memory_book import AiMemoryBookAdapter
from adebench.config import CFG


def _documents(root: Path):
    from memory_book.document_index import Document

    if root.is_symlink() or not root.is_dir():
        raise ValueError("Provide a directory that is not a symlink")
    root = root.resolve(strict=True)
    for folder, dirs, files in os.walk(root, followlinks=False):
        directory = Path(folder)
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in
                         {"__pycache__", "venv", "venvs", "node_modules", "site-packages"})
        for name in sorted(files):
            if name.startswith(".") or not name.endswith(".py"):
                continue
            path = directory / name
            if path.is_symlink() or not path.is_file():
                continue
            try:
                text = path.read_bytes().decode("utf-8")
            except UnicodeDecodeError:
                continue
            if text.strip() and "\x00" not in text:
                yield Document(path.relative_to(root).as_posix(), text)


class SourceSearchAdapter(AiMemoryBookAdapter):
    """Add a separate file index to the existing recall and write surfaces."""

    def __init__(self) -> None:
        from memory_book.document_index import DocumentIndex

        if CFG.repo is None:
            raise ValueError("Supply --repo for the source search extension")
        super().__init__()
        try:
            self._files = DocumentIndex(_documents(CFG.repo))
        except Exception:
            super().close()
            raise

    def close(self) -> None:
        self._files.close()
        super().close()

    def file_search(self, query: str, limit: int) -> list[str]:
        return [hit.document.key for hit in self._files.search(query, limit=limit)]

    def health_report(self) -> tuple[dict, list[str]]:
        details, warnings = super().health_report()
        warnings = [w for w in warnings if not w.startswith("Core-only evaluation.")]
        warnings.append("Core plus file search. Cards, graph and TTL working memory are unmeasured.")
        details.update(file_search="memory_book.document_index.DocumentIndex.search",
                       file_scope="separate in-memory index of regular UTF-8 .py files",
                       file_policy="no symlinks, hidden files, hidden directories, virtual environments or dependency trees")
        return details, warnings
