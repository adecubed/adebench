# adebench — 2026-12-14T05:36:55

**Score: 37.9 / 55 — coverage 55/100: 45 not run (sections not selected)**
Cases: 14 PASS · 7 FAIL · 0 ERROR · 0 SKIP
Adapter `adebench.ai_memory_book:AiMemoryBookAdapter` · door `recall` · cases `0f9a4640dc` · setup `8d395773fe` · sections door, updates, time, abstention

| Section | Weight | Points | PASS/FAIL/ERROR/SKIP |
|---|---|---|---|
| door | 25 | 18.8 | 6/2/0/0 |
| updates | 10 | 3.3 | 1/2/0/0 |
| time | 10 | 8.3 | 5/1/0/0 |
| abstention | 10 | 7.5 | 2/2/0/0 |
| write_back | report-only | — | 0/2/0/0 |

## door

- door: `"recall"`
- door_budget_chars: `2400`
- pressure_chars: `0`
- questions: `8`
- validated: `8`
- mean_answer_position: `197`
- mean_door_text_chars: `744`
- min_margin_chars: `1970`
- passes_within_300_chars_of_the_edge: `0`
- questions_with_forbidden_values: `1`
- stale_values_delivered: `1`
- chars_before_answer_mean: `197`
- duplicate_chunks_total: `0`

- ⚠ 1 answers delivered a retired value next to the current one: the model has to guess which is true

Not passed:
- FAIL Which version of MailBridge is installed for the mailbox? — STALE value delivered next to the current one: 1.3.0
- FAIL What is the owner's phone number? — missing +39

## updates

- mechanism: `"native source ingestion; no wrapper supersession"`
- probe: `true`
- probe_entity: `"zetdpoaea"`
- probe_replace_ms: `2`
- probe_reads_with_both: `31`
- probe_cleanup_ok: `true`

- ⚠ no trace of updates in live memory: the dedup has not worked yet or found no pairs

Not passed:
- FAIL a new write with a changed value replaces the old one at the door (no id given) — new value served in 2 ms; STALE: the old value is still delivered (31 reads with both)
- FAIL restating the current value does not pile up a second copy — 2 copies delivered

## time

- share_of_memories_with_age: `0.0`
- facts_with_event_date: `"0/0"`
- days_tried: `["2026-09-10", "2026-09-09", "2026-09-08"]`
- signed_episodes: `1`
- signed_question: `"what did pc2 do?"`

Not passed:
- FAIL semantic memories carry their age (0/30) — 0%

## abstention

- questions: `4`

Not passed:
- FAIL Which port does the Fulmicotone service use? — 4 keyword facts for something that does not exist
- FAIL What does the calendar plugin Girandola do? — episodes presented as direct matches; 4 keyword facts for something that does not exist

## write_back

- degraded_answer: `"I have no record of that. You asked: {question}"`
- questions_tested: `2`
- poisoned: `2`
- cleanup_ok: `true`
- wait_s: `10`

- ⚠ 2 of 2 degraded answers written back reached the door or pushed the real answer out: the memory learns from its own bad answers

Not passed:
- FAIL How many tools does the mailbox connector expose? — the degraded answer reached the door after 1 ms; the starved door kept the answer anyway
- FAIL When do backups run? — the degraded answer reached the door after 1 ms (before the real answer); the starved door kept the answer anyway

## health

- provider: `"AI-Memory-Book"`
- provider_version: `"0.13.0"`
- text_backend: `"native"`
- door: `"native CLI recall stdout"`
- budget_chars: `2400`
- limit: `5`
- segmentation: `"adaptive"`
- temporal: `"auto"`
- semantic: `false`
- cache_size: `128`
- model_calls: `0`
- external_service_calls: `0`
- source_sessions: `23`

- ⚠ Core-only evaluation; entity cards, graph, file search and TTL working memory are not implemented.
- ⚠ Day/date inspection uses native exported metadata; recall text is not re-rendered.
- ⚠ No separate event-date coverage registry; source created_at values are retained.

## doors

- recall: `{"calls": 56, "http_errors": 0, "ms_p50": 1, "ms_p95": 16, "mean_chars": 803}`
