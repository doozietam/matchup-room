# Token metadata report

## Supplied chat-export telemetry (79 request rows)

The source export exposes several distinct fields. Their totals are shown separately and are not added together.

| Source field | Sum across 79 rows | Interpretation / limitation |
|---|---:|---|
| `promptTokens` | 18,870,027 | Exported request-level counter; its relation to per-model input is not defined in the export. |
| `completionTokens` | 661,838 | Exported completion counter. This equals the sum of the `modelTotals.outputTokens` fields in the supplied export. |
| `lastCallCompletionTokens` | 60,517 | Separate last-call field; do not add to completion total. |
| `modelTotals.inputTokens` | 348,430,401 | Sum of per-request model rows; may reflect repeated context/cached input over requests. Not unique prompt text or billing. |
| `modelTotals.cachedTokens` | 339,730,489 | Separate cached-token field within the model totals. |
| `modelTotals.outputTokens` | 661,838 | Per-model output sum; same numeric total as `completionTokens`, so not an additional category. |

All 79 requests had `promptTokens`, `completionTokens` and one `modelTotals` row. These are export telemetry values, not an invoice, provider billing statement or unique-token count. No cost calculation is justified from this data.

## Codex session-stream token events

The readable session streams contain 2,317 `token_count` snapshot records. Available numeric fields include `input_tokens`, `cached_input_tokens`, `cache_write_input_tokens`, `output_tokens`, `reasoning_output_tokens` and `total_tokens`; the records also carry `last_token_usage`, `last_usage_includes_reasoning` and `model_context_window`. These snapshots repeat cumulative and last-call state across many events, and some session files are duplicate snapshots. Summing them would count repeated state many times; no aggregate session-token total is reported. The source-level per-event values remain available only in the private original JSONL.

## Unavailable

No reliable billing amount, unique-context token count, per-task token attribution, or complete token-category reconciliation between the chat export and session stream was established. Do not infer missing reasoning tokens from output totals or call them “completion tokens” without the provider’s exact semantics.

