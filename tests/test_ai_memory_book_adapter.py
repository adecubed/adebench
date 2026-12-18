"""Boundary tests on authored data; no benchmark set or expected answer is read."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from adebench.adapter import required_methods
from adebench.ai_memory_book import AiMemoryBookAdapter, DEFAULT_PROJECT, NO_EVIDENCE
from adebench.config import CFG
from examples.ai_memory_book_run import core_result

SPEC = importlib.util.spec_from_file_location("amb_import", Path(__file__).resolve().parents[1] / "examples/ai_memory_book_import.py")
IMPORTER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(IMPORTER)


class AdapterContract(unittest.TestCase):
    def test_summary_uses_upstream_core_rounding_and_rejects_missing_sections(self):
        # Authored fractions deliberately distinguish site section-rounding
        # from rounding the CLI's weighted total only once.
        sections = [{"name": name, "weight": weight, "score": score,
                     "counts": {}, "measures": {"mean_door_text_chars": 0}}
                    for name, weight, score in (("door", 25, 0.1234), ("updates", 10, 0.3333),
                                                ("time", 10, 0.3333), ("abstention", 10, 0.3333))]
        result = core_result({"sections": sections})
        self.assertEqual(13.0, result["points"])
        self.assertEqual(55, result["denominator"])
        with self.assertRaisesRegex(RuntimeError, "Incomplete Core"):
            core_result({"sections": sections[:-1]})

    def test_complete_protocol_without_loading_provider(self):
        self.assertEqual([], [m for m in required_methods() if not callable(getattr(AiMemoryBookAdapter, m, None))])

    def test_mapping_keeps_original_text_and_ignores_annotations(self):
        world = {"cards": [{"entity": "Workshop", "text": "Preserve  two spaces.", "date": "2022-02-03", "id": "answer-id"}],
                 "facts": [{"text": "The maple bench is square.", "date": None, "id": "secret-answer", "supersedes": "answer-id", "attribute": "answer-hint"}],
                 "corrections": [{"entity": "Workshop", "content": "Keep the source wording."}],
                 "aliases": [{"alias": "room", "canonical": "Workshop"}],
                 "episodes": [{"created_at": "2022-02-04", "input": "Inspect the lamp.", "output": "Lamp checked."}]}
        rows = list(IMPORTER.payloads(world, "p"))
        self.assertEqual(5, len(rows))
        self.assertEqual("Preserve  two spaces.", rows[0]["messages"][0]["content"])
        self.assertEqual("2022-02-03", rows[0]["created_at"])
        self.assertNotIn("created_at", rows[1])
        self.assertEqual({"alias": "room", "canonical": "Workshop"}, json.loads(rows[3]["messages"][0]["content"]))
        self.assertEqual(["user", "assistant"], [m["role"] for m in rows[4]["messages"]])
        self.assertNotIn("secret-answer", json.dumps(rows))
        self.assertNotIn("answer-hint", json.dumps(rows))
        self.assertNotIn("answer-id", json.dumps(rows))


@unittest.skipUnless(importlib.util.find_spec("memory_book"), "optional native provider is not installed")
class NativeBoundary(unittest.TestCase):
    def setUp(self):
        from memory_book._text_backend import NATIVE
        self.assertIsNotNone(NATIVE, "Explicit native validation must not use a reference fallback")
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.database = self.root / "memory.sqlite"
        world = {"cards": [], "facts": [{"id": "hidden-label", "text": "The juniper workshop stores a copper lens.", "date": "2021-02-03"}],
                 "episodes": [{"created_at": "2021-02-04T09:00:00Z", "input": "[test-machine] Inspect the silver frame.", "output": "The frame is intact."}]}
        p = self.root / "world.json"
        p.write_text(json.dumps(world))
        self.receipt = IMPORTER.import_world(p, self.database)
        self.env = patch.dict(os.environ, {"ADEBENCH_AI_MEMORY_BOOK_DB": str(self.database), "ADEBENCH_AI_MEMORY_BOOK_PROJECT": DEFAULT_PROJECT})
        self.env.start()
        self.adapter = AiMemoryBookAdapter()

    def tearDown(self):
        self.adapter.close()
        self.env.stop()
        self.temp.cleanup()

    def test_catalog_metadata_is_independent_of_source_dates(self):
        path = self.root / "catalog.json"
        path.write_text(json.dumps({
            "cards": [{"entity": "Ridge", "text": "The Ridge workshop is local."}],
            "facts": [{"entity": "Ridge", "text": "Ridge runs on solar.",
                       "attribute": "private-annotation", "id": "private-label", "date": "2022-08-22"}],
            "corrections": [{"entity": "Ridge", "content": "Always include Ridge storage."}],
            "aliases": [{"alias": "the_ridge", "canonical": "Ridge"}]}))
        with IMPORTER.load_catalog(path, DEFAULT_PROJECT) as catalog:
            rows = {r["session_id"]: r for r in catalog.records()}
            self.assertEqual(len(rows), 4)
            self.assertEqual([rows[k]["catalog"]["role"] for k in sorted(rows)],
                             ["record", "record", "instruction", "index"])
            self.assertIsNone(rows["source-000000"]["catalog"]["source_date"])
            self.assertNotIn("private-", json.dumps(rows))
            text = catalog.recall("Ridge", current=True)["context"]
            self.assertIn("[undated] USER: The Ridge workshop", text)
            self.assertIn("[source 2022-08-22] USER: Ridge runs", text)

    def test_topic_catalog_delivers_literal_python_context(self):
        world = self.root / "world.json"
        with patch.dict(os.environ, {"ADEBENCH_AI_MEMORY_BOOK_WORLD": str(world)}), patch.object(CFG, "door", "topic-catalog"):
            adapter = AiMemoryBookAdapter()
            self.addCleanup(adapter.close)
            with IMPORTER.load_catalog(world, DEFAULT_PROJECT) as client:
                for query in ("juniper workshop copper lens", "silver frame", "zxqvbnm"):
                    expected = client.recall(query, current=True, compact=True, short_refs=True)
                    text, response = adapter.door_text(query, CFG.door)
                    self.assertEqual(text, expected["context"])
                    self.assertEqual(response["summary"], text)
                    self.assertEqual(response["citations"], expected["citations"])
                    for label, entry in response["citations"].items():
                        hit = expected["results"][entry["result_index"]]
                        self.assertEqual(label, hit["citation"])
                        self.assertEqual(hit["text"], text[entry["start"]:entry["end"]])
                    for field in response["semantic"]:
                        self.assertIn(field["content"], text)
            key = adapter.write_fact("New lanterns hang on the workshop door.")
            answer = adapter.ask("lanterns")
            self.assertIn(" undated] USER: New lanterns", answer["summary"])
            self.assertTrue(any(x["source_date"] is None for x in answer["citations"].values()))
            self.assertTrue(adapter.forget_memory(key))
            self.assertTrue(adapter.health_report()[0]["catalog_sources_unchanged"])

    def test_literal_door_matches_native_cli_with_defaults(self):
        for query in ("juniper workshop copper lens", "silver frame", "zxqvbnm"):
            with self.subTest(query=query):
                got, answer = self.adapter.door_text(query, "recall")
                cmd = [sys.executable, "-m", "memory_book", "--db", str(self.database), "recall", query, "--project", DEFAULT_PROJECT]
                cli = subprocess.run(cmd, check=True, capture_output=True, text=True)
                self.assertEqual(cli.stdout.removesuffix("\n"), got)
                self.assertEqual(got, answer["summary"])
                self.assertLessEqual(len(got), 2400)
        self.assertEqual(NO_EVIDENCE, self.adapter.ask("zxqvbnm")["summary"])

    def test_snapshot_matches_cli_and_ask_including_abstention(self):
        a = self.adapter
        a.import_memory("ValleyRelay mode is teal.", "2023-03-01")
        a.import_memory("ValleyRelay mode is azure.", "2023-03-02")
        prompt = "What is the ValleyRelay mode?"
        with patch.object(CFG, "door", "current-snapshot"):
            for query in (prompt, "Which MeadowLoft mode is selected?"):
                with self.subTest(query=query):
                    got, answer = a.door_text(query, CFG.door)
                    cmd = [sys.executable, "-m", "memory_book", "--db", str(self.database),
                           "recall", query, "--project", a.project, "--current-snapshot"]
                    cli = subprocess.run(cmd, check=True, capture_output=True, text=True)
                    self.assertEqual(cli.stdout.removesuffix("\n"), got)
                    self.assertEqual(a.ask(query)["summary"], got)
                    self.assertEqual(answer["summary"], got)
                    if query == prompt:
                        self.assertIn("azure", got)
                        self.assertNotIn("teal", got)
                    else:
                        self.assertEqual(NO_EVIDENCE, got)
            self.assertIn("--current-snapshot", a.health_report()[0]["cli"])
            self.assertEqual(a.measured_doors(), ["current-snapshot"])
            self.assertEqual({t["door"] for t in a.traces()}, {"current-snapshot"})
        with patch.object(CFG, "door", "recall"):
            self.assertIn("teal", a.ask(prompt)["summary"])
            self.assertNotIn("--current-snapshot", a.health_report()[0]["cli"])
        self.assertEqual(a.stored_mentions("teal"), 1)

    def test_import_is_fresh_and_dates_are_native(self):
        self.assertEqual(2, self.receipt["records"])
        with self.assertRaises(FileExistsError):
            IMPORTER.import_world(self.root / "world.json", self.database)
        self.assertEqual(["2021-02-04"], self.adapter.recent_days(3))
        self.assertEqual(1, self.adapter.signed_episodes("[test-machine]"))
        self.assertEqual(0, self.adapter.stored_mentions("hidden-label"))
        self.assertEqual((0, 0), self.adapter.event_date_share())

    def test_native_write_delete_and_project_isolation(self):
        a = self.adapter
        a.book.ingest({"project": "other-project", "session_id": "outside", "messages": [{"role": "user", "content": "Private obsidian telescope."}]})
        self.assertEqual(NO_EVIDENCE, a.ask("obsidian telescope")["summary"])
        source_id = a.import_memory("A violet calibration gauge is available.", "2019-06-07")
        self.assertIn("violet", a.ask("violet calibration gauge")["summary"])
        self.assertEqual("2019-06-07", a.book.get_session(a.project, source_id)["created_at"][:10])
        self.assertTrue(a.forget_memory(source_id))
        self.assertEqual(NO_EVIDENCE, a.ask("violet calibration gauge")["summary"])
        self.assertEqual(1, len(a.book.export(project="other-project")))


if __name__ == "__main__":
    unittest.main()
