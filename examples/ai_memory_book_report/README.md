# AI-Memory-Book 0.14.0.dev1 with topic-catalog recall

These are public Core runs by the provider author. Both exposed sets informed
development, including how literal alias keys are matched. This updates the
same entry. The organizers control private evaluation and publication.

| Public set | Fresh builds | Core mean / 55 | Range | Door | Updates | Time | Abstention |
|---|---:|---:|---:|---:|---:|---:|---:|
| quick | 3 | 51.9 | 51.9–51.9 | 21.9 / 25 | 10 / 10 | 10 / 10 | 10 / 10 |
| public2 | 3 | 55.0 | 55.0–55.0 | 25 / 25 | 10 / 10 | 10 / 10 | 10 / 10 |

The six builds contain 195 scored passes, three failures, zero errors and zero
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
`TopicCatalog.recall(query, current=True, compact=True, short_refs=True)["context"]` verbatim and exposes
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

The opt-in compact view resolves one unambiguous literal alias from
trusted index metadata if its target has a corresponding topic. It exposes
the resulting search query in `lookup_query`. It applies the existing
current-snapshot and topic filters. Instructions and unrequested indexes
stay outside factual answers. For a short undated assertion, a longer
dated record in the same topic can replace it if already visible within
budget and a field word is adjacent to the same value. This lexical
heuristic can miss qualifiers and conflicts. Incorrect tags or aliases
can also hide evidence. Every date still belongs to the displayed source.
Undated records retain their original text and lack of a date.
All original records survived cleanup.

## Response-local references

The [previous build](https://github.com/Afloat16/adebench/commit/f2253e0d92538b35a7d3d07d919a964a49342b16)
included long project, page and session headers in the delivered text.
This opt-in provider format replaces each header with a response-local
alphabetic label and a date or an undated marker. The selection budget
continues to charge the original long headers. There is no extra retrieval.
The structured response maps the label back to its project, session, page,
source day and original excerpt span in the delivered context. Use that map
for provenance. Text inside a source can itself include misleading labels.

| Public set | Previous chars per answer | Current | Previous chars before answer | Current |
| --- | ---: | ---: | ---: | ---: |
| quick | 458 | 292 | 160 | 94 |
| public2 | 674 | 405 | 139 | 72 |

These are the ADEBench door measurements, excluding structured metadata.
Core is unchanged on both public sets. Development trials with smaller
hit limits lost points and were not retained. Separate square brackets
for the citation and the date also failed the date-prefix check.

## Earlier alias update

The earlier topic-catalog report at
[7455ddcf](https://github.com/Afloat16/adebench/commit/7455ddcf36c8672e99350ca0837f352d744bf533)
scored 51.9 on quick and 53.3 on public2. Only the public2 age check changed
from fail to pass. These are counts across all questions, including repeats.

| Set | Previous dated / visible | Compact dated / visible |
| --- | ---: | ---: |
| quick | 16 / 16 | 16 / 16 |
| public2 | 70 / 78 | 72 / 75 |

Alias redirects changed which sources matched. Three short assertion
occurrences overlapped longer displayed records. No missing dates were
filled in. The three remaining undated occurrences were retained. The
change in the age fraction reflects selection, not improved date coverage
at ingestion. Door checks remained 7/8 and 24/24. The quick history
contains no telephone number for the final question.

## Reproduce

Use this checkout with CPython 3.11+ and a C compiler. The provider is
[aeb81a1e](https://github.com/Afloat16/AI-Memory-Book/commit/aeb81a1e6021219d57b400f06710dee8f674cbd5).
The evaluator and public inputs are from
[02784f2b](https://github.com/adecubed/adebench/commit/02784f2b66ee4b1632850fd0142fa6c64c5ccaac).

```bash
MEMORY_BOOK_BUILD_NATIVE=1 python -m pip install \
  "git+https://github.com/Afloat16/AI-Memory-Book.git@aeb81a1e6021219d57b400f06710dee8f674cbd5"
export MEMORY_BOOK_TEXT_BACKEND=native
python -B -m unittest tests.test_ai_memory_book_adapter -v
python -B examples/ai_memory_book_run.py --door topic-catalog --output reports/catalog --workers 3
```

The controller needs a new output directory. The controller checks the
[plan and source hashes](provenance.json), invokes the ADEBench CLI in
isolated processes without retries, checks coverage and cleanup and verifies
source and runtime identity again.
The runs used CPython 3.12.16, SQLite 3.55.0 and the native x86-64 Linux
extension. Filenames use host time (UTC−08:00). The evaluation uses UTC.
The controller used three workers. Timings exclude process
startup and should not be compared across runs.
