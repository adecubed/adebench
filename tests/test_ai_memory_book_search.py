"""File-search isolation and ranking tests over synthetic authored inputs."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from adebench.config import CFG
from examples.ai_memory_book_search import SourceSearchAdapter


@unittest.skipUnless(importlib.util.find_spec("memory_book"), "optional native provider is not installed")
class FileSearch(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "workspace"
        self.repo.mkdir()
        path = self.root / "world.json"
        path.write_text(json.dumps({"facts": [{"text": "Copper telescope", "date": None}]}))
        for ctx in [patch.dict(os.environ, {"ADEBENCH_AI_MEMORY_BOOK_WORLD": str(path)}),
                    patch.object(CFG, "door", "topic-catalog"), patch.object(CFG, "repo", self.repo)]:
            ctx.start()
            self.addCleanup(ctx.stop)

    def test_content_only_native_ranking_and_door_isolation(self):
        from memory_book.document_index import Document, DocumentIndex

        files = {f"module{i}.py": f"def process_item_{i}(): pass" for i in range(12)}
        files["needle.py"] = "def unrelated(): pass"
        files["nested/entry.py"] = "def needle(): return 1"
        for name, body in files.items():
            path = self.repo / name
            path.parent.mkdir(exist_ok=True)
            path.write_text(body, encoding="utf-8")
        adapter = SourceSearchAdapter()
        self.addCleanup(adapter.close)
        self.assertEqual(["nested/entry.py"], adapter.file_search("needle", 5))
        self.assertNotIn("needle", adapter.ask("needle")["summary"])
        self.assertEqual([], adapter.file_search("telescope", 5))
        with DocumentIndex(Document(k, files[k]) for k in sorted(files)) as native:
            expected = [r.document.key for r in native.search("process_item", limit=3)]
            self.assertEqual(3, len(expected))
            self.assertEqual(expected, adapter.file_search("process_item", 3))
        self.assertEqual([], adapter.file_search("process_item", 0))

    def test_rebuild_after_authorized_source_changes(self):
        source = self.repo / "example.py"
        source.write_text("lighthouse")
        adapter = SourceSearchAdapter()
        self.addCleanup(adapter.close)
        source.unlink()
        self.assertEqual(["example.py"], adapter.file_search("lighthouse", 1))
        replacement = SourceSearchAdapter()
        self.addCleanup(replacement.close)
        self.assertEqual([], replacement.file_search("lighthouse", 1))

    def test_files_outside_the_declared_scope(self):
        (self.repo / "hidden.py").write_bytes(b"heliotrope\x00")
        (self.repo / "bad.py").write_bytes(b"heliotrope\xff")
        (self.repo / ".credentials.py").write_text("heliotrope")
        (self.repo / "outside.txt").write_text("heliotrope")
        (self.repo / ".private").mkdir()
        (self.repo / ".private" / "inner.py").write_text("heliotrope")
        adapter = SourceSearchAdapter()
        self.addCleanup(adapter.close)
        self.assertEqual([], adapter.file_search("heliotrope", 5))

    def test_non_following_links(self):
        target = self.root / "elsewhere"
        target.mkdir()
        path = target / "external.py"
        path.write_text("limestone")
        try:
            (self.repo / "outside.py").symlink_to(path)
            (self.repo / "other").symlink_to(target, target_is_directory=True)
        except OSError:
            self.skipTest("platform does not allow creating symlinks")
        adapter = SourceSearchAdapter()
        self.addCleanup(adapter.close)
        self.assertEqual([], adapter.file_search("limestone", 5))
