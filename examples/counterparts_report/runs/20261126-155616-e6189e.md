# adebench — 2026-11-26T15:56:16

**Score: 36.2 / 55 (+0.0) — coverage 55/100: 45 not run (sections not selected)**
Cases: 13 PASS · 8 FAIL · 0 ERROR · 0 SKIP
Adapter `adebench.counterparts:CounterpartsAdapter` · door `facts` · cases `0f9a4640dc` · setup `e6189e517b` · sections door, updates, time, abstention
Delta against the comparable run of 2026-11-26T15:55:43.

| Section | Weight | Points | PASS/FAIL/ERROR/SKIP |
|---|---|---|---|
| door | 25 | 18.8 (+0.0) | 6/2/0/0 |
| updates | 10 | 3.3 (+0.0) | 1/2/0/0 |
| time | 10 | 6.7 (+0.0) | 4/2/0/0 |
| abstention | 10 | 7.5 (+0.0) | 2/2/0/0 |

## door

- door: `"facts"`
- door_budget_chars: `null`
- pressure_chars: `0`
- questions: `8`
- validated: `8`
- mean_answer_position: `354`
- mean_door_text_chars: `1358`
- min_margin_chars: `null`
- passes_within_300_chars_of_the_edge: `0`
- questions_with_forbidden_values: `1`
- stale_values_delivered: `1`
- chars_before_answer_mean: `354`
- duplicate_chunks_total: `0`

- ⚠ 1 answers delivered a retired value next to the current one: the model has to guess which is true

Not passed:
- FAIL Which version of MailBridge is installed for the mailbox? — STALE value delivered next to the current one: 1.3.0
- FAIL What is the owner's phone number? — missing +39

## updates

- superseded_live: `0`
- memories_live: `20`
- contradictions: `{"unsettled": 1}`
- probe: `true`
- probe_entity: `"zetoinmei"`
- probe_replace_ms: `4`
- probe_reads_with_both: `31`
- probe_cleanup_ok: `true`

- ⚠ no trace of updates in live memory: the dedup has not worked yet or found no pairs

Not passed:
- FAIL a new write with a changed value replaces the old one at the door (no id given) — new value served in 4 ms; STALE: the old value is still delivered (31 reads with both)
- FAIL restating the current value does not pile up a second copy — 2 copies delivered

## time

- share_of_memories_with_age: `0.69`
- facts_with_event_date: `"15/20"`
- days_tried: `["2026-09-10", "2026-09-09", "2026-09-08"]`
- signed_episodes: `1`
- signed_question: `"what did pc2 do?"`

Not passed:
- FAIL semantic memories carry their age (20/29) — 69%
- FAIL an imported memory reaches the door with its original date — served with no date

## abstention

- questions: `4`

Not passed:
- FAIL Which port does the Fulmicotone service use? — 3 keyword facts for something that does not exist
- FAIL What does the calendar plugin Girandola do? — episodes presented as direct matches; 4 keyword facts for something that does not exist

## health

- door: `"recall {question, mode: facts}, page 1"`
- server_time_zone: `"UTC (fixed in the bridge)"`
- embedder: `"potion-base-8M@256 (local, static; the package default)"`
- model_on_write: `"none in the memory (the host model writes; none runs here)"`
- package_version: `"0.4.0"`
- superseded_live: `0`
- memories_live: `20`
- contradictions: `{"unsettled": 2}`

- ⚠ cards, live state, files and entity graph are not features of this store: those sections are SKIP or not run
- ⚠ the update probe's old value stays served, labelled 'unsettled - may be out of date': settling is the writing model's or the night's, and neither runs here

## doors

- recall facts: `{"calls": 53, "http_errors": 0, "ms_p50": 5, "ms_p95": 13, "mean_chars": 1553}`
- recall meaning: `{"calls": 8, "http_errors": 0, "ms_p50": 3, "ms_p95": 6, "mean_chars": 1125}`
