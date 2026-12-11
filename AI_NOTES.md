# AI_NOTES

How this repo was built: Claude (Opus 5.5) wrote the code in an agent session, set up like my
other repos: a `CLAUDE.md` with hard rules (measured numbers only, red-then-green tests, stdlib only),
`AGENTS.md`, subagents with one job each (`builder`, a read-only `code-reviewer` that never reviews its
own work, `eval-grader`), skills for repeat jobs, and a decision log in `.agents/decisions/`.
The session log is in `/ai-logs`.

Below are real mistakes from that session. Each one says **who or what caught it**, because the
point of the setup is that the AI's work gets checked by something other than the AI's own say-so.

## 1. A support ticket was answered about the wrong order
**What the AI did:** to suggest a reply for ticket T501 ("I ordered 2 days ago, no update"), it took the
customer's *newest* order. In the generated data that was DB10604, placed *after* the ticket was
raised, so the reply talked about an order the customer hadn't mentioned yet.
**Caught by:** a test written while checking the sample tickets by hand (`test_ticket_is_matched_with_order_placed_before_it`).
**Fix:** `store.latest_order(..., before=ticket.created_at)`. Red-then-green: with the old line the test
failed (`'DB10604' != 'DB10233'`); with the fix it passes.

## 2. The cheap version sent a medical question the canned order reply
**What the AI did:** the first `route()` checked "is this about an order?" before "is this medical?",
and its medical word list missed common phrasings (breastfeeding, "pregnent", hypertension,
"high sugar", palpitations, "my 10 year old"). So "Where is my order? Also I'm pregnant, how many bottles a day are safe?"
got the fixed "orders ship in 1–2 days" reply, and some medical questions went to the small model
without the no-medical-advice entry.
**Caught by:** the independent `code-reviewer` subagent (read-only; it didn't write the code).
**Fix:** the order hand-over only fires when the message is neither medical nor angry; medical messages
always get kb-003 and kb-005 and the big model; the word list grew. 10 tests were written first and
failed (output saved in `ai-logs/red-before-review-fixes.txt`), then the fixes made them pass.

## 3. The order-status shortcut matched things that weren't order-status questions
**What the AI did:** the "skip the LLM" regex matched "nahi aaya" or "kahan hai" without needing an order
word, so "I have not received the BREW15 discount" or a Hinglish product question got the canned
"share your order number" reply: cheap, but wrong.
**Caught by:** the `code-reviewer` subagent.
**Fix:** every pattern now needs an order word (order / parcel / package). Tests in
`TestRoutingEdgeCases` pin both sides: real order questions still skip the LLM, these don't.

## 4. The cheap version answered English questions in Hinglish
**What the AI did:** to handle the two Hinglish eval questions, the AI added "If the customer writes in
Hinglish, reply in simple Hinglish" to my version's prompt. Offline tests use a fake LLM, so nothing could
check how the real model read that line.
**How it was caught:** the first real run (Dec 11). Grading the answers against `eval/expected.md` showed
three plain English questions (cold brew at home, cancel an order, iced coffee) answered in Hinglish. My
version scored 12 of 15 against the baseline's 15. Kept in `results/run1/`.
**Fix:** the prompt now says an English message gets an English reply and only a Hinglish message gets a
Hinglish one; `test_prompt_keeps_english_questions_in_english` fails on the old prompt. Re-run: 14 of 15,
all English questions in English. The one bad answer left (nut allergy, no "ask your doctor") is in the
README with the fix I'd make.

## Smaller ones (also real)
- **Unrealistic test data.** The first `generate_data.py` left 42 orders from September still "shipped",
  and ticket messages didn't match the order's status ("where is my order?" on a delivered order).
  Caught by looking at the flags output, which was far too high. Fixed: status follows order age;
  messages are picked from the order's status.
- **A made-up ship date.** For the 4 sample rows with no `shipped_at`, the reply said "shipped on <order
  date>". Caught in review of the sample tickets. Fixed: the date is left out when we don't know it.
- **A promise the KB doesn't make.** A reply template said "within 24 hours". No KB entry says that.
  Caught by the reviewer. Removed.
- **Rate-limit waits counted as latency.** A 30 s retry wait would have been averaged into "latency".
  Caught by the reviewer. Now each answer records `retried_after_wait` and the table says so.
- **Retrieval miss on the angry refund question.** "money back" didn't find the returns entry. Caught when
  checking which KB entries each eval question gets. Partly fixed with a small synonym map; the refund
  entry (kb-016) still isn't in the top 3 for that question. Left as is and noted here.

- **A model that new keys can't use.** The AI picked `gemini-2.5-flash-lite` from the pricing page; on
  the first real call the API said it is "no longer available to new users", and Gemini 3.x then refused the
  AI's `thinkingBudget: 0` setting. Caught by the first real run. Fixed: models moved to the 3.5 family,
  `thinking_config()` picks the setting each model accepts, with a test.

## A decision I made against the AI
**What the AI wanted:** once the code, tests and docs were done, the AI's next step was to create the
GitHub repo and push straight away.
**What I did instead:** I stopped the push and had it send me every document first (README, CLAUDE.md,
AGENTS.md, AI_NOTES, the walkthrough, the session log and the agent and skill files) so I could read
them before anything went public.
**Why:** this repo is the thing Gutbasket judges, and the AI had written all of its text. Tests can
check the code, but nothing checks whether the docs say what I'd say. Reading them, I had the session
log rewritten as a summary of the task instead of a copy of my chat messages, and I corrected the AI's
assumption about which college I'm from in the submission email. The push waited until I was happy
with the text.
