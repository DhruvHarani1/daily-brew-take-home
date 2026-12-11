# Walkthrough: every file, and why it is the way it is

For the live round: read this top to bottom once, then open each file next to it.

## Part B: Brew Buddy

**`baseline.py`**: the starter code from the brief, unchanged except two lines marked `CHANGED`:
`call_llm` now calls `llm.call_llm` with the big model, and `answer()` records which model it used
(the cost formula needs it). It sends the whole KB on every question. It is what we compare against,
so it must not be improved.

**`llm.py`**: the only file that talks to an LLM. One HTTPS POST to Gemini's `generateContent`
with `urllib` (no SDK, nothing to install). Returns `(text, input_tokens, output_tokens)` where the
token counts are Gemini's own `usageMetadata`, never counted by us. Thinking is off (`thinkingBudget: 0`);
if any thinking tokens come back they are added to output, because they are billed as output.
Retries a 429 / 5xx up to 3 times with a 30 s wait, and counts the waits so the table can flag them.
A bad key (403) stops at once: retrying won't fix it. The key is read from `.env`, never printed.

**`kb.py`**: loads `kb/*.txt` and searches it with BM25, written by hand.
BM25 scores an entry higher when it shares rare words with the question, and doesn't let long entries
win just for being long. `tokenize()` lower-cases, maps synonyms (`din`→days, `chalega`→last,
`money`→refund, `gpay`→upi), drops filler words and crude plurals. Why not embeddings: 18 short
entries, no extra API calls or packages, and the results are easy to explain.

**`brew_buddy.py`**: my version. `route()` decides, in this order:
1. Plain order-status message (needs an order word), not angry, not medical → fixed hand-over reply, no LLM.
2. Search the KB, keep the top 3.
3. Medical → put kb-003 (no medical advice) and kb-005 (caffeine) first, always.
4. No KB match at all → fixed off-topic reply, no LLM.
5. Angry or medical → big model. Everything else → small model.

`answer()` returns the same fields as the baseline plus `route` and `kb_ids`, so the grading sheet
can show why each answer came out the way it did.

**`prices.json`**: price per 1M tokens for each model and the ₹/USD rate. Kept out of the code so
anyone can check or change them. `none` costs 0 (a skipped call).

**`run_eval.py`**: runs both versions on the same 15 questions, saves every answer to
`results/*.json` as it goes (a crash doesn't lose paid answers), writes a side-by-side grading sheet,
and builds the table from the saved files. "Good answers" stays "not graded yet" until every answer
has a y or n, so it can never show a made-up score. A 7 s pause between calls keeps the free tier
happy and sits outside the timed part.

**`eval/questions.txt`, `eval/expected.md`**: 15 questions covering every type the brief asks for,
and what a good answer must contain.

**`kb/`**: kb-001 to 005 are the brief's entries, word for word; 006 to 018 are mine (products and
prices, brewing, storage, caffeine, ingredients, offers, payment, cancel, returns, shipping, support hours).

## Part C: Where is my order (`wismo/`)

**`generate_data.py`**: makes 1,000 orders and 88 tickets from a fixed seed (42), so everyone gets
the same data. Keeps the 4 sample orders and 2 sample tickets. Status depends on the order's age, and
each ticket's message is picked from the status of the order it's about, so the data makes sense.

**`store.py`**: loads the CSVs into SQLite in memory, with indexes. `search()` works out whether the
query is a phone (10 digits after removing +91 / 0 / spaces) or an order ID / AWB, and returns all that
customer's orders, newest first. `latest_order(phone, before=...)` finds the order a ticket is about:
the newest one placed *before* the ticket. `is_stuck()` is the 7-day rule. `flags()` returns stuck
orders and customers with more than one open ticket.

**`replies.py`**: one reply template per status (packed, shipped, shipped-and-stuck, delivered,
returned), filled from the order row. No template promises a time or a refund rule that the KB doesn't give.

**`cli.py`**: `search`, `tickets`, `flags`, with `--as-of`.

**`web.py`**: one page with `http.server`: search box, flags, and the open tickets with an editable
reply. "Send (save)" only appends to a CSV; it messages nobody. Bound to 127.0.0.1; all output is
HTML-escaped; only `POST /send` writes.

**`bench_search.py`**: the 1 lakh test (see README).

## Tests (`tests/`)
`python -m unittest discover -s tests -v`, no key needed. `test_brew_buddy.py` (retrieval, routing
with a fake LLM, the reviewer's edge cases, cost formula), `test_wismo.py` (search, matching, flags,
replies), `test_pipeline.py` (a fake Gemini server checks token parsing and retries; the whole eval
pipeline runs with a fake LLM).

## AI setup
- `CLAUDE.md`: map, how to run, 8 hard rules. Rule 1 (numbers are measured, never typed) and rule 2
  (red-then-green) are the ones that mattered most.
- `AGENTS.md`: read order and working rules; one agent per job; the builder never reviews itself.
- `.claude/agents/`: `builder`, `code-reviewer` (read-only, gives PASS or FIX FIRST), `eval-grader`
  (suggests grades with reasons; the owner decides).
- `.claude/skills/`: `run-eval`, `add-kb-entry`, `add-reply-template`.
- `.claude/settings.json`: the AI is denied reading `.env` and editing `results/*.json`.
- `.agents/decisions/`: one short record per decision; `.agents/HANDOVER.md`: where things stand.

## Questions you may get, and short answers
- *Why Gemini?* Free tier, cheap paid prices, a small and a big model from the same family, and a plain REST API.
- *Why not cache?* The 15 questions are all different, so caching would show no saving in this test.
- *Why BM25 and not embeddings?* Small KB, no extra calls or packages, and you can explain every result.
- *How do you know answers didn't get worse?* The same 15 questions, graded y/n by a person against `expected.md`, for both versions.
- *What's the weak spot?* Regex for order/medical/angry is brittle: new phrasings need new words and tests. One eval run is one sample.
