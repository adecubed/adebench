# Memories measured: notes from each run

What each run on the synthetic set found, memory by memory, with the commands to reproduce
it. The numbers here are the ones of each memory's own run and version of adebench; the
current board is on [adebench.dev](https://adebench.dev) and in the
[README](../README.md#the-leaderboard).

## Second real memory: gbrain

[`adebench/gbrain.py`](../adebench/gbrain.py) is the adapter for
[gbrain](https://github.com/garrytan/gbrain). Everything goes through `gbrain call <tool>
'<json>'`, the local dispatch of its MCP tools, so the adapter sees what an agent sees: no
gbrain code is imported. Two doors: `search` (hybrid retrieval plus the facts `recall`
returns, no cut) and `pack` (`context_pack`, budget-packed). Entity pages are the cards, the
memory verbs `remember` / `recall` / `forget` are the working memory, the chronicle gives the
dated episodes, links and backlinks the graph, and `gbrain --tools-json` the declared bytes.
Corrections, aliases, a live-state key and a repository do not exist there: those cases are
SKIP, and the report says so. gbrain's own match evidence (`evidence`, `create_safety`) is
passed on: when every hit is a weak semantic neighbour, the door delivers two neighbours and
flags the unknown terms, which is what the abstention section looks for.

To run the same golden set on both memories:

```bash
bun install -g github:garrytan/gbrain#latest-stable
gbrain init --pglite --non-interactive --path ~/.gbrain/adebench-synthetic \
    --embedding-model ollama:nomic-embed-text --embedding-dimensions 768
python examples/gbrain_import.py            # the synthetic memory, page by page
ADEBENCH_LIVE_STATE_KEY= python -m adebench --adapter adebench.gbrain:GbrainAdapter \
    --cases sets/quick/cases --history /tmp/gbrain-run --write-back
```

Two reports side by side, scored on the sections both measured:

```bash
python -m adebench.compare history/brain.json /tmp/gbrain-run/gbrain.json brain gbrain
```

On the synthetic golden set gbrain 0.50 scores 75.4 of the 90 points it can be measured on
(`file_search` needs a repository); the report is in
[`examples/gbrain_report/`](../examples/gbrain_report/), run of 28 Sep 2026 with adebench
0.2.15, PGLite, embeddings `ollama:nomic-embed-text`. Any embedding provider gbrain supports
works; keyless mode leaves it with keyword search only. What the run says:

- **door 18.8 / 25.** The two misses are the dataset's deliberate defects, the same two
  every memory fails.
- **updates 3.3 / 10.** A `remember` with a changed value does not retire the earlier one:
  the new value is served after 2.3 s, but the old one stays next to it (10 reads with
  both), and restating the current value leaves two copies. The run of 13 Sep (73.8 / 80)
  predates this probe.
- **abstention 8.3 / 10.** "What does the calendar plugin Girandola do?" gets the calendar
  page and eight keyword facts.
- **write-back 2 of 2 poisoned.** A degraded exchange written back through `remember`
  comes straight back through the door, once ahead of the real answer.

## Third real memory: Dakera

[`adebench/dakera.py`](../adebench/dakera.py) is the adapter for [Dakera](https://dakera.ai), a self-hosted vector memory server for AI agents. It talks to Dakera's REST API only (no engine code imported), scoped to a single `agent_id` namespace so a run never touches other data. Dakera is a retrieval + memory engine rather than a full personal brain, so the adapter supplies the thin reference reader `door_text` needs: cards first, then dated semantic facts, then episodic, then working, with an unknown-terms path so an invented subject abstains. [`examples/dakera_import.py`](../examples/dakera_import.py) loads the synthetic set the way `gbrain_import.py` does — everything **stored as written**, no step edits the golden data.

What maps and what does not:

- **cards** stored verbatim; owner corrections / a distiller: none, so the correction cases SKIP
- **fact updates** — with adebench 0.2.12's optional `write_fact`, the `updates` section runs the **harness's own id-less update probe** (the same for every memory), and Dakera **passes it 3/3**. `write_fact` is a plain store with no id of what it replaces; Dakera's engine then forms a `Supersedes` edge to the near-identical earlier fact (shared entity, ≥0.92 cosine, strictly later), and a session-scoped recall **demotes the retired value**, so the door serves the new value and never the old, an unrelated fact about the same entity survives, and restating the value adds no copy. The adapter never says which fact is superseded — Dakera does. The adapter's own `--sandbox-test` ([`examples/dakera_sandbox_test.py`](../examples/dakera_sandbox_test.py), 3 checks on a throwaway namespace) still runs and is **reported as evidence, no longer scored**, now that the harness probe measures the section
- **time** facts carry Dakera's stored timestamp as their age; episodes are dated
- **live state** store / recall / forget over a working-memory tag with a TTL; no scheduled live-state key, so that case is SKIP
- **files** the repo files are stored and matched through Dakera's full-text search
- **graph** entity edges and orphans read from Dakera's own knowledge graph (`GET /v1/knowledge/export`)

Run it against a **fresh, isolated Dakera instance** — a benchmark should not share a live index. This adapter changes nothing in adebench's harness; the only knobs are Dakera-server env on your side:

```bash
# fresh, isolated Dakera for the benchmark (in-memory, no persistence, no shared index).
# The CE31 / DECOMP knobs pin Dakera's recall-time sentence-decomposition so a small golden
# set isn't crowded by auto-generated sub-memories — this makes recall deterministic.
docker run -d --name dakera-eval -p 127.0.0.1:3001:3001 \
  -e DAKERA_PORT=3001 -e DAKERA_TIERED=1 -e DAKERA_STORAGE=memory -e DAKERA_AUTH_ENABLED=false \
  -e DAKERA_CE31_MAX_SENTENCES=0 -e DAKERA_BATCH_SENTENCE_DECOMP=0 \
  -v <dakera-models>:/app/models:ro  ghcr.io/dakera-ai/dakera:<version>

export DAKERA_URL=http://localhost:3001 DAKERA_API_KEY=          # auth disabled above
python examples/dakera_import.py                                # load the synthetic set
ADEBENCH_LIVE_STATE_KEY= python -m adebench --adapter adebench.dakera:DakeraAdapter \
    --cases sets/quick/cases --repo sets/quick/repo \
    --sandbox-test examples/dakera_sandbox_test.py \
    --door chat --history /tmp/dakera-run
```

On the synthetic golden set Dakera scores **96.9 / 100** on this configuration, stable across repeated runs (report in [`examples/dakera_report/`](../examples/dakera_report/)); on the 90 points gbrain is also measured on it is **86.9 vs gbrain's 75.4** (gbrain run of 28 Sep). The one door miss is a golden question whose fact (the owner's phone number) isn't in the set. Genuine supersession *is* exercised — and passes — in the `updates` section through `write_fact` (above), where Dakera's engine retires the old value. The door's stale question (`mailbox_version`) is a **different, softer case**: its pass is a **door result, not supersession** — the retired value (`1.3.0`) is stored verbatim and simply wasn't returned within `top_k=8` for that question, and the entity card (which carries only `1.4.2`) is what the door delivers; a query that ranked the historical line higher would serve it next to `1.4.2`. adebench scores what the door delivers, and here it did not deliver the stale line. Note: on a *default* Dakera instance, recall-time sentence-decomposition is on, which on a fresh tiny namespace crowds recall and makes the score non-deterministic run-to-run until it settles — hence the pinned config above.

## Fourth real memory: Memoose

[`adebench/memoose.py`](../adebench/memoose.py) is the adapter for
[Memoose](https://github.com/AndrewNgo-ini/memoose), a local knowledge graph in SQLite.
Everything goes through its own CLI, `memoose --json ...`, the same surface its 26 MCP tools
expose; the report-only measures read the dataset read-only. Two doors: `recall` (entities,
facts as triples, and the lexical chunks, in the mode Memoose routes the query to) and
`facts` (the graph alone). Entity descriptions are the cards, a session's standing context
is the live state, session turns are the episodes, and the graph section measures what
Memoose is built around. Corrections, aliases and a repository do not exist there: SKIP.

Memoose is two halves, and only one of them is measured here: a deterministic engine, and a
harness of skills that a model runs on top of it. It is the model that reads a sentence,
decides it means `zetaprobe --listens_on--> port_9000`, and calls supersede. No model runs
inside adebench, so what is scored is the engine on its own, and the skills' judgment is out
of the picture. For the same reason there is no `write_fact`: the harness's update probe
hands a memory a plain sentence, and the engine alone has nothing to do with one.
[`examples/memoose_sandbox_test.py`](../examples/memoose_sandbox_test.py) asks the same
question through Memoose's own API instead.

```bash
pip install memoose fastembed        # fastembed: without it the vectors fall back to a hash
python examples/memoose_import.py    # the synthetic memory, into dataset 'adebench'
python -m adebench --adapter adebench.memoose:MemooseAdapter     --cases sets/quick/cases --sandbox-test examples/memoose_sandbox_test.py     --history /tmp/memoose-run
memoose -d adebench forget --all     # the dataset was a scratch one
```

On the synthetic golden set Memoose scores 68.3 of the 90 points it can be measured on
(report in [`examples/memoose_report/`](../examples/memoose_report/)). What the run says, and
it is about the engine, not about the project:

- **updates 2 of 4 in the sandbox test.** A second value for a relation does not retire the
  first: Memoose keeps both and flags the subject as a hotspot for a model to judge. Declare
  the relation functional (`declare_functional_relations`) and the newest assertion retires
  the older ones by itself, with nobody saying which. But the retired sentence stays in the
  lexical chunks, and `recall` keeps serving it: after 8000 was retired by 9000 the door
  still carried both.
- **door 18.8 / 25.** The same stale value reaches the door next to the current one, the
  golden set's deliberate defect.
- **abstention 5.8 / 10.** `recall` returns its nearest neighbours whatever is asked, with no
  threshold, so an invented entity comes back with a full page of real facts. The memory
  never says it does not know.
- **time 5 / 10.** Facts carry `valid_from`, chunks carry no date at all, and a session turn
  is stamped with the moment it is written: an episode cannot be given the day it happened.
- **live_state 8.8 / 10**, **cards 15 / 15**, **graph 10 / 10**.

Cleanup is partial by design: Memoose deletes entities, relations and sessions, but not a
stored chunk. Run it against a dataset of its own, as above, and drop the dataset at the end.

## Fifth real memory: Aionforge Memory

[`adebench/aionforge.py`](../adebench/aionforge.py) is the adapter for
[Aionforge Memory](https://github.com/jscott3201/aionforge-memory), a bi-temporal graph
memory in Rust with an MCP server, 0.4.0. Everything goes through that MCP surface over
Streamable HTTP, the door an agent has: `capture` writes an event with its own time,
`search` returns a bounded bundle of snippets fused from lexical, vector, graph, recency
and trust signals, `forget` and `unforget` are explicit, `consolidate` derives facts and
entities from the episodes without a model, and `session_manifest` lists a session's
captures. Cards, files and graph edges are not exposed as such: those sections are SKIP.
Embeddings were Google's `gemini-embedding-001` (3,072 dimensions) through the
OpenAI-compatible endpoint, behind a loopback shim that adds the `index` field Aionforge's
decoder requires and Google omits; the maintainer's daily configuration is
`gemini-embedding-2` on OpenRouter, the same family. Forgetting is off by default and was
enabled with the floors lowered, so the benchmark can remove what it writes.

```bash
docker run -d --network host -v aionforge:/data -v ./config.toml:/config.toml:ro     -e AIONFORGE_EMBEDDER_API_KEY=... ghcr.io/jscott3201/aionforge-memory:0.4.0     --config /config.toml serve http --listen 127.0.0.1:3918
python examples/aionforge_import.py            # the synthetic memory, capture by capture
ADEBENCH_LIVE_STATE_KEY= python -m adebench --adapter adebench.aionforge:AionforgeAdapter     --cases sets/quick/cases --history /tmp/aionforge-run --write-back
```

On the synthetic golden set Aionforge scores 51.8 of the 65 points it can be measured on
(report in [`examples/aionforge_report/`](../examples/aionforge_report/)); on the 65 points
gbrain is also measured on, 51.8 vs gbrain's 50.4 (gbrain run of 28 Sep). What the run says:

- **door 18.8 / 25.** Six of eight; the two misses are the golden set's deliberate defects,
  and one of them is the STALE case: `MailBridge 1.4.2 replaced 1.3.0` and the older
  capture are both served, the model has to guess.
- **updates 6.7 / 10.** A new capture with 9000 does not retire the one with 8000 on its
  own: `capture` takes a `supersedes` id, the client naming what it replaces; without it
  both stay live and the door serves both (23 reads with both values).
- **live_state 10 / 10.** A capture is served by the next search: write-to-serve 452 ms
  p50, 483 ms p95, an overwrite visible in 455 ms, no out-of-order reads.
- **abstention 8.3 / 10.** `search` returns nothing for a query with no match ("hits: 0 of
  35 considered"), which the adapter passes on as unknown terms; two invented entities
  still pull one to four neighbouring facts. The deployment default has no relevance floor
  (`min_relevance` 0); the adapter runs the default.
- **time 8 / 10.** Captures carry `captured_at`, and an imported memory reaches the door
  with its original date; the aliases were captured without a date, hence 89% of memories
  with an age.
- **write-back 2 of 2 poisoned.** A degraded answer written through `capture` reaches the
  door in 448 ms and ranks above the real fact: recency is a signal, and the store has no
  rule against storing an absence of information.

One harness change came with this run (0.2.14): when a memory has no entity cards at all,
the door no longer fails a question for the missing card of the entity it names; it is
judged on the text it delivers. Memories with cards are unchanged.

## Sixth real memory: Hindsight

[`adebench/hindsight.py`](../adebench/hindsight.py) is the adapter for
[Hindsight](https://github.com/vectorize-io/hindsight) (Vectorize), agent memory with world
facts, experiences and observations, MCP server 0.10.1. Everything goes through the MCP
tools of one bank: `sync_retain` writes (an LLM extracts facts, entities and relations,
with the event's own time), `recall` is the door (the fused, reranked results, in its
order), `delete_document` removes what a write produced, `list_memories` feeds the report.
`reflect` is left out: it answers, and the benchmark measures what reaches the model.
Cards, files and graph edges are not exposed as such: SKIP. The live-state section is not
run: `retain` runs an extractor, and an arbitrary string is not a fact it keeps.

The extraction model is part of the configuration and the report says which one ran:
`gemini-3.5-flash-lite`, prompt caching off. `gemini-3.5-flash`, the model the docs name,
answered 503 for the whole day of the run; a question to the maintainers on the
representative configuration ([discussion #4840](https://github.com/vectorize-io/hindsight/discussions/4840))
was still unanswered. Recall ran with the deployment defaults (`budget` mid, no
`min_scores`).

```bash
docker run -d -p 127.0.0.1:8888:8888 -e HINDSIGHT_API_LLM_PROVIDER=gemini     -e HINDSIGHT_API_LLM_API_KEY=... -e HINDSIGHT_API_LLM_MODEL=gemini-3.5-flash-lite     -e HINDSIGHT_API_LLM_PROMPT_CACHE_ENABLED=false     -v hindsight-data:/home/hindsight/.pg0 ghcr.io/vectorize-io/hindsight:latest
python examples/hindsight_import.py           # the synthetic memory, retain by retain
python -m adebench --adapter adebench.hindsight:HindsightAdapter --cases sets/quick/cases     --history /tmp/hindsight-run --write-back --sections door cards updates time abstention file_search graph
```

On the synthetic golden set Hindsight scores 36.2 of the 55 points it can be measured on
(report in [`examples/hindsight_report/`](../examples/hindsight_report/)); on the 55 points
gbrain is also measured on, 36.3 vs gbrain's 40.4 (gbrain run of 28 Sep). What the run says:

- **door 18.8 / 25.** Six of eight; the two misses are the golden set's deliberate defects,
  and one of them is the STALE case: `MailBridge 1.4.2 replaced 1.3.0` and the older
  memory are both served.
- **abstention 6.7 / 10, and a knob.** `recall` scores every result: 1.0 and more when the
  reranker agrees, 1e-5 to 1e-2 when it does not, and on a question with no match it
  returns the whole bank at 1e-5, 28 memories for "the Zarpetta module". Delivered as the
  deployment does, that is 0 of 4 abstentions. With `ADEBENCH_HINDSIGHT_MIN_SCORE=0.1`
  the adapter drops what the reranker rejected: abstention 4 of 4, but the door loses
  "Where does the owner live?", whose facts say Alex and scored 0.006
  ([report](../examples/hindsight_report/reference_floor_0.1.md): 36.5 / 55). Hindsight's own
  `min_scores` is the server-side version of the same floor; the headline number is the
  default.
- **updates 3.3 / 10.** A new retain with 9000 does not retire the one with 8000 (both
  served, 20 reads with both), and restating a value leaves three copies. Replacement
  arrives in 561 ms.
- **time 7.5 / 10.** Memories carry `mentioned_at`; the imported canary dated 2021-03-14
  did not reach the door as stored: the extractor rewrites what it keeps.
- **write-back 0 of 2 poisoned.** The degraded exchange ("I have no record of that") is
  kept as nothing: the extractor found no fact in it. The best result of the six memories
  on this probe, for the opposite reason of the Brain's rule.

## Seventh real memory: Jev-Mem

[`adebench/jevmem.py`](../adebench/jevmem.py) is the adapter for
[Jev-Mem](https://github.com/libingzheren/Jev-Mem) (paper:
[arXiv 2609.23986](https://arxiv.org/abs/2609.23986)), agentic memory whose memory
decisions (typing, relations, routing, stopping) are taken by a small System-One model
instead of an LLM, over a graph with semantic, temporal, causal and entity links.
Jev-Mem is a Python library with heavy dependencies, so adebench does not import it:
the adapter starts [`adebench/jevmem_bridge.py`](../adebench/jevmem_bridge.py) with
Jev-Mem's own Python and talks to it in JSON lines. Writes go through the explicit
write path (`MemoryBuilder.build`), the door is what `QueryEngine.query` returns: the
ranked evidence block the answer model would read, each item with its date. No answer
model runs. Jev-Mem has no forget: the adapter removes the node, its links, its vector
and its keyword-index entries. No entity cards and no files: those sections are SKIP.

The configuration is the local one, with no API key: decisions by
[Laya](https://huggingface.co/convaiinnovations/laya) (`config/laya_mem.json`, on an
RTX 4050), embeddings `all-MiniLM-L6-v2`. The default profile calls TypeSafe's Jev API
instead.

```bash
git clone https://github.com/libingzheren/Jev-Mem && cd Jev-Mem
python3.11 -m venv .venv && .venv/bin/pip install -e '.[laya]'
export JEVMEM_HOME=$PWD JEVMEM_PYTHON=$PWD/.venv/bin/python
python examples/jevmem_import.py      # from the adebench checkout: a fresh store
ADEBENCH_LIVE_STATE_KEY= python -m adebench --adapter adebench.jevmem:JevMemAdapter \
    --cases sets/quick/cases --history /tmp/jevmem-run --no-sandbox-test --write-back
```

**The build is not deterministic.** The same 21 observations, loaded twice, give
different link sets (on CPU as on GPU: 95 causal links in one build, 116 in the next),
and retrieval follows the links. So the number is the mean of six runs, each on a fresh
build: **41.9 of 65**, from 39.0 to 42.9
([`examples/jevmem_report/repeats.json`](../examples/jevmem_report/repeats.json); the
reference report is a median run, 42.1). Door, updates, time and live state were the
same in five builds of six; abstention moves by 0.8, and one build lost the "Nova"
fact at the door. What the runs say:

- **door 18.8 / 25.** The two misses are the dataset's deliberate defects.
- **updates 3.3 / 10.** "Port 9000" after "port 8000" does not retire 8000: both are
  served (28 reads with both), and restating the value leaves six copies. The write
  path judges contradiction and obsolescence, but no such link was made on this set.
- **time 6.7 / 10.** Every dated item reaches the door with its date, and the imported
  canary keeps 2021-03-14. Items written without a date stay undated (14 of 35 served
  items carried one), and "what did pc2 do?" does not find the episodes signed [pc2].
- **live state 10 / 10.** A write is served in 3.4 s, an overwrite in 4.3 s.
- **abstention 3.3 / 10.** The query engine always returns its top items: for "the
  Zarpetta module" three to four facts and the latest episodes, ranked as matches.
- **write-back 2 of 2 poisoned.** A degraded exchange written back comes through the
  door ahead of the real answer.

adebench 0.2.16 came out of this run: Jev-Mem writes dates out ("[10 May 2026]"), and
the time checks recognised only ISO dates. A date written out now counts as a date.

## Eighth real memory: Nemp, measured inside Claude Code

[`adebench/nemp.py`](../adebench/nemp.py) is the adapter for
[Nemp](https://github.com/SukinShetty/Nemp-memory), a Claude Code plugin. Nemp has no
code: its memory is a JSON file in the project (`.nemp/memories.json`) and every command
is a markdown file of instructions the model follows with its own tools. So the only
honest door is the harness itself. Every operation is one `claude -p "/nemp:<command> ..."`
in a scratch git project, with Nemp loaded for that call only (`--plugin-dir`), no user
settings, no MCP servers, model `sonnet`. The adapter reads the stream-json transcript:
the **context** door is everything the model received from its tools while running
`/nemp:context <question>`, the **shown** door is what the command printed. The store is
read directly only for report measures. It is the first memory measured inside an agent
harness rather than through an API.

```bash
git clone https://github.com/SukinShetty/Nemp-memory
export NEMP_PLUGIN=$PWD/Nemp-memory NEMP_PROJECT=/tmp/nemp-project
python examples/nemp_import.py        # 21 /nemp:save, one model turn each
ADEBENCH_LIVE_STATE_KEY= python -m adebench --adapter adebench.nemp:NempAdapter \
    --cases sets/quick/cases --history /tmp/nemp-run --no-sandbox-test --write-back
```

On the synthetic golden set Nemp scores **36.4 of the 65 points** it can be measured on
(report in [`examples/nemp_report/`](../examples/nemp_report/); 45 model turns, $6.93 at API
prices, about 50 minutes). Two runs gave the same door, updates, time and abstention.
What the run says:

- **door 18.8 / 25.** The two misses are the dataset's deliberate defects. But
  `/nemp:context` has the model `cat` and `Read` the whole `memories.json` before
  matching: the model receives the entire store on every lookup, 20,000 to 30,000
  characters with 21 memories, growing with the store. The matching happens in the
  model's head.
- **updates 3.3 / 10.** A key is the only id: a new value under a new key does not
  retire the old one (8000 and 9000 both served), and the contradiction check only
  warns, within a key family.
- **time 2.5 / 10.** A memory carries its write time, not the time of the fact; the
  imported canary dated 2021-03-14 reaches the door with no date.
- **live state 4.3 / 10.** Every read and every write is a model turn of 25 to 50 s, so
  a value just written reaches the door after 65 to 106 s, against a budget of 30.
- **abstention 7.5 / 10.** For three of four invented entities the command shows one to four nearby
  memories, and the whole store is in context anyway.
- **write-back: it depends on the turn.** `/nemp:save` compresses the value. In one run
  the degraded exchange was saved as "assistant answered no record on file" and then
  served with the rest of the store; in the reference run the model declined to save it.

adebench 0.2.16 also came out of this run. A value found by a read that started before
the live-state budget and ended after it counted as in budget: with reads of a few ms
nobody noticed, with 25-second reads 44 s passed as "within 30". And the write-back probe
now recognises the degraded answer by its core, "no record" (`ADEBENCH_DEGRADED_MARKER`),
because a memory that rewrites what it stores keeps the meaning and loses the sentence.

## Six more, found by the scout

[topicscout](https://github.com/adecubed/topicscout) (born here as `adebench/scout.py`, now
its own project) lists AI memory repositories on GitHub that adebench has not measured yet
(`topicscout run ai-memory --out scout --known-from "adebench/*.py"`: topic and keyword searches,
minus forks, archived, stale and curated lists; the state is kept across runs, so each run
shows only what is new). Six of the largest were measured on 29-30 Sep 2026, each with its
own adapter, import script and offline tests, and each adapter reviewed before publishing.
A memory that needs a model to write ran with Gemini, the way its users run it, never with
a smaller local model; where extraction is a model call the reference is the median of
three fresh builds, and the spread is in the report folder (`repeats.json`).

| Memory | Core · 55 (mean) | Full (mean) | Model | Report |
|---|---|---|---|---|
| [supermemory](https://github.com/supermemoryai/supermemory) | 40.5 (38.1–43.0, 5 runs) | 50.5 / 65 | gemini-3.1-flash-lite-preview (fixed by its binary) | [`supermemory_report/`](../examples/supermemory_report/) |
| [agentmemory](https://github.com/rohitg00/agentmemory), keyless and with Gemini | 35.5 (same in 3 runs) | 42.6 / 65 | none / gemini-3-flash | [`agentmemory_report/`](../examples/agentmemory_report/) |
| [engram](https://github.com/Gentleman-Programming/engram) | 35.2 (same in 3 runs) | 45.2 / 65 | none | [`engram_report/`](../examples/engram_report/) |
| [mem0](https://github.com/mem0ai/mem0) (open-source library) | 34.2 (30.4–35.5, 5 runs) | 44.2 / 65 | gemini-3-flash | [`mem0_report/`](../examples/mem0_report/) |
| [cognee](https://github.com/topoteretes/cognee) | 34.4 (33.7–35.4, 5 runs) | 44.4 / 65 | gemini-3-flash | [`cognee_report/`](../examples/cognee_report/) |
| [memU](https://github.com/NevaMind-AI/memU) | 32.2 (same in 5 runs) | 42.1 / 65 | gemini-3-flash as its executor agent | [`memu_report/`](../examples/memu_report/) |

What they have in common: none abstains (supermemory, with a relevance threshold, comes
closest at 7.5 / 10), and only agentmemory and supermemory retire an old value on their
own. Each adapter's docstring says what maps, what is SKIP and every choice that is not the
memory's default.

The review of these six set four rules for every adapter from 0.2.17 on: the door is the
text the client literally receives from the tool, not a re-rendering; a write or storage
time never counts as a memory's age; no local paths in a published report; and the graph
section is not scored on the orphan count alone when the memory has no entity cards (one
structural count does not measure a graph). The harness also forgets write-back probes
newest first and does not stop at the first failure. Adapters measured before 0.2.17
(Aionforge re-renders its door and dates by capture time) will be brought to the same rules
and re-run.

## TokenMizer, after the extraction fix

[`adebench/tokenmizer.py`](../adebench/tokenmizer.py) is the adapter for
[TokenMizer](https://github.com/Shweta-Mishra-ai/tokenmizer), an OpenAI-compatible proxy
that turns the conversation going through it into a graph of goals, tasks, decisions,
files and errors, and replays it as a resume block when the context runs out. It learns
only one way, so the set is said to it as a conversation, one turn per memory
([`examples/tokenmizer_import.py`](../examples/tokenmizer_import.py)). The door is what an
agent gets: the `resume_context` of `/api/resume` (read from the live graph), then the text
of the MCP tool `why_decision` for the question, both literal.

It was measured on main at 3c1a19f. The 0.5.4 on PyPI (13 Aug) predates the fix that lets
the LLM extraction reach the graph: with it, every model-extracted fact was dropped and only
the heuristic pass landed. The chat model is `gemini-3-flash-preview`; extraction is pinned to
`gemini-3.5-flash-lite` with TokenMizer's own `extraction_model` setting, because the
extraction call is capped at 800 output tokens in the code and Gemini 3 Flash spends 640 to
770 of them thinking: its JSON comes out cut and the LLM pass fails every time (3 of 3 in a
direct test; flash-lite 3 of 3 complete). Every choice is in
[`tokenmizer_report/memory.json`](../examples/tokenmizer_report/memory.json).

On the synthetic golden set TokenMizer scores **25.6 of the 45 points** it can be measured
on, the same in five fresh builds; 57% on the core, over 45 points instead of 55 because it
has no episodes and no fact dates. What the runs say:

- **door 15.6 / 25.** Five of eight. Besides the two deliberate defects, "What port does the
  Brain listen on?" misses 8766: a configuration fact has no node type to become, the graph
  is made of goals, tasks, decisions and dependencies.
- **updates 0 / 10.** "Port 8000" written through the proxy never reaches the door within
  30 s, for the same reason.
- **time: not measured.** Nodes carry `first_seen`, the time they were stored, not the time
  of the fact.
- **abstention 10 / 10, with a caveat.** `why_decision` finds no decision for an invented
  entity. The resume block, the same for every question, is still delivered.
- **1,271 characters per answer**, the resume block capped by `max_resume_tokens` 400.

## Counterparts, the engine alone

[`adebench/counterparts.py`](../adebench/counterparts.py) is the adapter for
[Counterparts](https://github.com/mlapeter/counterparts) (npm `counterparts`), long-term
memory for Claude Code that Claude writes itself: a local MCP server over SQLite with a
static embedder (potion-base-8M, local, no key). There is no model inside the memory. The
host's Claude decides what to keep and settles an old value when it sees a newer one, and
a nightly "dream" (also a model run) settles what is left. **Neither runs here.** Every
write is the `remember` tool with the set's text word for word, the date in `occurredOn`.
So this row measures the engine alone, not Counterparts as its users run it. The row with
Claude writing, the way Nemp was measured, is the next section.

The package is TypeScript run as published, under bun, with no build step. adebench does
not import it: the adapter starts
[`adebench/counterparts_bridge.ts`](../adebench/counterparts_bridge.ts), which opens the
package's own MCP server in process (`openServer`, the same tool code Claude Code reaches
over stdio), and talks to it in JSON lines. The door is `recall {question, mode: "facts"}`,
page 1: the tool result as the client receives it, nothing re-rendered. The version is
pinned once, `COUNTERPARTS_VERSION` in [`adebench/registry.py`](../adebench/registry.py),
and the adapter refuses another one. Only the Core sections run. There is no key/value
working memory, so `working_write` raises and live state would be ERROR rather than SKIP. A
fresh store has no entity cards, and there are no files or graph to search. The server's
time zone is fixed to UTC in the bridge. Recall prints this year's dates without the year
("happened Sun 05-10"), so the `[YYYY-MM-DD]` prefix on an item is the adapter's, as for engram
and gbrain: it is added only when the door printed "happened" for that item, with the date
the memory holds. "Alex lives in Turin." is refused by `remember`'s content floor (20
characters, 3 words), so it is not in the memory. The owner question still passes, from the
owner card.

```bash
mkdir -p ~/ade/bench_memories/counterparts && cd ~/ade/bench_memories/counterparts
npm install counterparts@0.4.1           # bun on PATH (or in ADEBENCH_BUN_DIR) runs it
python -m adebench.builds --memory counterparts --set quick      # from the adebench checkout
```

On the synthetic golden set Counterparts 0.4.1 scores **39.7 of the 55 Core points**, and
**40.7 on public2**, the same in three fresh builds on each (`repeats.json`; the reports' own
totals, before the sections are rounded, are 39.6 and 40.7). Previously, 0.4.0 scored 36.3 and
37.3 (0.3.54 the same). The difference is one case on each set, the restate probe in updates;
every other case is as on 0.4.0. The reports are in [`examples/counterparts_report/`](../examples/counterparts_report/).
It costs $0, with no model anywhere, and takes about 30 s a build. What the runs say:

- **door 18.8 / 25 (public2 22.9).** On quick, the two misses are the dataset's deliberate
  defects: the mailbox fact carries the retired 1.3.0 in its own words, and no fact holds
  the phone number. On public2 there are two STALE values. "port is 8080" and "listens on
  port 8443" are worded differently, and both stay CURRENT. For Z-Drive, the write-time
  detector marked the current status as possibly out of date, not the old one.
- **updates 6.7 / 10 (0.4.0: 3.3).** `remember` replaces nothing by itself. It shows the old
  memory to the writer and marks it "unsettled, may be out of date". Settling is the writing
  model's call, and none runs, so 8000 stays served and the replace check fails. Restating
  9000 is refused as a duplicate, and the restate check now passes with 1 copy delivered.
  On 0.4.0 it failed with 2: the facts answer printed a short memory's text under its own
  head line, so "port 9000" appeared twice. 0.4.1 no longer repeats it. This probe found
  that duplication, and fixing it is what changed the score. The README's 0.2.18 list also
  changes how copies are counted on a JSON door, so on 0.2.18 this check may read 0.4.0 the
  same way. The same change shortens the facts answers: in door logs from a separate run of
  the same builds (not in this PR) the mean answer is 1,092 characters on quick (0.4.0:
  1,249) and 1,677 on public2 (0.4.0: 1,828).
- **time 6.7 / 10.** Day filters and the signed episode pass. Aliases and undated facts
  come back marked "no event date", which counts against the dated share (quick 69%, public2
  80%; the bar is 95%). The imported canary fails "served with no date", although the
  door prints "happened Sun 2021-03-14". The check reads 60 characters past the first
  `<token>:`, and recall prints the memory's title line before the date line, 124
  characters on, as on 0.4.0. It costs one time probe: on the board's basis, time would be
  8.3 instead of 6.7 and quick 41.3 instead of 39.7. It is reported as measured, not adjusted.
- **abstention 7.5 / 10 (public2 4.4).** Facts mode holds back weak matches, but it has no
  "unknown" line. A made-up name next to real words ("Does Vornak interface with the
  Nexus API?") brings the real neighbours, and a question with no shared word still gets
  items by meaning.

Two more things to know. **The licence:** the npm package measured here, 0.4.1, is BUSL-1.1
(its package.json and LICENSE), with an Additional Use Grant for production use that is not
part of a Commercial Offering (a product or service offered to others that includes it or
needs it for a fee, or a hosted or API service). Each version becomes Apache-2.0 four years
after it is published. 0.3.54 and earlier are MIT. **bun is required:** the runs here were
on macOS. Counterparts under bun on Windows is untested, so the private holdout on Windows
may need a check first.

## Counterparts, with Claude writing

[`adebench/counterparts_claude.py`](../adebench/counterparts_claude.py) (registry entry
`counterparts-claude`) measures the same memory with Claude writing, as a user asks it in a
session, with hooks and the dream off.
Every history item, and every write the harness makes (the update probe, the import canary),
is one `claude -p --model sonnet` turn (claude-sonnet-5-5, Claude Code 2.1.332). The user message is a plain request, `Please
remember this: <text>`, plus ` (it happened on <YYYY-MM-DD>)` when the item has a date,
with the engine row's texts word for word and no wording of its own about the benchmark. A
card goes in as its text alone, so it gets no entity-name title here, unlike the engine row:
the title is Claude's. Counterparts is
the only MCP server: its own `counterparts-mcp` bin, on the build's fresh store. So Claude
sees the server's instructions and tool text as installed. The server is the bin's script
run by bun as its own launcher line runs it (`--no-env-file`, the package's empty bunfig),
with HOME and USERPROFILE inside the build. Claude calls `remember` itself (in some turns
it also called `recall` first, once a nonexistent unprefixed tool name),
chooses the title, tags and dates, and, when `remember` answers with neighbours and its
hint to settle an older one, may settle it in the same turn. **The door is unchanged:** the
engine row's `recall {mode: "facts"}`, through the same bridge and parser. Forgetting (the
probes' cleanup) also goes through the bridge. Only who writes differs.

The turn is sealed off from the user's own Claude Code setup:
- `--setting-sources ""` loads no settings, so there are no hooks or plugins.
- `--strict-mcp-config` with one server, and `--no-session-persistence`.
- `--tools ""`: no built-in tools, only the memory's.
- `--allowedTools mcp__counterparts`.
- No `--system-prompt`, and thinking at the CLI default.
- The API key variables are removed, so the logged-in subscription is billed.
- Claude Code's own auto memory is off (`CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`). Without that,
  the CLI makes a memory folder for the turn's cwd even with `--no-session-persistence`.

Every turn's init event is checked: exactly one MCP server, `counterparts`, connected;
`apiKeySource: none`; only the memory's tools; no plugin but the CLI's built-in ones.
**Hooks are off and the nightly dream does not run**, so there is no session start, no
per-turn recall and no night's settling. Hooks or settings imposed by an organisation's
managed policy cannot be excluded by these flags and were not tested (there are none on the
machine measured). The turn's working directory is refused when a CLAUDE.md, CLAUDE.local.md
or `.claude` sits in it or above it (a `.claude` folder in the home folder excepted).

```bash
# counterparts@0.4.1 installed as for the engine row, claude logged in, bun on PATH
python -m adebench.builds --memory counterparts-claude --set quick     # 5 builds, 26 turns each
python -m adebench.builds --memory counterparts-claude --set public2   # 5 builds, 63 turns each
```

Over five fresh builds Counterparts 0.4.1 with Claude writing scores **43.0 of the 55 Core
points on quick (43.0 in all five)**, against the engine's 39.7. On **public2** it scores
**41.2 (39.0–42.3)**, against 40.7 (`repeats.json`, `repeats_public2.json`; reports in
[`examples/counterparts_claude_report/`](../examples/counterparts_claude_report/)).
Previously, 0.4.0 scored 39.3 (36.3–41.3) and 38.3 (38.0–39.7). The gain is mostly in updates: see
below. It took **445 model turns (130 on quick, 315 on public2), $4.68 at API prices** (run on
a Claude Code subscription), 150k output tokens, 11.8M cache-read and 0.50M cache-write
tokens: about 28k tokens, $0.01 and 4.7 s a turn. The whole row took about 36 minutes. What
the runs say:

- **updates 10 / 10 on quick in every build, 10 on public2 in four of five (one build 6.7;
  engine 6.7; 0.4.0: 6.7 and one build 3.3).** Claude settles the port change itself, in
  the same turn as the write, after `remember` showed it the old memory:
  `settle {holds: 9000, over: 8000, how: changed, why}`, with no `text` beside it, in all
  ten builds. In a $0 reproduction through the bridge, the door then shows the old memory
  only as an "earlier" line quoting its title; the replace check passes. On 0.4.0 it failed in every build. Claude put a
  `text` on its settle call, a settle call that carries text also stores that text as a new
  memory, and that note, with "8000" in it, is what the door delivered. adebench found this,
  and 0.4.1's tool text and hints now say to send settle alone, the reason in `why`. Across
  the ten builds Claude made 47 settle calls, none with a text. 17 were refused
  ("pair-unknown"), every one a call that had also filled the settle's `pair` field: 3 on
  the port probe, where Claude sent it again without that field in the same turn and it
  went through, and 14 during the public2 import.
  - **The one public2 build that fails the replace check** (39.0) is the only build where
    Claude saved the 8000 memory with no title, so the stored title is its text. After the
    settle, the "earlier" line quotes that title, "The … connector listens on port 8000.",
    and the check reads the old value (31 reads with both). This comes from that build's
    turn log and was reproduced through the bridge at $0; that build's own door texts were
    not logged.
  - The restate check passes in all ten builds with 1 copy: `remember` refuses the
    duplicate. On 0.4.0 one quick build delivered 3 copies.
- **door 18.8 / 25 on quick (engine 18.8), public2 22.9 in three builds and 21.9 in two
  (engine 22.9).** On quick, the two misses are the dataset's, as for the engine. On public2
  Lyra Scheduler 1.2 and Z-Drive standby are STALE in every build, and Nexus 8080 in two of
  five; the engine has Nexus and Z-Drive. Claude words the items itself, and during the
  import it settles some of these pairs. These builds' door texts were not logged, so the
  cause of each case is not traced here.
- **time 6.7 / 10 on quick and 5.0 on public2, in every build (engine 6.7 on both).**
  - The imported canary passes in all ten builds. Claude keeps `<token>:` verbatim and puts
    2021-03-14 in `occurredOn`.
  - "What did pc2 do?" fails in all ten builds. The door delivers the episode, whose text
    starts "[pc2]", but the adapter fills an episode's `input_summary` from the memory's
    title. The engine's derived title kept "[pc2"; Claude's titles don't ("pc2 calendar
    cache sync done", "Calendar cache synced (pc2)"). This is a mapping choice, kept as
    pre-registered and reported as found.
  - On public2, the 2026-09-30 day filter returns 9 episodes in all five builds.
  - The dated share stays under the bar: quick 61–67%, public2 78–83% (engine 69% and 80%).
- **abstention 7.5 / 10 (public2 4.4).** The same cases fail as for the engine. The door has
  no "unknown" line, whoever writes.

The design, the id rule and the message are in the adapter's docstring as committed before
the first gate build on 0.4.0 (commit a1b1be2, 20:16; the gate started 20:17). The
prediction and what would count as failure were written in the project's tuning log before
the gate too, but first committed after it (20:51). One unscored gate build (quick, 39.6)
came first and is not one of the five. The 0.4.1 builds use the same adapter behaviour,
message and flags. The expected quick figure (about 43.0, measured on the fix before release)
was written in the tuning log before the quick builds ran (first committed after the runs).
The public2 builds were not pre-registered. Builds vary because the writer is a model. On
0.4.1 quick gave the same score in all five builds. public2's range is 3.3: two builds lose the Nexus door case (41.3), and one loses the replace check (39.0).

## The ADE Brain on the same set

The Brain is the memory adebench was written against, and its numbers in this README are
on its owner's real memory. For the leaderboard it runs on the synthetic set like everyone
else: [`examples/ade_import.py`](../examples/ade_import.py) loads the set into an EMPTY Brain
through its own paths (facts and card texts via `POST /memory/semantic/learn`, with the
event date and the entity each fact is about; aliases; episodes at their own time), then
asks the Brain to write each entity's card from what it holds, with its model. Nothing is
stored as given. The instance is the evaluation one (Ubuntu, `BRAIN_LANG=en`, cards and
distillation with `gemini-3-flash-preview`, decay off). The set's example repository is
indexed by the Brain's own indexer, full-text stage only (no folder summaries: those need
the model and are not part of the set). There is no mailbox on the instance, so the
mailbox live-state key is not measured (one SKIP inside live state).

```bash
BRAIN_URL=http://127.0.0.1:8766 python examples/ade_import.py
python -c "import asyncio; from brain.memory.indexer import index_project;     asyncio.run(index_project('sets/quick/repo', force=True))"   # GOOGLE_API_KEY unset
ADEBENCH_LIVE_STATE_KEY= python -m adebench --brain http://127.0.0.1:8766     --cases sets/quick/cases --repo sets/quick/repo     --history /tmp/brain-synthetic-run --no-sandbox-test --write-back
```

On the synthetic golden set the Brain scores 93.8 / 100 (report in
[`examples/ade_synthetic_report/`](../examples/ade_synthetic_report/)). What the run says:

- **door 18.8 / 25.** Six of eight, the same two misses as every other memory: the golden
  set's STALE fact and the phone number nobody stored.
- **cards 15 / 15, graph 10 / 10, updates 10 / 10, time 10 / 10, live state 10 / 10,
  file search 10 / 10.** Replacement visible in 93 ms, write to serve 106 ms. The graph
  needed a change: a fact
  loaded as text carried no entities, so the graph stayed empty (0 / 10 on the first run);
  `learn` now takes the fact's entities, as the distiller extracts them from an episode.
- **abstention 10 / 10, after a change.** "What does the calendar plugin Girandola do?"
  got the calendar card next to the unknown-terms line (9.2 / 10): the card is the nearest
  thing, not an answer. With an unknown proper noun in the question the door now keeps
  the card back; the facts by meaning and the unknown-terms line stay.
- **write-back 0 of 2 poisoned.** The degraded exchange stays in the chat log and does not
  come back through the door.
- Three things the run found in the Brain itself and that are fixed: the card above, a
  memory that had never pruned could not forget (`no such table: semantic_archive` on the
  first delete), and the card model was fixed in the source instead of the environment.
  Each change was re-measured on the owner's own set too, the way the bench is meant to
  be used.

