---
name: run-eval
description: "Run the Part B evaluation (baseline vs. my Brew Buddy) and build the results table from measured numbers only. Use when asked to run, re-run or update the results table."
---

# run-eval

1. Check `.env` exists and has `GEMINI_API_KEY` set (check that the line exists; never print the value).
2. Check `prices.json` against the provider's pricing page and today's USD→INR rate. Update the date in `_note` if you change anything.
3. Run `python run_eval.py`. It makes at most 30 LLM calls (15 baseline + up to 15 mine) with a pause between calls. If it hits a rate limit, raise `EVAL_PAUSE_S` in `.env`; don't shorten the question set.
4. Start the `eval-grader` subagent to write `results/grade_suggestions.md`.
5. The owner reads `results/for_grading.md` and fills `results/grades.csv` with y/n. Agents don't fill it.
6. Run `python run_eval.py --table` and copy `results/results_table.md` into the README's Results section, unchanged.
7. In the README, say the date of the run, the models and anything odd (rate-limit waits inside a latency number, a failed call).

Never: edit `results/*.json`, round numbers by hand, re-run only the questions that went badly, or drop a question.
