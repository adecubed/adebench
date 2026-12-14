# AI-Memory-Book 0.13.0: native lexical baseline

This is a proposed adapter and reproducible public baseline for the community
adebench board. The organizer has not accepted this submission or run its
private holdout. No leaderboard position is claimed.

| Public set | Fresh builds | Core mean / 55 | Range | Door | Updates | Time | Abstention |
|---|---:|---:|---:|---:|---:|---:|---:|
| quick | 3 | 37.9 | 37.9–37.9 | 18.8 / 25 | 3.3 / 10 | 8.3 / 10 | 7.5 / 10 |
| public2 | 3 | 38.8 | 38.8–38.8 | 21.9 / 25 | 3.3 / 10 | 8.3 / 10 | 5.3 / 10 |

Points and median reference selection use the unchanged upstream
`adebench.site.core` and `adebench.repeats.write`. Every original JSON and
Markdown report is retained in `runs/` or `runs_public2/`; copies are byte
identical to the controller outputs, recorded in `provenance.json`. Each set
has all its door and abstention questions. The six runs contain 129 PASS,
69 FAIL, zero ERROR and zero SKIP scored checks. Failed checks are part of
the score. These are Core results with coverage **55 / 100**, not Full scores.

## What was measured

- Provider: [AI-Memory-Book](https://github.com/Afloat16/AI-Memory-Book) at
  `54b9f8b5e46ddbbaf9710fc5673bf009577af4b8`; adebench at
  `2ef759546acca3a54c803da0aad80f537ac1dafc`.
- Ordinary native lexical recall, in process: 2,400-character budget, five
  results, adaptive segmentation, temporal auto mode and default cache.
- The door is the normal CLI's context verbatim, or its ordinary no-evidence
  sentence, excluding only stdout's final newline. No wrapper re-ranking,
  query rewriting, timestamp prefix or answer expansion is used.
- All original world records are imported through native ingestion: 23 for
  quick, 61 for public2. Original strings, role pairs and supplied dates are
  retained. Aliases are serialized from their original two JSON fields.
  Original record IDs and supersedes/attribute annotations do not reach the
  ranker. Undated records use the native write timestamp.
- Updates, imported-date and write-back probes use the normal native write
  and delete paths. No benchmark-specific supersession rule is implemented.
- Entity cards, graph, repository file search and TTL working memory are
  unsupported and unmeasured. Date/day inspection reads native source
  metadata; it does not invent a date-filtered recall route.
- No language model, embedding model, external service, API account or GPU
  was used. Timing is in-process and does not include CLI startup.

## Reproduce

Use a CPython 3.11+ environment with a C compiler. Install the pinned provider
and require its native extension:

```bash
MEMORY_BOOK_BUILD_NATIVE=1 python -m pip install \
  "git+https://github.com/Afloat16/AI-Memory-Book.git@54b9f8b5e46ddbbaf9710fc5673bf009577af4b8"
MEMORY_BOOK_TEXT_BACKEND=native python -B -m unittest \
  tests.test_ai_memory_book_adapter -v
MEMORY_BOOK_TEXT_BACKEND=native python -B examples/ai_memory_book_run.py \
  --output reports/ai-memory-book-native-new-run
```

Run the last two commands from this adebench checkout. The controller requires
a new output directory and creates six independent databases. It checks the
frozen source/data hashes, full question coverage, source counts after probe
cleanup and unchanged source/runtime identity. It retains every result and
does not retry automatically. The reference environment was CPython 3.12.16,
SQLite 3.53.1, native x86-64 Linux; exact runtime and binary hashes are in
the preflight receipt. The six boundary tests passed with zero skips on
authored data before the first public score was read.

The [pre-evaluation protocol](../../validation/ai-memory-book/README.md),
[hash manifest](../../validation/ai-memory-book/plan.json) and
[source adapter](../../adebench/ai_memory_book.py) describe the contract.
The source-freeze and recovery-policy commit IDs in the provenance receipt
refer to the local audit checkout. They are not hosted GitHub commits or an
externally timestamped preregistration. The public evidence consists of the
unchanged source/data hashes, recorded before/after identities, complete
reports and disclosed interruption history published with this submission.

## Failures and limitations

The native append-only write path serves a newly written value quickly but
also returns the previous value; restating a value produces a second copy.
This fails two of the three update checks in every run. Old values also reach
one quick door answer and three public2 door answers. Quick has one additional
missing requested value.

Only two of four quick abstention questions and two of twelve public2
abstention questions pass every check. The fractional points also count
individual card, episodic and semantic checks. Queries with an unknown
entity can still retrieve lexical matches for shared words or other entities.

The time failure concerns the scorer's bracketed-date prefix in raw semantic
snippets. Original source timestamps and the imported-date probe pass. The
adapter does not prepend a date to satisfy that representation convention.
The provider has no separate fact-event-date registry, reported as unmeasured.

The optional write-back diagnostic fails **2 / 2** checks in every run: an
assistant's degraded answer is ingested and later returned as evidence.
This diagnostic is unscored and is retained in all reports.

## Infrastructure interruption and recovery

The first cohort completed four runs, then the host filesystem reached
`ENOSPC` during quick trial 3. That attempt logged section errors and could
not save an official report; public2 trial 3 did not start. All four complete
reports, the failed attempt, logs and an interruption manifest remain under
`validation/ai-memory-book/baseline-20261214/`.

A single explicit full-cohort recovery was authorized and committed before
execution. It reused the unchanged adapter, plan, evaluator and data, with
six new databases. A watchdog required at least 1 GiB free before and during
the run; minimum observed free space was 4,717,633,536 bytes. Recovery passed
all integrity checks. The table uses all six recovery runs. The interrupted
cohort is disclosed separately and is never mixed into that mean or used for
best-run selection. No private holdout has been read or executed.

## Published console logs

The official JSON/Markdown reports are unchanged. Diagnostic console logs
are published with only host-specific absolute paths replaced by
`<worktree>` and `<python-runtime>`. All successes, failures, exception types,
counts and messages remain. Execution-receipt log hashes refer to the original
audit files; `validation/ai-memory-book/public-log-path-redactions.json` maps
those original hashes to the published copies. This includes the failed
ENOSPC attempt and the entire interrupted-cohort history. The unredacted audit
commit is retained separately, and the six frozen source files are unchanged.
