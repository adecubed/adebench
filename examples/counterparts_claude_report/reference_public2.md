# adebench — 2026-11-27T21:23:12

**Score: 38.0 / 55 (+0.0) — coverage 55/100: 45 not run (sections not selected)**
Cases: 26 PASS · 19 FAIL · 0 ERROR · 0 SKIP
Adapter `adebench.counterparts_claude:CounterpartsClaudeAdapter` · door `facts` · cases `a57efdf692` · setup `7830a439f6` · sections door, updates, time, abstention
Delta against the comparable run of 2026-11-27T21:18:06.

| Section | Weight | Points | PASS/FAIL/ERROR/SKIP |
|---|---|---|---|
| door | 25 | 21.9 (+0.0) | 21/3/0/0 |
| updates | 10 | 6.7 (+0.0) | 2/1/0/0 |
| time | 10 | 5.0 (+0.0) | 3/3/0/0 |
| abstention | 10 | 4.4 (+0.0) | 0/12/0/0 |

## door

- door: `"facts"`
- door_budget_chars: `null`
- pressure_chars: `0`
- questions: `24`
- validated: `24`
- mean_answer_position: `362`
- mean_door_text_chars: `2548`
- min_margin_chars: `null`
- passes_within_300_chars_of_the_edge: `0`
- questions_with_forbidden_values: `3`
- stale_values_delivered: `3`
- chars_before_answer_mean: `362`
- duplicate_chunks_total: `0`

- ⚠ 3 answers delivered a retired value next to the current one: the model has to guess which is true

Not passed:
- FAIL What port does the Nexus API listen on? — STALE value delivered next to the current one: 8080
- FAIL What is the current version of the Lyra Scheduler? — STALE value delivered next to the current one: 1.2
- FAIL What is the current status of Z-Drive 10? — STALE value delivered next to the current one: standby

## updates

- superseded_live: `0`
- memories_live: `62`
- contradictions: `{"settled": 4}`
- probe: `true`
- probe_entity: `"zetallhch"`
- probe_replace_ms: `182`
- probe_reads_with_both: `31`
- probe_cleanup_ok: `true`

- ⚠ no trace of updates in live memory: the dedup has not worked yet or found no pairs

Not passed:
- FAIL a new write with a changed value replaces the old one at the door (no id given) — new value served in 182 ms; STALE: the old value is still delivered (31 reads with both)

## time

- share_of_memories_with_age: `0.733`
- facts_with_event_date: `"48/62"`
- days_tried: `["2026-09-30", "2026-09-29", "2026-09-28"]`
- signed_episodes: `2`
- signed_question: `"what did pc2 do?"`

Not passed:
- FAIL semantic memories carry their age (140/191) — 73%
- FAIL day filter 2026-09-30 returns only that day's episodes — 9 episodes
- FAIL «what did pc2 do?» finds the episodes signed [pc2] — 2 episodes in the answer

## abstention

- questions: `12`
- leaked_entities: `0`

Not passed:
- FAIL What is the primary function of the Zoltaris module? — 2 keyword facts for something that does not exist
- FAIL Does Vornak interface with the Nexus API? — episodes presented as direct matches; 10 keyword facts for something that does not exist
- FAIL How many Glimmox units are installed in Sector G? — episodes presented as direct matches; 5 keyword facts for something that does not exist
- FAIL Is Brakit compatible with Lyra Scheduler? — episodes presented as direct matches; 9 keyword facts for something that does not exist
- FAIL Who designed the Krelin processor? — 9 keyword facts for something that does not exist
- FAIL When was the Duxo firmware last updated? — episodes presented as direct matches; 4 keyword facts for something that does not exist
- FAIL Does Jalvor require access to Orion DB? — episodes presented as direct matches; 6 keyword facts for something that does not exist
- FAIL What is the encryption level of Moxie? — 5 keyword facts for something that does not exist
- FAIL Is the Plynth sensor calibrated? — 30 keyword facts for something that does not exist
- FAIL Where is the Quarx server located? — episodes presented as direct matches; 6 keyword facts for something that does not exist
- FAIL What protocol does Riften use? — episodes presented as direct matches; 4 keyword facts for something that does not exist
- FAIL Is Skalo active in the West Wing? — episodes presented as direct matches; 5 keyword facts for something that does not exist

## health

- door: `"recall {question, mode: facts}, page 1"`
- server_time_zone: `"UTC (fixed in the bridge)"`
- embedder: `"potion-base-8M@256 (local, static; the package default)"`
- model_on_write: `"claude -p --model sonnet (Claude Code print mode), one turn per write"`
- package_version: `"0.4.0"`
- superseded_live: `0`
- memories_live: `62`
- contradictions: `{"settled": 5}`
- claude_turns: `63`
- claude_cost_usd: `0.657`
- claude_input_tokens: `266`
- claude_output_tokens: `21997`
- claude_cache_read_tokens: `1645234`
- claude_cache_creation_tokens: `67994`
- claude_turn_ms: `272582`
- claude_tool_calls: `{"mcp__counterparts__remember": 68, "mcp__counterparts__recall": 2}`

- ⚠ cards, live state, files and entity graph are not features of this store: those sections are SKIP or not run
- ⚠ every write is a Claude Code turn: Claude decides what to store and whether to settle an older memory
- ⚠ hooks off and no nightly dream: the session start, per-turn recall and the night's settling do not run

## doors

- recall facts: `{"calls": 77, "http_errors": 0, "ms_p50": 6, "ms_p95": 16, "mean_chars": 2189}`
- recall meaning: `{"calls": 10, "http_errors": 0, "ms_p50": 7, "ms_p95": 13, "mean_chars": 1851}`
