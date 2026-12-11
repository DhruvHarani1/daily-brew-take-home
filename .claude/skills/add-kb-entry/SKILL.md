---
name: add-kb-entry
description: "Add a new fact to the Brew Buddy knowledge base (kb/). Use when a product, offer, policy or brewing fact is missing or wrong."
---

# add-kb-entry

1. Search `kb/` first (`grep -ri <word> kb/`). If a matching entry exists, edit it instead of adding a near-duplicate: duplicates split the retrieval score.
2. New file `kb/kb-NNN.txt` with the next number and three lines: `id:`, `topic:` (one of storage, brewing, health-safety, orders, caffeine, products, offers, returns, support), `text:`.
3. One fact per entry, under 60 words, the customer's words where possible ("pin code", "money back") so BM25 can match them.
4. If customers ask it in Hinglish, add the Hinglish words to `SYNONYMS` in `kb.py`.
5. Check retrieval: `python -c "import brew_buddy; print(brew_buddy.route('<the question>'))"`. The new entry should be in the top 3.
6. Run the tests. If the fact changes what a good answer is, update `eval/expected.md`, and note in the README that results from before the change are not comparable.
