# adebench — 2026-11-26T15:57:57

**Score: 37.4 / 55 (+0.0) — coverage 55/100: 45 not run (sections not selected)**
Cases: 27 PASS · 18 FAIL · 0 ERROR · 0 SKIP
Adapter `adebench.counterparts:CounterpartsAdapter` · door `facts` · cases `a57efdf692` · setup `19f6f952e4` · sections door, updates, time, abstention
Delta against the comparable run of 2026-11-26T15:57:23.

| Section | Weight | Points | PASS/FAIL/ERROR/SKIP |
|---|---|---|---|
| door | 25 | 22.9 (+0.0) | 22/2/0/0 |
| updates | 10 | 3.3 (+0.0) | 1/2/0/0 |
| time | 10 | 6.7 (+0.0) | 4/2/0/0 |
| abstention | 10 | 4.4 (+0.0) | 0/12/0/0 |

## door

- door: `"facts"`
- door_budget_chars: `null`
- pressure_chars: `0`
- questions: `24`
- validated: `24`
- mean_answer_position: `425`
- mean_door_text_chars: `2687`
- min_margin_chars: `null`
- passes_within_300_chars_of_the_edge: `0`
- questions_with_forbidden_values: `3`
- stale_values_delivered: `2`
- chars_before_answer_mean: `425`
- duplicate_chunks_total: `0`

- ⚠ 2 answers delivered a retired value next to the current one: the model has to guess which is true

Not passed:
- FAIL What port does the Nexus API listen on? — STALE value delivered next to the current one: 8080
- FAIL What is the current status of Z-Drive 10? — STALE value delivered next to the current one: standby

## updates

- superseded_live: `0`
- memories_live: `58`
- contradictions: `{"unsettled": 7}`
- probe: `true`
- probe_entity: `"zetndpgoh"`
- probe_replace_ms: `4`
- probe_reads_with_both: `31`
- probe_cleanup_ok: `true`

- ⚠ no trace of updates in live memory: the dedup has not worked yet or found no pairs

Not passed:
- FAIL a new write with a changed value replaces the old one at the door (no id given) — new value served in 4 ms; STALE: the old value is still delivered (31 reads with both)
- FAIL restating the current value does not pile up a second copy — 2 copies delivered

## time

- share_of_memories_with_age: `0.796`
- facts_with_event_date: `"48/58"`
- days_tried: `["2026-09-30", "2026-09-29", "2026-09-28"]`
- signed_episodes: `3`
- signed_question: `"what did pc2 do?"`

Not passed:
- FAIL semantic memories carry their age (148/186) — 80%
- FAIL an imported memory reaches the door with its original date — served with no date

## abstention

- questions: `12`
- leaked_entities: `0`

Not passed:
- FAIL What is the primary function of the Zoltaris module? — 2 keyword facts for something that does not exist
- FAIL Does Vornak interface with the Nexus API? — episodes presented as direct matches; 10 keyword facts for something that does not exist
- FAIL How many Glimmox units are installed in Sector G? — episodes presented as direct matches; 5 keyword facts for something that does not exist
- FAIL Is Brakit compatible with Lyra Scheduler? — episodes presented as direct matches; 9 keyword facts for something that does not exist
- FAIL Who designed the Krelin processor? — 11 keyword facts for something that does not exist
- FAIL When was the Duxo firmware last updated? — episodes presented as direct matches; 4 keyword facts for something that does not exist
- FAIL Does Jalvor require access to Orion DB? — episodes presented as direct matches; 6 keyword facts for something that does not exist
- FAIL What is the encryption level of Moxie? — 5 keyword facts for something that does not exist
- FAIL Is the Plynth sensor calibrated? — 30 keyword facts for something that does not exist
- FAIL Where is the Quarx server located? — episodes presented as direct matches; 4 keyword facts for something that does not exist
- FAIL What protocol does Riften use? — episodes presented as direct matches; 4 keyword facts for something that does not exist
- FAIL Is Skalo active in the West Wing? — episodes presented as direct matches; 4 keyword facts for something that does not exist

## health

- door: `"recall {question, mode: facts}, page 1"`
- server_time_zone: `"UTC (fixed in the bridge)"`
- embedder: `"potion-base-8M@256 (local, static; the package default)"`
- model_on_write: `"none in the memory (the host model writes; none runs here)"`
- package_version: `"0.4.0"`
- superseded_live: `0`
- memories_live: `58`
- contradictions: `{"unsettled": 8}`

- ⚠ cards, live state, files and entity graph are not features of this store: those sections are SKIP or not run
- ⚠ the update probe's old value stays served, labelled 'unsettled - may be out of date': settling is the writing model's or the night's, and neither runs here

## doors

- recall facts: `{"calls": 77, "http_errors": 0, "ms_p50": 5, "ms_p95": 17, "mean_chars": 2258}`
- recall meaning: `{"calls": 10, "http_errors": 0, "ms_p50": 6, "ms_p95": 10, "mean_chars": 2121}`
