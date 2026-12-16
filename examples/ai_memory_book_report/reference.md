# adebench — 2026-12-15T22:12:16

**Score: 50.2 / 55 — coverage 55/100: 45 not run (sections not selected)**
Cases: 19 PASS · 2 FAIL · 0 ERROR · 0 SKIP
Adapter `adebench.ai_memory_book:AiMemoryBookAdapter` · door `current-snapshot` · cases `0f9a4640dc` · setup `8aa42c8500` · sections door, updates, time, abstention

| Section | Weight | Points | PASS/FAIL/ERROR/SKIP |
|---|---|---|---|
| door | 25 | 21.9 | 7/1/0/0 |
| updates | 10 | 10.0 | 3/0/0/0 |
| time | 10 | 8.3 | 5/1/0/0 |
| abstention | 10 | 10.0 | 4/0/0/0 |
| write_back | report-only | — | 2/0/0/0 |

## door

- door: `"current-snapshot"`
- door_budget_chars: `2400`
- pressure_chars: `0`
- questions: `8`
- validated: `8`
- mean_answer_position: `197`
- mean_door_text_chars: `691`
- min_margin_chars: `1970`
- passes_within_300_chars_of_the_edge: `0`
- questions_with_forbidden_values: `1`
- stale_values_delivered: `0`
- chars_before_answer_mean: `197`
- duplicate_chunks_total: `0`

Not passed:
- FAIL What is the owner's phone number? — missing +39

## updates

- mechanism: `"native source ingestion; no wrapper supersession"`
- probe: `true`
- probe_entity: `"zetoglbaa"`
- probe_replace_ms: `2`
- probe_reads_with_both: `0`
- probe_cleanup_ok: `true`

- ⚠ no trace of updates in live memory: the dedup has not worked yet or found no pairs

## time

- share_of_memories_with_age: `0.0`
- facts_with_event_date: `"0/0"`
- days_tried: `["2026-09-10", "2026-09-09", "2026-09-08"]`
- signed_episodes: `1`
- signed_question: `"what did pc2 do?"`

Not passed:
- FAIL semantic memories carry their age (0/27) — 0%

## abstention

- questions: `4`

## write_back

- degraded_answer: `"I have no record of that. You asked: {question}"`
- questions_tested: `2`
- poisoned: `0`
- cleanup_ok: `true`
- wait_s: `10`

## health

- provider: `"AI-Memory-Book"`
- provider_version: `"0.13.0"`
- text_backend: `"native"`
- door: `"current-snapshot"`
- cli: `"memory-book recall --current-snapshot"`
- budget_chars: `2400`
- limit: `5`
- segmentation: `"adaptive"`
- temporal: `"auto"`
- semantic: `false`
- cache_size: `128`
- model_calls: `0`
- external_service_calls: `0`
- source_sessions: `23`

- ⚠ Core-only evaluation. Entity cards, graph, file search and TTL working memory are not implemented.
- ⚠ Day/date inspection uses native exported metadata. Recall text is not re-rendered.
- ⚠ No separate event-date coverage registry. Source created_at values are retained.
- ⚠ Opt-in filtering assumes single-valued settings. A later session date can be a write time. Aliases, history and correct previous answers can be lost.

## doors

- current-snapshot: `{"calls": 48, "http_errors": 0, "ms_p50": 1, "ms_p95": 3, "mean_chars": 518}`
