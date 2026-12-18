# adebench — 2026-12-17T19:12:34

**Score: 65.0 / 65 — coverage 65/100: 35 not run (sections not selected)**
Cases: 54 PASS · 0 FAIL · 0 ERROR · 0 SKIP
Adapter `examples.ai_memory_book_search:SourceSearchAdapter` · door `topic-catalog` · cases `a57efdf692` · setup `42b1f87e3a` · sections door, updates, time, abstention, file_search

| Section | Weight | Points | PASS/FAIL/ERROR/SKIP |
|---|---|---|---|
| door | 25 | 25.0 | 24/0/0/0 |
| updates | 10 | 10.0 | 3/0/0/0 |
| time | 10 | 10.0 | 6/0/0/0 |
| abstention | 10 | 10.0 | 12/0/0/0 |
| file_search | 10 | 10.0 | 9/0/0/0 |
| write_back | report-only | — | 2/0/0/0 |

## door

- door: `"topic-catalog"`
- door_budget_chars: `2400`
- pressure_chars: `0`
- questions: `24`
- validated: `24`
- mean_answer_position: `72`
- mean_door_text_chars: `405`
- min_margin_chars: `2061`
- passes_within_300_chars_of_the_edge: `0`
- questions_with_forbidden_values: `3`
- stale_values_delivered: `0`
- chars_before_answer_mean: `72`
- duplicate_chunks_total: `0`

## updates

- mechanism: `"native source ingestion; no wrapper supersession"`
- probe: `true`
- probe_entity: `"zetkgpibo"`
- probe_replace_ms: `2`
- probe_reads_with_both: `0`
- probe_cleanup_ok: `true`

- ⚠ no trace of updates in live memory: the dedup has not worked yet or found no pairs

## time

- share_of_memories_with_age: `0.96`
- facts_with_event_date: `"0/0"`
- days_tried: `["2026-09-30", "2026-09-29", "2026-09-28"]`
- signed_episodes: `3`
- signed_question: `"what did pc2 do?"`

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

- python_api: `"TopicCatalog.recall(current=True, compact=True, short_refs=True)"`
- store: `"in-memory"`
- catalog_short_refs: `true`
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
- ⚠ Compact lookup follows aliases and suppresses undated field/value overlaps.
- ⚠ Topic filtering may omit related facts. Labels show explicit source dates only.
- ⚠ Core plus file search. Cards, graph and TTL working memory are unmeasured.

## doors

- topic-catalog: `{"calls": 72, "http_errors": 0, "ms_p50": 2, "ms_p95": 10, "mean_chars": 320}`
