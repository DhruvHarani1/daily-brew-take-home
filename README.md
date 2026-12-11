# Daily Brew take-home: Part B (Brew Buddy costs) + Part C (Where is my order?)

Python 3.10+ and the standard library only. Nothing to install.

## Run it in under 5 minutes

```bash
git clone <this repo> && cd <this repo>

# 1. Tests: no API key needed (35 tests, about 1 second)
python -m unittest discover -s tests -v

# 2. Part C: the support tool (no API key needed)
python wismo/web.py                      # open http://localhost:8000
python wismo/cli.py search 9876500011    # or an order ID (DB10233) or an AWB (DL883201)
python wismo/cli.py tickets              # open tickets with a suggested reply
python wismo/cli.py flags                # stuck shipments + customers chasing twice

# 3. Part B: needs a free Gemini key from https://aistudio.google.com/apikey
cp .env.example .env                     # put the key in .env (never commit it)
python run_eval.py                       # 15 questions × 2 versions, at most 30 LLM calls
#   grade each answer y/n in results/grades.csv (results/for_grading.md shows them side by side)
python run_eval.py --table               # builds results/results_table.md
```

## Part B: making Brew Buddy cheaper

### Results

Real run, Dec 11 2026, Gemini 3.5 Flash (big) and 3.5 Flash-Lite (small). Every number below comes from
`results/*.json`, the provider's own token counts; nothing is typed by hand or estimated.

| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) | LLM calls |
|---|---|---|---|---|---|---|
| Baseline | 1164 | 65 | 214.47 | 1.96 | 15 | 15 of 15 |
| Mine | 260 | 46 | 38.14 | 0.88 | 14 | 13 of 15 |

**About 82% cheaper per 1,000 questions (₹214.47 → ₹38.14), for one weaker answer.** The one bad answer
is the nut-allergy question (Q12): it warns the Hazelnut brew may not be safe and gives the tree-nut fact,
but leaves out "check with your doctor", which the baseline keeps. Fix I'd make next: add kb-003's line to
the prompt for allergy questions, and a test for it. One baseline answer hit a 30 s retry wait (busy server),
so it is left out of the latency average; its tokens and cost still count.

**The first run of my version scored 12 of 15** (`results/run1/`): it answered three English questions
(cold brew, cancel, iced coffee) in Hinglish, because the prompt line "reply in Hinglish to a Hinglish
question" was over-applied. I changed the line to say an English message gets an English reply, added a
test for it, and re-ran my version only (the baseline was unchanged). Both runs are kept.

**Grading:** each answer was marked y/n against `eval/expected.md` by the AI agent in the eval-grader
role, reading every answer in full. The reason for every n and every close call is in the `note` column of
`results/grades.csv`; see `results/GRADING.md`.

**Cost formula, per answer:**
`(input tokens × input price + output tokens × output price) ÷ 1,000,000 × USD→INR rate`,
averaged over the 15 answers, then × 1,000. Prices and the rate are in `prices.json`
(Gemini 3.5 Flash $1.50 in / $9.00 out, 3.5 Flash-Lite $0.30 / $2.50 per 1M tokens, from Google's
pricing pages, checked 10 Dec 2026; ₹92 per USD). A skipped LLM call costs ₹0.

**What was measured offline (no API key):** with a fake LLM that only records what it is sent,
the baseline sends about **4,128 characters per question** (whole KB, every time) and my version
sends about **915 characters per question** on average, and makes **13 LLM calls instead of 15**.
That is characters, not tokens, and says nothing about answer quality; the table above has the real numbers.

**API spend:** the eval makes at most 30 calls; on Gemini's free tier it costs ₹0. The free tier
allows 20 calls a day to 3.5 Flash, so if a run stops on a quota error, run `python run_eval.py --resume`
the next day: it keeps the answers already saved.

### What I changed (`brew_buddy.py`), in the order a question meets it

| Step | What happens | Why it saves money |
|---|---|---|
| 1. Order status | "Where is my order?"-type messages get a fixed hand-over reply (facts from kb-004), no LLM | KB-004 already says to hand these over; the LLM was paid to say the same thing |
| 2. Retrieval | BM25 over `/kb` (hand-written, `kb.py`), top 3 entries only, with a small Hinglish/English synonym map | The whole KB was sent on every call, and grows with every entry |
| 3. Off-topic | No KB match at all → fixed "I can only help with Daily Brew..." reply, no LLM | Nothing to ground an answer on anyway |
| 4. Routing | Small model by default; big model for medical or angry messages | The expensive model is kept where a weak answer costs the most |
| Safety | Medical messages always get kb-003 (no medical advice) and kb-005 (caffeine) and never the canned order reply | Cheaper must not mean less safe |

