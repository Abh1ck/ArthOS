# Six financial agents

Munshi is the user-facing coordinator. The client can open a review form for an invoice or a preference change. For analysis, `POST /api/v1/chat` routes a question through `backend/app/services/orchestrator.py`. An explicit agent run selects a specialist directly. The orchestration loop isolates specialist failures in savepoints and returns run IDs and a failure flag. Loading a report through `/analysis/{agent}` is read-only. See the [tool boundary](MCP_TOOLS.md).

Authenticated runs use the 13 December 2026 synthetic snapshot. All financial fields are integer paise. Each execution creates an AgentRun with service names, timestamps, evidence and status, plus an AuditLog entry. The API returns sanitized failures. No hidden model reasoning is stored.

| Agent | Service evidence and behavior |
| --- | --- |
| Finance Manager | Invoice revenue, COGS, operating expenses, cash, bills and 7/30-day summaries. Flags a gap and recommends reviewing supplier dates. |
| Payment Recovery | Overdue balances ranked by age and amount, promises and conditional recovery. A specific invoice and language create an idempotent unsent draft and agent-requested approval. |
| Payment Reconciliation | Transaction references, linked invoice allocations, settlement items and exception notes. Investigations leave financial records unchanged. |
| Payment Security | Stored receipt comparisons, reference reuse, missing, mismatched, failed and pending evidence. Manual or extracted claims use the same comparison and never establish bank verification. |
| Business Growth Advisor | Compares two 30-day periods, volume leader against higher-margin products, repeat customers and declining seed SKU categories. |
| Multilingual Voice Assistant | Routes English, Hindi and Kannada text or browser transcripts. Persists both turns. Cash gaps add recovery, reconciliation and growth to the plan. |

Gemini may select the language, agents, focus and recommendation theme from validated enums. Backend evidence gates recommendations and fills multilingual templates. Neither free-form model figures nor tool instructions are accepted. Missing configuration, malformed output or provider failure uses deterministic classification. When no classifier matches, a supported specialist page can supply the context. Otherwise the fallback is finance. Unclassified follow-ups can reuse the previous successful topic for the same user, merchant and conversation. They do not replay financial instructions or infer arbitrary record references. See [the verified demo questions](DEMO_READINESS.md).
