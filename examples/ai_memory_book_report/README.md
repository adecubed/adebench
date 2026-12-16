# AI-Memory-Book 0.13.0 with current-snapshot recall

This updates the existing AI-Memory-Book entry with a public, opt-in retrieval
setting. The provider's author ran both public sets during development. These
results measure exposed data. The organizers control registration, private
evaluation and publication.

| Public set | Fresh builds | Core mean / 55 | Range | Door | Updates | Time | Abstention |
|---|---:|---:|---:|---:|---:|---:|---:|
| quick | 3 | 50.2 | 50.2–50.2 | 21.9 / 25 | 10 / 10 | 8.3 / 10 | 10 / 10 |
| public2 | 3 | 53.3 | 53.3–53.3 | 25 / 25 | 10 / 10 | 8.3 / 10 | 10 / 10 |

The six builds contain 189 scored passes, nine failures, zero errors and zero
skips. Core covers 55 of 100 points. Entity cards, the graph, file search and
TTL working memory remain unmeasured. `adebench.site.core` scores each run
and `adebench.repeats.write` selects the median reference report for each set.
All raw JSON and Markdown reports for this setting are in [runs](runs/) and
[runs_public2](runs_public2/).

## What changed

The adapter still defaults to the `recall` door. These reports select
`--door current-snapshot`, equivalent to `memory-book recall QUERY --project
PROJECT --current-snapshot`. Both doors deliver verbatim CLI stdout excluding
the final newline. The optional setting filters the provider's returned
excerpts by literal names, recency of single-valued declarations, corroborated
version changes and past answers to an identical prompt.
The adapter applies no rewriting, ranking or filtering. The 2,400-character
budget, five-result cap, adaptive segmentation, temporal inference and cache
stay at provider defaults. No model, API key or GPU was used.

The importer is unchanged. It sends 23 original records for quick and 61 for
public2. It preserves source text, role pairs and supplied dates, serializes
the original alias fields, and passes no original IDs, supersession labels,
attribute hints or questions into retrieval. Writes append new sources.
Filtering at read time leaves the archive intact.

The [earlier default reports](https://github.com/adecubed/adebench/tree/02784f2b66ee4b1632850fd0142fa6c64c5ccaac/examples/ai_memory_book_report)
measured 37.9 and 38.8. A separate six-build control with the default door
on the same revisions as this update reproduced those means. The new setting
gained 12.3 and 14.5 Core points respectively. The control runs are excluded
from the current-snapshot averages.

## Reproduce

From this checkout, use CPython 3.11+ and a C compiler. The provider is
[49d37db5](https://github.com/Afloat16/AI-Memory-Book/commit/49d37db58b62ff2ef0e165b1b4e89fa4419a7ddb).
The evaluator and public inputs are from
[02784f2b](https://github.com/adecubed/adebench/commit/02784f2b66ee4b1632850fd0142fa6c64c5ccaac).

```bash
MEMORY_BOOK_BUILD_NATIVE=1 python -m pip install \
  "git+https://github.com/Afloat16/AI-Memory-Book.git@49d37db58b62ff2ef0e165b1b4e89fa4419a7ddb"
export MEMORY_BOOK_TEXT_BACKEND=native
python -B -m unittest tests.test_ai_memory_book_adapter -v
python -B examples/ai_memory_book_run.py --output reports/current-snapshot
python -B examples/ai_memory_book_run.py --door recall --output reports/default-control
```

Each controller run needs a fresh output directory. The controller checks the
[plan and source hashes](provenance.json), creates six separate databases,
runs every scheduled trial without retries, checks question and source counts
and verifies source and runtime identity again. The two commands select
different doors and produce distinct setup fingerprints. The original runs
used CPython 3.12.16, SQLite 3.55.0 and the native x86-64 Linux extension.
Report filenames use host local time (UTC−08:00). The evaluation uses UTC.
Timings are in process and exclude CLI startup.

## Remaining failures and risks

- The phone-number question in quick still fails. Both sets fail the age
  check on raw semantic snippets. The adapter preserves supplied dates
  without adding a bracketed date to those snippets. There is no separate
  fact-event-date registry.
- Each build passed all three update checks. The two unscored write-back
  checks also passed on every build. A repeated prompt can suppress a correct
  earlier answer as well as an incorrect one.
- Literal name matching can miss aliases. Session dates can be write times.
  Later statements need not supersede earlier ones, especially for multi-valued
  fields. The policy works on returned excerpts and can miss an update
  elsewhere in the archive.
