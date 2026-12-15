# adebench — 2026-12-14T05:37:27

**Score: 38.8 / 55 — coverage 55/100: 45 not run (sections not selected)**
Cases: 29 PASS · 16 FAIL · 0 ERROR · 0 SKIP
Adapter `adebench.ai_memory_book:AiMemoryBookAdapter` · door `recall` · cases `a57efdf692` · setup `90f18bf11f` · sections door, updates, time, abstention

| Section | Weight | Points | PASS/FAIL/ERROR/SKIP |
|---|---|---|---|
| door | 25 | 21.9 | 21/3/0/0 |
| updates | 10 | 3.3 | 1/2/0/0 |
| time | 10 | 8.3 | 5/1/0/0 |
| abstention | 10 | 5.3 | 2/10/0/0 |
| write_back | report-only | — | 0/2/0/0 |

## door

- door: `"recall"`
- door_budget_chars: `2400`
- pressure_chars: `0`
- questions: `24`
- validated: `24`
- mean_answer_position: `177`
- mean_door_text_chars: `849`
- min_margin_chars: `1625`
- passes_within_300_chars_of_the_edge: `0`
- questions_with_forbidden_values: `3`
- stale_values_delivered: `3`
- chars_before_answer_mean: `177`
- duplicate_chunks_total: `0`

- ⚠ 3 answers delivered a retired value next to the current one: the model has to guess which is true

Not passed:
- FAIL What port does the Nexus API listen on? — STALE value delivered next to the current one: 8080
- FAIL What is the current version of the Lyra Scheduler? — STALE value delivered next to the current one: 1.2
- FAIL What is the current status of Z-Drive 10? — STALE value delivered next to the current one: standby

## updates

- mechanism: `"native source ingestion; no wrapper supersession"`
- probe: `true`
- probe_entity: `"zetdckack"`
- probe_replace_ms: `1`
- probe_reads_with_both: `31`
- probe_cleanup_ok: `true`

- ⚠ no trace of updates in live memory: the dedup has not worked yet or found no pairs

Not passed:
- FAIL a new write with a changed value replaces the old one at the door (no id given) — new value served in 1 ms; STALE: the old value is still delivered (31 reads with both)
- FAIL restating the current value does not pile up a second copy — 2 copies delivered

## time

- share_of_memories_with_age: `0.0`
- facts_with_event_date: `"0/0"`
- days_tried: `["2026-09-30", "2026-09-29", "2026-09-28"]`
- signed_episodes: `3`
- signed_question: `"what did pc2 do?"`

Not passed:
- FAIL semantic memories carry their age (0/97) — 0%

## abstention

- questions: `12`
- leaked_entities: `0`

Not passed:
- FAIL What is the primary function of the Zoltaris module? — 2 keyword facts for something that does not exist
- FAIL Does Vornak interface with the Nexus API? — 5 keyword facts for something that does not exist
- FAIL How many Glimmox units are installed in Sector G? — episodes presented as direct matches; 4 keyword facts for something that does not exist
- FAIL Is Brakit compatible with Lyra Scheduler? — episodes presented as direct matches; 4 keyword facts for something that does not exist
- FAIL When was the Duxo firmware last updated? — episodes presented as direct matches; 3 keyword facts for something that does not exist
- FAIL Does Jalvor require access to Orion DB? — episodes presented as direct matches; 4 keyword facts for something that does not exist
- FAIL What is the encryption level of Moxie? — 4 keyword facts for something that does not exist
- FAIL Where is the Quarx server located? — episodes presented as direct matches; 4 keyword facts for something that does not exist
- FAIL What protocol does Riften use? — episodes presented as direct matches; 4 keyword facts for something that does not exist
- FAIL Is Skalo active in the West Wing? — episodes presented as direct matches; 3 keyword facts for something that does not exist

## write_back

- degraded_answer: `"I have no record of that. You asked: {question}"`
- questions_tested: `2`
- poisoned: `2`
- cleanup_ok: `true`
- wait_s: `10`

- ⚠ 2 of 2 degraded answers written back reached the door or pushed the real answer out: the memory learns from its own bad answers

Not passed:
- FAIL In which rack is Titan Node 4 mounted? — the degraded answer reached the door after 2 ms (before the real answer); the starved door kept the answer anyway
- FAIL What is the current version of the Nexus API? — the degraded answer reached the door after 11 ms (before the real answer); the starved door kept the answer anyway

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
- source_sessions: `61`

- ⚠ Core-only evaluation; entity cards, graph, file search and TTL working memory are not implemented.
- ⚠ Day/date inspection uses native exported metadata; recall text is not re-rendered.
- ⚠ No separate event-date coverage registry; source created_at values are retained.

## doors

- recall: `{"calls": 80, "http_errors": 0, "ms_p50": 1, "ms_p95": 126, "mean_chars": 791}`
