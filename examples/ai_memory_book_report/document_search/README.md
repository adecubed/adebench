# Optional Python source-file search

This supplements the [existing Core results](../README.md) for the same
provider and door. The six builds in this directory use AI-Memory-Book
[0.14.0.dev1 at 09a77df](https://github.com/Afloat16/AI-Memory-Book/commit/09a77dfa1107baf5f90c1cea29a0f60d9308046e).
The organizer controls ranking and private evaluation. No changes were made
to the board, evaluator, public sets or the original reports.

| Set | Fresh builds | Core / 55 | File search / 10 | Full / 65 |
| --- | ---: | ---: | ---: | ---: |
| quick | 3 | 51.9 | 10.0 | 61.9 |
| public2 | 3 | 53.3 | 10.0 | 63.3 |

The same Core and Full scores recurred in all three runs on each set. The
ranking uses quick Core. File search expands measured Full coverage from
55 to 65 of 100 points and leaves Core unchanged. Cards, graph and working
memory remain unmeasured. No comparison across different Full denominators
is implied. Both public sets informed development.

## What was measured

The [optional extension](../../ai_memory_book_search.py) inherits the original
adapter's literal memory door, imports and probe cleanup. File search calls
the provider's native Python DocumentIndex API in a separate in-memory
snapshot of the authorized repository. Each nonempty UTF-8 Python file
is one document with its relative path as key. Search returns the provider's
paths in order. No filenames enter the search body. No function declarations
are extracted during indexing. The extension excludes symlinks, hidden files,
binary content and selected dependency directories. Use it only on a trusted,
stable repository and rebuild on change.

The unchanged ADEBench file checker tests top-five hits for six functions
across two files on quick and nine across three files on public2. This is a
small retrieval smoke test. File counts are below the requested top five.
The separate unit tests check ranking against the provider on 14 files,
cross-store isolation, symlink exclusion, and snapshot lifecycle.

The unresolved quick question asks for a phone prefix absent from the
provided history. On public2, 70 of 78 semantic occurrences showed a source
date. Undated facts and aliases stay undated. Across all six runs, 237
scored checks passed and six failed with zero skips and errors. Twelve
report-only write-back checks passed. Earlier exploratory builds at
e9ceecd also returned the same Core and file-search scores.

## Reproduction

Run from this ADEBench checkout with CPython 3.12 and a C compiler. The
[plan](plan.json) fixes provider sources, the ADEBench
[upstream snapshot](https://github.com/adecubed/adebench/commit/02784f2b66ee4b1632850fd0142fa6c64c5ccaac),
public inputs, adapter and controller. The controller uses three concurrent
isolated processes with fresh stores and a new output directory. It validates
the source manifests before and after all six builds. No inference keys
or remote service are required.

```sh
CC=gcc MEMORY_BOOK_BUILD_NATIVE=1 python -m pip install \
  "git+https://github.com/Afloat16/AI-Memory-Book.git@09a77dfa1107baf5f90c1cea29a0f60d9308046e"
export MEMORY_BOOK_TEXT_BACKEND=native
python -B -m unittest tests.test_ai_memory_book_adapter tests.test_ai_memory_book_search
python -B examples/ai_memory_book_search_run.py --output reports/document-search
```

The report folders contain all original JSON and Markdown output with trial
numbers appended for same-second builds. The upstream repeats writer chooses
the median report. The file hashes identify the original runs only. New
timestamps, system paths in build metadata, native binaries and timings
may vary. The harness used UTC for the memory date probes.
