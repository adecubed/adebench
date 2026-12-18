"""AI-Memory-Book's native lexical recall, with two CLI doors and one Python door.

For topic-catalog use a source checkout and set ADEBENCH_AI_MEMORY_BOOK_WORLD
to the original world.json. The Python TopicCatalog.recall(current=True, compact=True, short_refs=True) API
returns the delivered text verbatim. Short references replace the project,
page and session headers with local citations. Source text and source dates
are preserved. Resolve citations in the structured response.
Compact lookup redirects explicit
unambiguous alias keys and omits short undated assertions with same-topic
field/value overlap in a longer displayed source. Partial matches can lose
qualifiers. Each run loads a fresh in-memory book.
The catalog uses the caller's entity labels and source roles. Cards, facts
and episodes remain records. Corrections are instructions. Aliases are index
entries shown on literal key requests. The catalog can omit cross-topic hits,
instructions and unrequested index entries at read time. Dates are only shown
when explicitly supplied by the source. No date is assigned to undated facts.
The native defaults and current-snapshot limitations below also apply.

For CLI doors install the pinned public provider, then set ADEBENCH_AI_MEMORY_BOOK_DB to a
dedicated database. The importer refuses an existing database. This adapter
uses MemoryBook.ingest/recall/delete_session/export without a model, reranker,
query rewriting, custom threshold or knowledge of a benchmark case.

The default `recall` door uses ordinary `memory-book recall`. The optional
`current-snapshot` door enables the provider's --current-snapshot flag. This
filters returned excerpts by literal names, newer single-valued statements,
corroborated version changes and repeated dialogue. Both doors return CLI
stdout excluding its final newline. The 2,400-character budget, five-result
limit, adaptive segmentation, cache and temporal inference stay at defaults.
No timestamp is prepended by this adapter.

Original cards/facts are ordinary native source sessions, not generated entity
cards. Date/day inspection reads native exported source metadata; it is not a
new date-filtered recall route. The provider has no separate fact-event-date
registry, entity-card API, graph, repository-file search or TTL working store.
Those optional capabilities are reported as unsupported. No supersession
metadata is implemented in the wrapper: the unchanged engine receives the
original source text and dates, including historical/contradictory records.

The optional updates, imported-date and write-back probes use the same native
ingest path as ordinary writes. Every new write gets a new opaque source ID;
the wrapper does not decide which earlier statement a sentence replaces.
"""
from __future__ import annotations

import os
import time
import uuid
from pathlib import Path
from typing import Any

from adebench.config import CFG, local_day


NO_EVIDENCE = "No matching evidence within this budget."
DEFAULT_PROJECT = "adebench-memory"


