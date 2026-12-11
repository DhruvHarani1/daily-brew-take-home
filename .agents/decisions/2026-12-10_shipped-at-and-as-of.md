# Part C: shipped_at column and "as of" time
Proposed by: AI (Claude). Status: owner to confirm.

**Decision 1:** the generated data adds a `shipped_at` column. "Shipped more than 7 days ago" can't be worked out from `created_at`. The 4 sample orders keep an empty `shipped_at`; for them the tool uses `created_at`, which is earlier, so it may flag a little early but never late.
**Decision 2:** "now" for the flags is the newest timestamp in the data (27 Nov 2026), because the data is a fixed snapshot. With today's date every shipped order would look stuck. `--as-of` overrides it; with live data you would use the real time.
**Decision 3:** a ticket is matched with the customer's newest order placed *before* the ticket, not their newest order overall.