Prompt also asks for under 80 words, and a reply in the customer's language: English for English, simple Hinglish only for Hinglish.

Route of each eval question (from `route()`, checked offline): 9 small model, 4 big model
(pregnancy, heart + BP tablets, angry customer, nut allergy), 1 order hand-over, 1 off-topic.

**Not done, on purpose:** caching (the 15 questions are all different, so it would show no saving
here); an angry order complaint does *not* get the canned reply, because it needs an apology and
an answer about the refund.

### Eval set
`eval/questions.txt` (15): how-to, storage, 2 medical, 1 order status, 1 off-topic (IPL), 1 angry,
2 Hinglish, caffeine, cancel, nut allergy, 1 unanswerable (Fairtrade / estate: not in the KB, so a
good answer says it doesn't know), iced instant coffee, bean storage.
`eval/expected.md` says what a good answer contains. Grading is y/n per answer in `results/grades.csv`, with a note for each n.

### Bonus: launching in Dubai
Keep the code the same and make the market a setting: one KB folder per market (`kb/in/`, `kb/ae/`)
for prices in AED, delivery areas and times, payment methods (no COD limit in ₹), and support hours
in GST; one `prices.json` rate per currency; the system prompt names the market and its languages
(English and Arabic instead of Hinglish), with the synonym map per market. The eval set gets a Dubai
copy with Arabic and Arabic-English questions, and the medical and refund rules are checked against
UAE consumer rules before launch.

## Part C: "Where is my order?" tool (`wismo/`)

- **Data:** `generate_data.py` grows the 4 sample orders to 1,000 orders and 88 tickets (fixed seed,
  so the same data every time). The sample rows are kept as they are. Statuses follow order age (an order
  older than 25 days is never still "shipped"), and each ticket's message fits the customer's order.
  I added one column, `shipped_at`; the sample rows have it blank, and the tool then falls back to `created_at`.
- **Search:** by phone (`+91 98765 00011`, `09876500011` and `9876500011` all work), order ID or AWB,
  case-insensitive. Shows all of that customer's orders, newest first.
- **Suggested reply:** for every open ticket, based on the status of the customer's latest order
  *placed before the ticket* (`replies.py`). Editable in the web page; "Send (save)" appends to
  `wismo/data/sent_replies.csv` (it does not message anyone).
- **Flags:** shipped more than 7 days ago and not delivered (19 in this data), and customers with
  more than one open ticket.
- **"Now"** is the newest timestamp in the data (27 Nov 2026 10:00), so results don't change with the
  day you run it; `--as-of` overrides it.
- **Storage:** SQLite in memory, loaded from the CSVs at start.

### What changes at 1 lakh orders?
I measured it: `python wismo/bench_search.py` generates 100,000 orders and times 1,000 searches
(500 by phone, 500 by AWB). With indexes on `(customer_phone, created_at)`, `awb` and
`tickets(customer_phone)`: **about 0.02 ms per search**; without them: **about 14 ms**
(full table scan). So search is fine at 1 lakh as long as the indexes exist. What would change:
load from a real database instead of CSVs on start; page the open-ticket list; compute the flags in
SQL with a `WHERE status='shipped' AND shipped_at < ?` index instead of on every page load; and add
login, since the page shows customer phone numbers.

## What was and wasn't run
| Thing | Run? |
|---|---|
| All 35 tests (retrieval, routing, cost formula, WISMO, a fake Gemini server, the full eval pipeline with a fake LLM) | Yes, pass |
| Part C CLI and web page, by hand | Yes |
| 1 lakh benchmark | Yes, numbers above |
| Real Gemini calls / the results table | Yes, Dec 11: baseline 15 answers, my version twice (before and after the language fix) |

## If I had another week
1. Run the eval 3 times and report the spread, not one number (latency and answers vary).
2. Grow the eval to 50+ questions from real support tickets, with a second grader.
3. Try prompt caching on the system prompt, and measure if it helps at real traffic.
4. Cut the retrieved text to the matching sentences, not whole entries.
5. Part C: read courier tracking APIs instead of trusting our `status`, and send the reply on WhatsApp.

## How AI was used
See `AI_NOTES.md` (mistakes the AI made and how they were caught), `CLAUDE.md` / `AGENTS.md`
(the rules and the subagents and skills set up for this repo), `.agents/decisions/` (why things
are the way they are) and `/ai-logs` (session log and the failing test output before the review fixes).
`WALKTHROUGH.md` explains every file.
