# Model and reasoning-effort usage

## Counting basis

The primary counts below are the 89 unique `turn_context` IDs across readable session streams in the supplied evidence folder (15 raw session files, including a compressed Dec. 18 stream). Values are explicit session fields, not inferred from prose. Duplicate snapshots contribute 31 repeated turn-context records; no conflicting model/effort values were observed for those IDs. UTC and IST per-turn values are in [`model_effort_turns.csv`](./model_effort_turns.csv).

| Model identifier in session records | High | Medium | Low | Total turns |
|---|---:|---:|---:|---:|
| `gpt-6.2-sol` | 18 | 35 | 13 | 66 |
| `gpt-6.2-astra` | 7 | 5 | 0 | 12 |
| `gpt-6-luna` | 1 | 10 | 0 | 11 |
| **Total** | **26** | **50** | **13** | **89** |

The separately supplied chat export contains 79 requests: 55 model IDs ending in GPT-6.2-Sol, 13 GPT-6.2-Astra and 11 GPT-6-Luna. It has no explicit reasoning-effort property. Do not use that 79-row model distribution as a turn count or combine it with the session table.

## What the evidence establishes

- Session `turn_context` records establish model and effort for 89 identified turns. The table is not a model-quality comparison.
- The existing derived configuration report records 29 explicit configuration-update events after omitting the superseded Dec. 28 duplicate snapshot: High 11, Medium 8, Low 10. A raw count across both Dec. 28 snapshots is 32 because three updates are duplicated. A configuration-update event is not necessarily a unique task or a unique final setting.
- E001 screenshot evidence shows GPT-6.2-Sol, High, Plan mode at the first request. Its session record agrees. The owner later stated that High was chosen for careful statistical/technical review. E004’s owner-stated GPT-6.2-Sol/Medium choice for compliance assessment is in project history. These are the clearest explicit rationales.
- Selection reasons are not consistently stored for the remaining turns. E-log fields marked unknown at the time are not contradicted by later model/effort metadata; later metadata establishes the setting, not the reason.
- The request export timestamps span 2026-12-15 16:18:03 UTC to 2026-12-29 21:58:32 UTC (Dec. 30 03:28 IST). Session turn contexts span 2026-12-15 16:18:06.245 UTC to 2026-12-29 21:58:32.703 UTC.

## Discipline assessment

There is observable variation by task and iterative use of Sol, Astra and Luna. Human approval prompts, review cycles and corrections are substantial. The evidence does **not** demonstrate that every model/effort choice was deliberately matched to task difficulty, nor compare alternatives on the same task. Describe the choices that the owner explicitly confirmed; leave other rationales unavailable. Do not infer effort from model name, task complexity or response length.
