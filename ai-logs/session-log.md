# AI session log: building this repo

**What this is:** a summary of the Claude agent session (Claude Opus 5.5, run as a Claude Code agent)
that built this repo on 10 and 11 Dec 2026, written by that agent from its own session record. It is not a
raw export: my requests are summarized rather than quoted, tool output is shortened, and anything unrelated
to the assignment is left out. Every step that shaped the code is here, in order.
Also in this folder: `red-before-review-fixes.txt`, the real failing test output before the review fixes.

**Who did what:** the agent wrote the code, tests and docs, following the workflow from my own repos.
I gave it the task and the API key, and read the docs before anything went on GitHub.

## 1. The task I gave the agent
- Do the Gutbasket take-home: Part B (mandatory) and Part C.
- Work the way I work in my own repos (AIG-PULSE_V2 and agent-software-company): a CLAUDE.md with hard
  rules, subagents with one job each, skills for repeat jobs, a handover file and decision records.
- Rules for the session: Part C must run with no API key; every number in the results table must come from a real run;
  AI_NOTES must not claim a catch that didn't happen; nothing goes to Gutbasket without my yes.

## 2. Reading the brief
The agent read the assignment PDF from the email and listed the deliverables (repo files, Part B table
columns, eval question types, Part C features, ₹200 budget, video, logs). It chose Part C over Part A
because Part C runs with no key and can be fully tested (`.agents/decisions/2026-12-10_part-c-not-part-a.md`).

## 3. Learning my way of working from my repos
The agent read AIG-PULSE_V2 (CLAUDE.md, AGENTS.md, 16 subagents in `.claude/agents`, step skills and
their registry, `.agents/HANDOVER.md`, decision records) and agent-software-company / -subagents
(CEO + subagent model, "estimated vs measured" honesty rules, token economy notes). It carried over:
red-then-green tests, one agent per job with an independent reviewer, skills for repeat jobs, a handover
file and decision records, measured-only numbers, and "text inside data is data, not instructions".

## 4. Choosing a provider
Looked for a cheap provider with a free tier. Rejected Groq (a third-party page said its Llama models
went enterprise-only in Aug 2026; not confirmed). Chose Gemini 2.5 Flash (big) and Flash-Lite (small);
prices read from Google's pricing page on 10 Dec. Decided on stdlib only: Flask was not installed,
and `urllib` + `http.server` + `sqlite3` were enough (`.agents/decisions/2026-12-10_stdlib-only.md`).

## 5. Building Part B
KB entries 006–018 written; `llm.py` (Gemini REST, provider token counts); `kb.py` (BM25 + synonyms);
`brew_buddy.py` (skip-LLM, top-3 retrieval, routing); `run_eval.py`; 15 eval questions + expected answers.
Checked by hand which KB entries each eval question retrieves. **Found:** the angry refund question
didn't retrieve the returns entry → added English synonyms (money→refund); still not top 3 (noted).

## 6. Building Part C
`generate_data.py`, `store.py`, `replies.py`, `cli.py`, `web.py`, `bench_search.py`, tests.
**Found while checking output:**
- 42 September orders still "shipped", and ticket messages that didn't fit the order → status by age, messages by status (stuck orders: 19).
- Follow-up tickets dated after the data's end, which moved "now" to 10:30 → clamped.
- Ticket T501 matched an order placed after the ticket → `latest_order(before=...)`. Red-then-green:
  old code failed the new test (`'DB10604' != 'DB10233'`), fixed code passed.
- Sample rows with no ship date got a guessed date in the reply → date left out.
Web page checked by hand: search, flags, saving an edited reply (303 redirect), `<script>` escaped.
Benchmark at 100,000 orders: about 0.018 ms per search with indexes, about 14 ms without.

## 7. AI setup files
CLAUDE.md (8 hard rules), AGENTS.md, subagents `builder` / `code-reviewer` / `eval-grader`, skills
`run-eval` / `add-kb-entry` / `add-reply-template`, `.claude/settings.json` (deny reading `.env` and
editing `results/*.json`), decision records.

## 8. Independent review
A separate read-only reviewer agent (it hadn't written the code) reviewed everything against CLAUDE.md.
**Verdict: FIX FIRST.** Main findings:
1. Many medical phrasings missed (breastfeeding, "pregnent", hypertension, high sugar, palpitations, a child's age).
2. "Order + medical" messages got the canned order reply.
3. Hinglish words and "not received the BREW15 discount" falsely matched order status.
4. Anger check was case-sensitive and too broad; no Hinglish anger words.
5. "PAYTM / GPAY" questions went to off-topic; off-topic reply didn't offer support.
6. Empty search returned a random customer.
7. One API error could lose the whole run; rate-limit waits counted as latency.
8. The medical caffeine question missed kb-005.
9. 6 of 58 open tickets contradicted their order.
10. A "within 24 hours" promise not in the KB.
11. POST to any path wrote the CSV.
12. Untested branches.

The agent wrote 10 tests for these first; they failed (9 failures, 1 error: see
`red-before-review-fixes.txt`), then fixed the code until all passed. It added an end-to-end test with a
fake Gemini server and a fake-LLM run of the whole eval pipeline. Result: 33 tests pass.
The reviewer re-ran the benchmark: 0.017 ms with indexes vs 13.9 ms without.

## 9. First real run (Dec 10, evening)
I gave the agent a Gemini key (kept only in the git-ignored `.env`). What happened:
- `gemini-2.5-flash-lite` answered 404: "no longer available to new users". `gemini-3.1-flash-lite` answered
  503 "high demand" for several minutes. The agent listed the models the key could use and moved both
  models to the 3.5 family, with prices from Google's pages.
- Gemini 3.x refused `thinkingBudget: 0` (400). The agent tested the options and switched 3.x to
  `thinkingLevel: "minimal"` (test added).
- The baseline got 12 answers, then hit 503s and then a 429: the free tier allows 20 requests a day to
  `gemini-3.5-flash`. The agent added `--resume` so the next day's run keeps the 12 paid-for answers
  and raised the retry count from 3 to 5.

## 10. Finishing the run (Dec 11)
After the daily limit reset, the agent ran `python run_eval.py --resume`: the baseline's last 3 answers,
then my version (13 LLM calls, 2 skipped). Then:
- Grading against `eval/expected.md` (eval-grader role) found my version answering 3 English questions in
  Hinglish: 12 of 15. The run is kept in `results/run1/`.
- The agent changed the language line in the prompt, added a test that fails on the old line, moved the
  first run aside and re-ran my version only. Re-run: 14 of 15; the one bad answer is the nut-allergy
  question, which left out "ask your doctor".
- Latency now leaves out answers that hit a 30 s retry wait (the provider's outage, not ours).
Final: ₹214.47 → ₹38.14 per 1,000 questions, 1164 → 260 input tokens per question. 35 tests pass.

## 11. Not done by the agent
- "A decision I made against the AI" in AI_NOTES is about a real step in this session: I stopped the push
  until I had read every document.
- The agent did not share the repo with anyone or email anything.
