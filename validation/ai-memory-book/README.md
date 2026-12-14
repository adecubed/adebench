# AI-Memory-Book native baseline: frozen public protocol

This is a new baseline for the author-maintained **community** adebench board.
It is not an academic leaderboard result or an organizer-confirmed ranking.
No score is available at this pre-evaluation freeze.

## Fixed provider and interface

The provider is public AI-Memory-Book 0.13.0 source commit
`54b9f8b5e46ddbbaf9710fc5673bf009577af4b8`. All portable provider files and
the actual native binary are checked before and after execution. The unchanged
adebench evaluator is pinned at `2ef759546acca3a54c803da0aad80f537ac1dafc`.

The adapter uses the existing native `MemoryBook.ingest`, `recall`,
`delete_session` and `export` APIs. Its `recall` door is the normal CLI stdout:
the returned context verbatim, or the CLI's ordinary no-evidence sentence.
The 2,400-character context budget, five results, adaptive segmentation,
temporal auto mode, lexical ranking and native cache defaults are unchanged.
No fact, timestamp, citation or answer is added to the delivered context.
The adapter is in-process; its measured latency does not include a fresh CLI
process startup. Outer MCP JSON is a different door and is not measured here.

The source world is imported through native ingestion. Original card/fact and
correction strings, episode input/output strings and supplied source dates
are retained. Aliases lack a prose field and are serialized as their two
original JSON fields. Card and correction entity names serve as their supplied
source titles; otherwise titles are the constant `Memory`. Original IDs are replaced by
neutral sequential source IDs. Supersedes/attribute labels do not reach the
ranker or become wrapper state-resolution rules. Undated source records use
the native write timestamp. No public question or expected answer is an input
to the importer or the adapter.

## Complete scope fixed before scores

- Both public sets: `quick` and `public2`, with their full original worlds,
  full door questions and full abstention questions.
- All four Core sections and their original weights: door 25, updates 10,
  time 10, abstention 10. The official harness update probe runs unchanged.
- Exactly three new databases per set, in alternating set order. Six runs
  total, all retained. There is no best-run selection or automatic retry.
- The official write-back diagnostic is enabled and remains unscored.
- Optional cards, graph, repository-file search and TTL working-memory
  sections are unmeasured. Core covers 55 of the full suite's 100 points;
  no `Core / 55` value is described as a complete `Full / 100` result.
- Date/day inspection uses original source metadata through native export.
  It does not add a date-filtered recall route. A separate fact-event-date
  registry is unavailable and is reported as unmeasured `(0, 0)`.
- No private holdout is read or executed. Only its author can add that
  independent acceptance check.
- No LLM, judge, embedding model, external service, GPU or account is needed.
  The evaluator itself uses Python 3.11+ and its standard library.

The six boundary tests use authored data only. They verify literal
CLI output parity (hits and no-evidence), original input preservation,
annotation exclusion, fresh-database refusal, native timestamp handling,
native deletion, project isolation and the upstream Core score calculation.
Their native run passed six tests
with zero skips. No public-set score was read to choose the adapter behavior.

## Reproduce

Install the pinned provider with its native extension in a Python 3.11+
environment. From the adebench checkout containing these files:

```bash
MEMORY_BOOK_TEXT_BACKEND=native python -B examples/ai_memory_book_run.py \
  --output reports/ai-memory-book-native-new-run
```

The output directory and every runtime database must be new. Each child runs
the unchanged adebench CLI and writes its original JSON/Markdown report and
complete log. The controller verifies whole-set coverage, fixed Core weights,
probe cleanup and unchanged source/runtime identities. Semantic failures and
errors remain in the official reports. The summary averages all three runs
for each set and never mixes the two sets. Core points use the upstream site's
own `adebench.site.core` calculation, including its section rounding; the raw
CLI report's total is retained separately and can differ by 0.1 from that sum.

Use `--preflight-only` with another new output directory to validate all pins
without executing a benchmark. `plan.json` records the source hashes, public
input hashes and run order before the first score.

## Acceptance boundary

The upstream README requests an adapter, original-world import and reports in
a pull request. Publication or a local numeric comparison is not acceptance.
The main board currently ranks the small `quick` Core; `public2` is displayed
separately, and the upstream author controls private-holdout checking and board
publication. The board's small synthetic scope does not cover long-context
reasoning or general production memory quality.
