# HANDOVER

_Last updated: 10 Dec 2026, by the AI session that built the repo._

## Done
- Part B: `brew_buddy.py` (skip-LLM for order status and off-topic, BM25 top 3, small/big model routing), eval set, `run_eval.py`, cost formula.
- Part C: `wismo/` with 1,000 orders and 88 tickets, search, suggested replies, flags, CLI and web page, 1 lakh benchmark.
- Independent review (`code-reviewer`): FIX FIRST, 13 findings fixed red-then-green. 34 tests pass.
- README, AI_NOTES (draft), WALKTHROUGH, session log in `/ai-logs`.

## Waiting on the owner (Dhruv)
1. Put a Gemini key in `.env`, run `python run_eval.py`, grade `results/grades.csv`, run `python run_eval.py --table`, paste the table into the README, commit `results/`.
2. Check `prices.json` (prices and ₹/USD rate) on the day of the run.
3. Check AI_NOTES against the code and write "A decision I made against the AI" in his own words.
4. Record the 5-minute video: demo, results table, one AI mistake caught.
5. Push to GitHub and share the repo; send the submission email.

## Next, if there is time
- Optional: run `eval-grader` for grade suggestions before grading by hand (the owner still decides).
- Known weak spot: kb-016 (returns) is not in the top 3 for the angry refund question (eval Q7).
