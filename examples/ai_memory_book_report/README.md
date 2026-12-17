# AI-Memory-Book 0.14.0.dev1 with topic-catalog recall

These are public Core runs by the provider author. Both exposed sets informed
development, including how literal alias keys are matched. This updates the
same entry. The organizers control private evaluation and publication.

| Public set | Fresh builds | Core mean / 55 | Range | Door | Updates | Time | Abstention |
|---|---:|---:|---:|---:|---:|---:|---:|
| quick | 3 | 51.9 | 51.9–51.9 | 21.9 / 25 | 10 / 10 | 10 / 10 | 10 / 10 |
| public2 | 3 | 53.3 | 53.3–53.3 | 25 / 25 | 10 / 10 | 8.3 / 10 | 10 / 10 |

The six builds contain 192 scored passes, six failures, zero errors and zero
skips. All 12 unscored write-back checks passed. Core covers 55 of 100 points.
These Core runs omitted entity cards, the graph, file search and TTL working
memory. A [separate file-search extension](document_search/README.md)
measures 65 of 100 points on the same two public sets. Its six additional
builds are kept separate from the Core report folders.
`adebench.site.core` scores each run and `adebench.repeats.write` selects
the median reference report for each set. The [quick](runs/) and
[public2](runs_public2/) directories contain all six original JSON and
Markdown report pairs with trial suffixes to distinguish same-second builds.

## What the client receives

The adapter still defaults to `recall`. These reports use the opt-in Python
door `topic-catalog`. The adapter delivers
`TopicCatalog.recall(query, current=True)["context"]` verbatim and exposes
the same returned snippets for inspection. The provider uses native lexical
retrieval, a 2,400-character budget, five hits, adaptive segmentation,
automatic temporal inference and the default cache. No model, GPU or external
service was used.

Each build ingests all 23 quick or 61 public2 sources from the original world
into a fresh in-memory book. The importer preserves text, dialogue roles and
supplied dates. It assigns neutral source IDs and uses the supplied entity as
the topic for cards, facts and corrections. Cards, facts and episodes remain
records. Corrections are instructions. Alias pairs retain both original
fields as JSON with the alias as the index key. The importer reads no
questions, answers, supersession labels, fact IDs or attribute hints.

After current-snapshot retrieval, the provider omits instructions from factual
context and shows index entries on literal key requests. A uniquely named
topic can narrow hits from other topics. It keeps untagged hits, numeric
excerpts, matches to query fields and possible conflicts sharing a subject
and the next word. This step ignores timestamps and source IDs. Each visible
excerpt receives its explicit source day as `[source YYYY-MM-DD]` or
`[undated]`. The date may be the time of writing. There is no separate
fact-event-date registry. All original records survived probe cleanup.

## Where the difference comes from

A separate six-build `current-snapshot` control at the same provider revision
averaged 50.2 on quick and 53.3 on public2. Only the quick age check changed
from fail to pass. Door answers passed 7/8 and 24/24 respectively under both
settings. The quick phone answer still lacks the required prefix.

An audit with date display enabled in both views compared `scoped=False`
with ordinary topic scoping after current-snapshot retrieval. Counts are
semantic snippet occurrences across questions, including repeated sources.

| Set | With a source day, unscoped | With a source day, scoped | Excluded occurrences |
|---|---:|---:|---|
| quick | 16/27 | 16/16 | 4 index entries, 3 instructions, 4 cross-topic facts |
| public2 | 70/89 | 70/78 | 5 index entries, 6 instructions |

The gain reflects visible dates and a narrower set of excerpts. The number
of dated snippets stayed constant. Public2 still falls below the 95% age
threshold. Incorrect tags, synonyms, instructions containing facts and
cross-topic questions can cause omissions. The earlier current-snapshot step
uses recency and literal names and can drop historical or multi-valued
statements and correct answers to repeated prompts.

## Reproduce

Use this checkout with CPython 3.11+ and a C compiler. The provider is
[23cc46f5](https://github.com/Afloat16/AI-Memory-Book/commit/23cc46f55faa228ea8d5fca94ec7df01918e599e).
The evaluator and public inputs are from
[02784f2b](https://github.com/adecubed/adebench/commit/02784f2b66ee4b1632850fd0142fa6c64c5ccaac).

```bash
MEMORY_BOOK_BUILD_NATIVE=1 python -m pip install \
  "git+https://github.com/Afloat16/AI-Memory-Book.git@23cc46f55faa228ea8d5fca94ec7df01918e599e"
export MEMORY_BOOK_TEXT_BACKEND=native
python -B -m unittest tests.test_ai_memory_book_adapter -v
python -B examples/ai_memory_book_run.py --door topic-catalog --output reports/catalog --workers 3
python -B examples/ai_memory_book_run.py --door current-snapshot --output reports/control --workers 3
```

Each command needs a new output directory. The controller checks the
[plan and source hashes](provenance.json), invokes the ADEBench CLI in
isolated processes without retries, checks coverage and cleanup and verifies
source and runtime identity again. Each door has its own setup fingerprint.
The runs used CPython 3.12.16, SQLite 3.55.0 and the native x86-64 Linux
extension. Filenames use host time (UTC−08:00). The evaluation uses UTC.
Both arms ran concurrently with three workers each. Timings exclude process
startup and should not be compared across runs.