class AiMemoryBookAdapter:
    def __init__(self) -> None:
        # Lazy imports keep the ordinary adebench installation model-free and
        # do not require an optional provider just to inspect its contract.
        from memory_book import MemoryBook
        from memory_book._text_backend import NATIVE

        if NATIVE is None:
            raise RuntimeError("AI-Memory-Book native text backend is required")
        self.project = os.environ.get("ADEBENCH_AI_MEMORY_BOOK_PROJECT", DEFAULT_PROJECT)
        self._traces: list[dict] = []
        self.catalog = CFG.door == "topic-catalog"
        if self.catalog:
            from examples.ai_memory_book_import import load_catalog
            world = os.environ.get("ADEBENCH_AI_MEMORY_BOOK_WORLD")
            if not world:
                raise ValueError("topic-catalog requires ADEBENCH_AI_MEMORY_BOOK_WORLD")
            self.book = load_catalog(Path(world), self.project)
            self._original = self.book.records()
            return
        path = os.environ.get("ADEBENCH_AI_MEMORY_BOOK_DB")
        if not path:
            raise ValueError("ADEBENCH_AI_MEMORY_BOOK_DB must name a dedicated database")
        if not Path(path).is_file():
            raise ValueError("Import a fresh database before loading the adapter")
        self.book = MemoryBook(path)

    def close(self) -> None:
        self.book.close()

    def _records(self) -> list[dict]:
        return self.book.records() if self.catalog else self.book.export(project=self.project)

    def health(self) -> bool:
        if self.catalog:
            self.book.records()
        else:
            self.book.stats()
        return True

    def warm_up(self) -> float | None:
        before = time.perf_counter()
        self.ask("memory")
        return (time.perf_counter() - before) * 1000

    def doors(self) -> list[str]:
        return ["topic-catalog"] if self.catalog else ["recall", "current-snapshot"]

    def _active_door(self) -> str:
        return CFG.door if CFG.door in self.doors() else "recall"

    def door_cut(self, door: str) -> int | None:
        if door not in self.doors():
            raise ValueError(f"Unknown recall door: {door}")
        return 2400

    def _answer(self, query: str, door: str) -> dict:
        started = time.perf_counter()
        if self.catalog:
            native = self.book.recall(query, current=True, compact=True, short_refs=True)
        elif door == "current-snapshot":
            from memory_book.current_snapshot import recall
            native = recall(self.book, query, project=self.project)
        else:
            native = self.book.recall(query, project=self.project)
        semantic, episodic = [], []
        for item in native["results"]:
            refs = item["source_refs"]
            sources = {ref["session_id"] for ref in refs}
            rendered = item["display_text"] if self.catalog else item["text"]
            sessions = (self.book.source(sid) if self.catalog else self.book.get_session(self.project, sid)
                        for sid in sources)
            is_exchange = any(m["role"] == "assistant" for s in sessions for m in s["messages"])
            # Metadata adapts only the evidence already returned. It never
            # fetches extra source text to enlarge the measured answer.
            if is_exchange:
                episodic.append({"input_summary": rendered, "output_summary": "",
                                 "created_at": item["created_at"]})
            else:
                semantic.append({"source": "ai-memory-book:lexical", "content": rendered})
        literal = native["context"] if self.catalog else (native["context"] or NO_EVIDENCE)
        elapsed = (time.perf_counter() - started) * 1000
        self._traces.append({"door": door, "ms": elapsed, "chars": len(literal), "http": 200})
        references = {"citations": native["citations"]} if self.catalog else {}
        return {**references, "summary": literal, "cards": [], "semantic": semantic,
                "episodic": episodic, "_ms": elapsed}

    def ask(self, query: str) -> dict:
        return self._answer(query, self._active_door())

    def door_text(self, query: str, door: str) -> tuple[str, dict]:
        self.door_cut(door)
        answer = self._answer(query, door)
        return answer["summary"], answer

    def _write(self, messages: list[dict], written_at: str | None = None) -> str:
        source_id = uuid.uuid4().hex
        payload = {"project": self.project, "session_id": source_id,
                   "title": "Memory", "task_title": "Memory", "messages": messages}
        if written_at is not None:
            payload["created_at"] = written_at
        self.book.ingest(payload)
        return source_id

    def write_fact(self, text: str) -> str:
        return self._write([{"role": "user", "content": text}])

    def import_memory(self, text: str, written_at: str) -> str:
        return self._write([{"role": "user", "content": text}], written_at)

    def ingest_exchange(self, question: str, answer: str) -> str:
        return self._write([{"role": "user", "content": question},
                            {"role": "assistant", "content": answer}])

    def forget_memory(self, memory_id: str) -> bool:
        if self.catalog:
            return self.book.forget(memory_id)
        return self.book.delete_session(self.project, memory_id)

    def settle(self) -> None:
        # Native ingestion commits synchronously.
        pass

    def stored_mentions(self, phrase: str) -> int:
        needle = phrase.casefold()
        return sum(needle in m["content"].casefold()
                   for s in self._records() for m in s["messages"])

    def _episodes(self) -> list[dict]:
        return [s for s in self._records()
                if any(m["role"] == "assistant" for m in s["messages"])]

    def recent_days(self, n: int) -> list[str]:
        return sorted({local_day(s["created_at"]) for s in self._episodes()}, reverse=True)[:n]

    def episodes_of_day(self, day: str, limit: int) -> list[dict]:
        return [{"created_at": s["created_at"]} for s in self._episodes()
                if local_day(s["created_at"]) == day][:limit]

    def signed_episodes(self, prefix: str) -> int:
        return sum(any(m["content"].startswith(prefix) for m in s["messages"])
                   for s in self._episodes())

    def event_date_share(self) -> tuple[int, int]:
        # created_at preserves a supplied source date, but the native schema
        # does not distinguish explicit fact-event dates from write dates.
        # Do not count all write timestamps as event-date coverage.
        return (0, 0)

    def cards(self) -> list[dict]:
        return []

    def corrections(self) -> list[dict]:
        return []

    def aliases(self) -> list[dict]:
        return []

    def update_trace(self) -> dict:
        return {"mechanism": "native source ingestion; no wrapper supersession"}

    def working_write(self, session: str, key: str, value: str, ttl_hours: int) -> bool:
        return False

    def working_read(self, session: str, key: str) -> Any:
        return None

    def working_clear(self, session: str) -> None:
        pass

    def working_age_minutes(self, session: str, key: str) -> float | None:
        return None

    def file_search(self, query: str, limit: int) -> list[str]:
        return []

    def graph_edges(self, entity: str) -> int:
        return 0

    def graph_orphans(self) -> tuple[int, int]:
        return (0, 0)

    def graph_counts(self) -> dict:
        return {"nodes": 0, "edges": 0}

    def health_report(self) -> tuple[dict, list[str]]:
        from memory_book import __version__

        snapshot = self.catalog or self._active_door() == "current-snapshot"
        warnings = ["Core-only evaluation. Entity cards, graph, file search and TTL working memory are not implemented.",
                    "Day/date inspection uses native exported metadata. Recall text is not re-rendered.",
                    "No separate event-date coverage registry. Source created_at values are retained."]
        if snapshot:
            warnings.append("Opt-in filtering assumes single-valued settings. A later session date can be "
                            "a write time. Aliases, history and correct previous answers can be lost.")
        extra = {}
        if self.catalog:
            extra = {"python_api": "TopicCatalog.recall(current=True, compact=True, short_refs=True)", "store": "in-memory",
                     "catalog_short_refs": True,
                     "catalog_sources_unchanged": self.book.records() == self._original,
                     "catalog_labels": "entity or alias from source, cards/facts/episodes are records",
                     "catalog_roles": "corrections are instructions, aliases are index entries"}
            warnings.extend(["Instructions and unrequested index keys stay outside the factual context.",
                             "Compact lookup follows aliases and suppresses undated field/value overlaps.",
                             "Topic filtering may omit related facts. Labels show explicit source dates only."])
        return ({**extra, "provider": "AI-Memory-Book", "provider_version": __version__,
                 "text_backend": "native", "door": self._active_door(),
                 "cli": None if self.catalog else ("memory-book recall --current-snapshot" if snapshot else "memory-book recall"),
                 "budget_chars": 2400, "limit": 5, "segmentation": "adaptive",
                 "temporal": "auto", "semantic": False, "cache_size": 128,
                 "model_calls": 0, "external_service_calls": 0,
                 "source_sessions": len(self._records())}, warnings)

    def measured_doors(self) -> list[str]:
        return [self._active_door()]

    def traces(self) -> list[dict]:
        return list(self._traces)

    def probe_doors(self, questions: list[str]) -> None:
        pass

    def declared_bytes(self) -> int | None:
        return None
