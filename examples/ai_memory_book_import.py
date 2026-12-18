"""Import a world unchanged into a fresh native AI-Memory-Book store.

Only world.json is read. Cards, original fact text, correction text and episode
messages pass through unchanged. Aliases have no prose field; their two original
fields are serialized as JSON. No question, expected answer, forbidden value,
case ID, set-specific name or supersession annotation reaches the retriever.
Original fact/card IDs are replaced by neutral sequential native source IDs.
Dates use the provider's existing created_at path. Only the optional catalog
also consumes topic labels and the original source group.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adebench.ai_memory_book import DEFAULT_PROJECT


def payloads(world: dict, project: str):
    records = []
    for card in world.get("cards", []):
        records.append((card["entity"], card.get("date"), [{"role": "user", "content": card["text"]}]))
    for fact in world.get("facts", []):
        records.append(("Memory", fact.get("date"), [{"role": "user", "content": fact["text"]}]))
    for item in world.get("corrections", []):
        records.append((item["entity"], None, [{"role": "user", "content": item["content"]}]))
    for alias in world.get("aliases", []):
        text = json.dumps({"alias": alias["alias"], "canonical": alias["canonical"]}, ensure_ascii=False)
        records.append(("Memory", None, [{"role": "user", "content": text}]))
    for episode in world.get("episodes", []):
        records.append(("Memory", episode["created_at"], [
            {"role": "user", "content": episode["input"]},
            {"role": "assistant", "content": episode["output"]}]))
    for ordinal, (title, date, messages) in enumerate(records):
        payload = {"project": project, "session_id": f"source-{ordinal:06d}",
                   "title": title, "task_title": title, "messages": messages}
        if date:
            payload["created_at"] = date
        yield payload


def load_catalog(world_path: Path, project: str):
    """Load the same text, session IDs and dates into a fresh in-memory catalog.

    Map the publisher's source group and topic to provider metadata. Facts and
    cards remain records regardless of age or topic. No fact ID, supersession,
    attribute or case is inspected.
    """
    from memory_book.topic_catalog import TopicCatalog

    world = json.loads(world_path.read_bytes())
    tags = ((role, (item.get(key) or "") if key else "")
            for group, role, key in [("cards", "record", "entity"), ("facts", "record", "entity"),
                                     ("corrections", "instruction", "entity"), ("aliases", "index", "alias"),
                                     ("episodes", "record", None)]
            for item in world.get(group, []))
    book = TopicCatalog(project)
    try:
        targets = iter(a["canonical"] for a in world.get("aliases", []))
        for row, (role, topic) in zip(payloads(world, project), tags, strict=True):
            book.ingest(row, role=role, topic=topic, redirect_to=next(targets) if role == "index" else "")
    except Exception:
        book.close()
        raise
    return book


def import_world(world_path: Path, database: Path, project: str = DEFAULT_PROJECT) -> dict:
    from memory_book import MemoryBook
    from memory_book._text_backend import NATIVE

    if NATIVE is None:
        raise RuntimeError("The native text backend is required")
    if not database.parent.is_dir():
        raise ValueError("Database parent must already exist")
    if any(Path(str(database) + suffix).exists() for suffix in ("", "-wal", "-shm")):
        raise FileExistsError("Refusing to overwrite a database or its sidecars")
    original = world_path.read_bytes()
    world = json.loads(original)
    records = list(payloads(world, project))
    # Reserve only the new file. Existing user data are never reset or reused.
    fd = os.open(database, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    with MemoryBook(database) as book:
        for payload in records:
            book.ingest(payload)
        count = len(book.export(project=project))
        if count != len(records):
            raise RuntimeError("Not every original world record was ingested")
        actual = book.export(project=project)
    return {"world_sha256": hashlib.sha256(original).hexdigest(),
            "records": count, "source_ids": [p["session_id"] for p in records],
            "groups": {k: len(world.get(k, [])) for k in ("cards", "facts", "corrections", "aliases", "episodes")},
            "native_export_sha256": hashlib.sha256(json.dumps(actual, ensure_ascii=False, sort_keys=True).encode()).hexdigest(),
            "question_or_gold_inputs": False, "provider_defaults_unchanged": True}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", type=Path, required=True)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--project", default=DEFAULT_PROJECT)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    if args.receipt.exists():
        raise FileExistsError("Import receipt must be new")
    receipt = import_world(args.set / "world.json", args.database, args.project)
    with args.receipt.open("x", encoding="utf-8") as stream:
        json.dump(receipt, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    print(json.dumps({"imported": receipt["records"], "world_sha256": receipt["world_sha256"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
