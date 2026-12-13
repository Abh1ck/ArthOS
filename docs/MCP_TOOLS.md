# MCP tools — planned, not implemented

No MCP server, tool integration, or external provider is included in Phase 1.

Potential future tool families, subject to security and product review:
- Read-only merchant summary, invoice, payment, expense and settlement lookup.
- Draft a reminder or proposed reconciliation match without sending or mutating external records.
- Create an approval request for a human to review.
- Execute an approved, idempotent action only through a separately authorized service and auditable workflow.

Tools should be narrowly scoped, merchant-authorized, typed, validated, rate-limited and auditable. Never expose raw credentials or allow an AI agent to bypass approval policies. A receipt upload in the current app is a browser-local preview and is not an MCP call.
