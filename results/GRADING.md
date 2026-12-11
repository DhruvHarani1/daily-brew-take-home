# How these answers were graded

Each answer was marked good (y) or bad (n) against its line in `eval/expected.md`.
The marks were made by the AI agent in the eval-grader role, reading every answer in full. The reason for every n, and for any close call, is in the `note` column of `grades.csv`.

- `results/` holds the final run (Dec 11): baseline as built, mine with the language fix.
- `results/run1/` holds the first run of my version (Dec 11, same baseline). It answered 3 English
  questions in Hinglish, so it scored 12 of 15. That led to the prompt fix and the re-run.
