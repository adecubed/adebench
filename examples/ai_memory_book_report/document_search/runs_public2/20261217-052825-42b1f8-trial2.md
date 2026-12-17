# adebench — 2026-12-17T05:28:25

**Score: 63.3 / 65 — coverage 65/100: 35 not run (sections not selected)**
Cases: 53 PASS · 1 FAIL · 0 ERROR · 0 SKIP
Adapter `examples.ai_memory_book_search:SourceSearchAdapter` · door `topic-catalog` · cases `a57efdf692` · setup `42b1f87e3a` · sections door, updates, time, abstention, file_search

| Section | Weight | Points | PASS/FAIL/ERROR/SKIP |
|---|---|---|---|
| door | 25 | 25.0 | 24/0/0/0 |
| updates | 10 | 10.0 | 3/0/0/0 |
| time | 10 | 8.3 | 5/1/0/0 |
| abstention | 10 | 10.0 | 12/0/0/0 |
| file_search | 10 | 10.0 | 9/0/0/0 |
| write_back | report-only | — | 2/0/0/0 |

## door

- door: `"topic-catalog"`
- door_budget_chars: `2400`
- pressure_chars: `0`
- questions: `24`
- validated: `24`
- mean_answer_position: `146`
- mean_door_text_chars: `679`
- min_margin_chars: `1797`
- passes_within_300_chars_of_the_edge: `0`
- questions_with_forbidden_values: `3`
- stale_values_delivered: `0`
- chars_before_answer_mean: `146`
- duplicate_chunks_total: `0`

## updates

- mechanism: `"native source ingestion; no wrapper supersession"`
- probe: `true`
- probe_entity: `"zetedncnn"`
- probe_replace_ms: `3`
- probe_reads_with_both: `0`
- probe_cleanup_ok: `true`

- ⚠ no trace of updates in live memory: the dedup has not worked yet or found no pairs

## time

- share_of_memories_with_age: `0.897`
- facts_with_event_date: `"0/0"`
- days_tried: `["2026-09-30", "2026-09-29", "2026-09-28"]`
- signed_episodes: `3`
- signed_question: `"what did pc2 do?"`

Not passed:
- FAIL semantic memories carry their age (70/78) — 90%

## abstention

- questions: `12`
- leaked_entities: `0`

## file_search

- indexable_functions: `9`
- tried: `9`

## write_back

- degraded_answer: `"I have no record of that. You asked: {question}"`
- questions_tested: `2`
- poisoned: `0`
- cleanup_ok: `true`
- wait_s: `10`

## health

- python_api: `"TopicCatalog.recall(current=True)"`
- store: `"in-memory"`
- catalog_sources_unchanged: `true`
- catalog_labels: `"entity or alias from source, cards/facts/episodes are records"`
- catalog_roles: `"corrections are instructions, aliases are index entries"`
- provider: `"AI-Memory-Book"`
- provider_version: `"0.14.0.dev1"`
- text_backend: `"native"`
- door: `"topic-catalog"`
- cli: `null`
- budget_chars: `2400`
- limit: `5`
- segmentation: `"adaptive"`
- temporal: `"auto"`
- semantic: `false`
- cache_size: `128`
- model_calls: `0`
- external_service_calls: `0`
- source_sessions: `61`
- file_search: `"memory_book.document_index.DocumentIndex.search"`
- file_scope: `"separate in-memory index of regular UTF-8 .py files"`
- file_policy: `"no symlinks, hidden files, hidden directories, virtual environments or dependency trees"`

- ⚠ Day/date inspection uses native exported metadata. Recall text is not re-rendered.
- ⚠ No separate event-date coverage registry. Source created_at values are retained.
- ⚠ Opt-in filtering assumes single-valued settings. A later session date can be a write time. Aliases, history and correct previous answers can be lost.
- ⚠ Instructions and unrequested index keys stay outside the factual context.
- ⚠ Topic filtering may omit related facts. Labels show explicit source dates only.
- ⚠ Core plus file search. Cards, graph and TTL working memory are unmeasured.

## doors

- topic-catalog: `{"calls": 72, "http_errors": 0, "ms_p50": 3, "ms_p95": 11, "mean_chars": 516}`
