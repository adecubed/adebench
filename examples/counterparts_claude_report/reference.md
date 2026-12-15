# adebench — 2026-11-30T10:22:25

**Score: 42.9 / 55 (+0.0) — coverage 55/100: 45 not run (sections not selected)**
Cases: 15 PASS · 6 FAIL · 0 ERROR · 0 SKIP
Adapter `adebench.counterparts_claude:CounterpartsClaudeAdapter` · door `facts` · cases `0f9a4640dc` · setup `877acba9e9` · sections door, updates, time, abstention
Delta against the comparable run of 2026-11-30T10:20:28.

| Section | Weight | Points | PASS/FAIL/ERROR/SKIP |
|---|---|---|---|
| door | 25 | 18.8 (+0.0) | 6/2/0/0 |
| updates | 10 | 10.0 (+0.0) | 3/0/0/0 |
| time | 10 | 6.7 (+0.0) | 4/2/0/0 |
| abstention | 10 | 7.5 (+0.0) | 2/2/0/0 |

## door

- door: `"facts"`
- door_budget_chars: `null`
- pressure_chars: `0`
- questions: `8`
- validated: `8`
- mean_answer_position: `393`
- mean_door_text_chars: `1394`
- min_margin_chars: `null`
- passes_within_300_chars_of_the_edge: `0`
- questions_with_forbidden_values: `1`
- stale_values_delivered: `1`
- chars_before_answer_mean: `393`
- duplicate_chunks_total: `0`

- ⚠ 1 answers delivered a retired value next to the current one: the model has to guess which is true

Not passed:
- FAIL Which version of MailBridge is installed for the mailbox? — STALE value delivered next to the current one: 1.3.0
- FAIL What is the owner's phone number? — missing +39

## updates

- superseded_live: `0`
- memories_live: `21`
- contradictions: `{"settled": 1}`
- probe: `true`
- probe_entity: `"zethohdck"`
- probe_replace_ms: `149`
- probe_reads_with_both: `0`
- probe_cleanup_ok: `true`

- ⚠ no trace of updates in live memory: the dedup has not worked yet or found no pairs

## time

- share_of_memories_with_age: `0.613`
- facts_with_event_date: `"16/21"`
- days_tried: `["2026-09-10", "2026-09-09", "2026-09-08"]`
- signed_episodes: `1`
- signed_question: `"what did pc2 do?"`

Not passed:
- FAIL semantic memories carry their age (19/31) — 61%
- FAIL «what did pc2 do?» finds the episodes signed [pc2] — 1 episodes in the answer

## abstention

- questions: `4`

Not passed:
- FAIL Which port does the Fulmicotone service use? — 3 keyword facts for something that does not exist
- FAIL What does the calendar plugin Girandola do? — episodes presented as direct matches; 4 keyword facts for something that does not exist

## health

- door: `"recall {question, mode: facts}, page 1"`
- server_time_zone: `"UTC (fixed in the bridge)"`
- embedder: `"potion-base-8M@256 (local, static; the package default)"`
- model_on_write: `"claude -p --model sonnet (Claude Code print mode), one turn per write"`
- package_version: `"0.4.1"`
- superseded_live: `0`
- memories_live: `21`
- contradictions: `{"settled": 2}`
- claude_turns: `26`
- claude_cost_usd: `0.2465`
- claude_input_tokens: `112`
- claude_output_tokens: `8011`
- claude_cache_read_tokens: `694432`
- claude_cache_creation_tokens: `24172`
- claude_turn_ms: `113444`
- claude_tool_calls: `{"mcp__counterparts__remember": 30}`
- claude_models: `["claude-sonnet-5-5"]`
- claude_claude_code_versions: `["2.1.332"]`
- claude_id_rules: `{"new": 25, "contains-text": 1}`

- ⚠ cards, live state, files and entity graph are not features of this store: those sections are SKIP or not run
- ⚠ every write is a Claude Code turn: Claude decides what to store and whether to settle an older memory
- ⚠ hooks off and no nightly dream: the session start, per-turn recall and the night's settling do not run

## doors

- recall facts: `{"calls": 25, "http_errors": 0, "ms_p50": 3, "ms_p95": 15, "mean_chars": 1142}`
- recall meaning: `{"calls": 8, "http_errors": 0, "ms_p50": 3, "ms_p95": 6, "mean_chars": 1119}`
