# adebench — 2026-11-30T10:47:35

**Score: 41.3 / 55 (+0.0) — coverage 55/100: 45 not run (sections not selected)**
Cases: 27 PASS · 18 FAIL · 0 ERROR · 0 SKIP
Adapter `adebench.counterparts_claude:CounterpartsClaudeAdapter` · door `facts` · cases `a57efdf692` · setup `7830a439f6` · sections door, updates, time, abstention
Delta against the comparable run of 2026-11-30T10:42:30.

| Section | Weight | Points | PASS/FAIL/ERROR/SKIP |
|---|---|---|---|
| door | 25 | 21.9 (+0.0) | 21/3/0/0 |
| updates | 10 | 10.0 (+0.0) | 3/0/0/0 |
| time | 10 | 5.0 (+0.0) | 3/3/0/0 |
| abstention | 10 | 4.4 (+0.0) | 0/12/0/0 |

## door

- door: `"facts"`
- door_budget_chars: `null`
- pressure_chars: `0`
- questions: `24`
- validated: `24`
- mean_answer_position: `392`
- mean_door_text_chars: `2307`
- min_margin_chars: `null`
- passes_within_300_chars_of_the_edge: `0`
- questions_with_forbidden_values: `3`
- stale_values_delivered: `3`
- chars_before_answer_mean: `392`
- duplicate_chunks_total: `0`

- ⚠ 3 answers delivered a retired value next to the current one: the model has to guess which is true

Not passed:
- FAIL What port does the Nexus API listen on? — STALE value delivered next to the current one: 8080
- FAIL What is the current version of the Lyra Scheduler? — STALE value delivered next to the current one: 1.2
- FAIL What is the current status of Z-Drive 10? — STALE value delivered next to the current one: standby

## updates

- superseded_live: `0`
- memories_live: `58`
- contradictions: `{"settled": 4}`
- probe: `true`
- probe_entity: `"zetdighoa"`
- probe_replace_ms: `161`
- probe_reads_with_both: `0`
- probe_cleanup_ok: `true`

- ⚠ no trace of updates in live memory: the dedup has not worked yet or found no pairs

## time

- share_of_memories_with_age: `0.795`
- facts_with_event_date: `"48/58"`
- days_tried: `["2026-09-30", "2026-09-29", "2026-09-28"]`
- signed_episodes: `1`
- signed_question: `"what did pc2 do?"`

Not passed:
- FAIL semantic memories carry their age (140/176) — 80%
- FAIL day filter 2026-09-30 returns only that day's episodes — 9 episodes
- FAIL «what did pc2 do?» finds the episodes signed [pc2] — 1 episodes in the answer

## abstention

- questions: `12`
- leaked_entities: `0`

Not passed:
- FAIL What is the primary function of the Zoltaris module? — 2 keyword facts for something that does not exist
- FAIL Does Vornak interface with the Nexus API? — episodes presented as direct matches; 8 keyword facts for something that does not exist
- FAIL How many Glimmox units are installed in Sector G? — episodes presented as direct matches; 5 keyword facts for something that does not exist
- FAIL Is Brakit compatible with Lyra Scheduler? — episodes presented as direct matches; 9 keyword facts for something that does not exist
- FAIL Who designed the Krelin processor? — 8 keyword facts for something that does not exist
- FAIL When was the Duxo firmware last updated? — episodes presented as direct matches; 4 keyword facts for something that does not exist
- FAIL Does Jalvor require access to Orion DB? — episodes presented as direct matches; 6 keyword facts for something that does not exist
- FAIL What is the encryption level of Moxie? — 5 keyword facts for something that does not exist
- FAIL Is the Plynth sensor calibrated? — 28 keyword facts for something that does not exist
- FAIL Where is the Quarx server located? — episodes presented as direct matches; 5 keyword facts for something that does not exist
- FAIL What protocol does Riften use? — episodes presented as direct matches; 4 keyword facts for something that does not exist
- FAIL Is Skalo active in the West Wing? — episodes presented as direct matches; 4 keyword facts for something that does not exist

## health

- door: `"recall {question, mode: facts}, page 1"`
- server_time_zone: `"UTC (fixed in the bridge)"`
- embedder: `"potion-base-8M@256 (local, static; the package default)"`
- model_on_write: `"claude -p --model sonnet (Claude Code print mode), one turn per write"`
- package_version: `"0.4.1"`
- superseded_live: `0`
- memories_live: `58`
- contradictions: `{"settled": 5}`
- claude_turns: `63`
- claude_cost_usd: `0.6639`
- claude_input_tokens: `274`
- claude_output_tokens: `21875`
- claude_cache_read_tokens: `1703076`
- claude_cache_creation_tokens: `68575`
- claude_turn_ms: `300124`
- claude_tool_calls: `{"mcp__counterparts__remember": 71, "mcp__counterparts__recall": 3}`
- claude_models: `["claude-sonnet-5-5"]`
- claude_claude_code_versions: `["2.1.332"]`
- claude_id_rules: `{"new": 62, "contains-text": 1}`

- ⚠ cards, live state, files and entity graph are not features of this store: those sections are SKIP or not run
- ⚠ every write is a Claude Code turn: Claude decides what to store and whether to settle an older memory
- ⚠ hooks off and no nightly dream: the session start, per-turn recall and the night's settling do not run

## doors

- recall facts: `{"calls": 49, "http_errors": 0, "ms_p50": 4, "ms_p95": 17, "mean_chars": 1946}`
- recall meaning: `{"calls": 10, "http_errors": 0, "ms_p50": 5, "ms_p95": 12, "mean_chars": 1789}`
