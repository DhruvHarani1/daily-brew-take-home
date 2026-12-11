# Standard library only
Proposed by: AI (Claude). Status: owner to confirm.

**Decision:** no third-party packages. HTTP via `urllib`, web page via `http.server`, database via `sqlite3`, search via a hand-written BM25.
**Why:** the README must get a reviewer running in under 5 minutes; every file can be read and explained in the live round; no version problems.
**Gave up:** Flask's nicer routing, the official Gemini SDK, embeddings for retrieval.
