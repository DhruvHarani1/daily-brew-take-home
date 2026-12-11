# HANDOVER

_Last updated: 11 Dec 2026, by the AI session that built the repo._

## Done
- Part B: `brew_buddy.py` (skip-LLM for order status and off-topic, BM25 top 3, small/big model routing), eval set, `run_eval.py`, cost formula.
- Part C: `wismo/` with 1,000 orders and 88 tickets, search, suggested replies, flags, CLI and web page, 1 lakh benchmark.
- Independent review (`code-reviewer`): FIX FIRST, 13 findings fixed red-then-green. 35 tests pass.
- README, AI_NOTES, WALKTHROUGH, session log in `/ai-logs`.
- Real eval run (Dec 11): ₹214.47 → ₹38.14 per 1,000 questions; 15 vs 14 good answers. Graded by `eval-grader`, notes in `results/grades.csv`. First run of mine (12/15, Hinglish over-applied) kept in `results/run1/`.
- On GitHub as one commit; `.env` never committed.

## Waiting on the owner (Dhruv)
1. Read the grades in `results/grades.csv` and change any he disagrees with, then `python run_eval.py --table`.
2. Record the 5-minute video: demo, results table, one AI mistake caught.
3. Send the submission email. After the deadline, delete the Gemini key and make a new one.

## Next, if there is time
- Allergy answers: add kb-003's "check with your doctor" line to the prompt for allergy questions, with a test.
- Known weak spot: kb-016 (returns) is not in the top 3 for the angry refund question (eval Q7).
