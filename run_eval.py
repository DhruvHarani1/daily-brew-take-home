# run_eval.py: run baseline and my version on the same 15 questions and build the results table.
#
#   python run_eval.py           -> runs both (needs GEMINI_API_KEY in .env), saves results/,
#                                   writes results/for_grading.md and an empty results/grades.csv
#   (grade by hand: put y or n in results/grades.csv for each answer)
#   python run_eval.py --resume  -> same, but keeps answers already saved (after a provider outage)
#   python run_eval.py --table   -> rebuilds results/results_table.md from saved results + grades
#
# Every number in the table comes from the saved results files. Nothing is typed in by hand.
import csv, json, os, sys, time
from datetime import datetime

RESULTS = "results"
PAUSE_S = float(os.environ.get("EVAL_PAUSE_S", "7"))  # gap between calls, keeps us under free-tier limits


def run_version(name, answer_fn, questions):
    import llm
    out = []
    path = f"{RESULTS}/{name}.json"
    if "--resume" in sys.argv and os.path.exists(path):   # pick up after a crash, keep paid answers
        out = [r for r in json.load(open(path, encoding="utf-8"))]
        assert [r["question"] for r in out] == questions[:len(out)], "saved answers don't match questions"
        print(f"  [{name}] resuming after {len(out)} saved answers")
    for i, q in enumerate(questions, 1):
        if i <= len(out):
            continue
        waits_before = llm.waits
        r = answer_fn(q)
        r["retried_after_wait"] = llm.waits > waits_before  # True = latency includes a 30 s wait
        print(f"  [{name}] {i}/{len(questions)}  {r['input_tokens']} in / {r['output_tokens']} out  {r['latency_s']} s")
        out.append(r)
        # save after every answer, so a crash half-way doesn't lose the answers we already paid for
        json.dump(out, open(f"{RESULTS}/{name}.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        if r["model"] != "none" and i < len(questions):
            time.sleep(PAUSE_S)  # outside the timed part, so it does not change latency
    return out


def write_grading_sheet(questions, base, mine):
    expected = [line.split("|")[3].strip() for line in open("eval/expected.md", encoding="utf-8")
                if line.startswith("| ") and line.split("|")[1].strip().isdigit()]
    with open(f"{RESULTS}/for_grading.md", "w", encoding="utf-8") as f:
        f.write("# Answers to grade\n\nPut y (good) or n (bad) for each answer in results/grades.csv.\n\n")
        for i, q in enumerate(questions):
            f.write(f"## {i+1}. {q}\n\n**Expected:** {expected[i]}\n\n"
                    f"**Baseline:** {base[i]['answer']}\n\n"
                    f"**Mine** (route: {mine[i]['route']}, KB: {', '.join(mine[i]['kb_ids']) or 'none'}): "
                    f"{mine[i]['answer']}\n\n")
    if not os.path.exists(f"{RESULTS}/grades.csv"):
        with open(f"{RESULTS}/grades.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["q", "question", "baseline_good", "mine_good", "note"])
            for i, q in enumerate(questions, 1):
                w.writerow([i, q, "", "", ""])


def summary(results, prices, grades, column):
    n = len(results)
    usd_inr = prices["usd_to_inr"]
    # cost of one answer (₹) = (input_tokens × input price + output_tokens × output price) / 1,000,000 × USD→INR
    cost = sum((r["input_tokens"] * prices["models"][r["model"]]["input"] +
                r["output_tokens"] * prices["models"][r["model"]]["output"]) / 1e6 * usd_inr
               for r in results)
    marks = [g[column].strip().lower() for g in grades]
    good = f"{marks.count('y')}" if all(m in ("y", "n") for m in marks) and marks else "not graded yet"
    return {"in": sum(r["input_tokens"] for r in results) / n,
            "out": sum(r["output_tokens"] for r in results) / n,
            "cost_1000": cost / n * 1000,
            # a 30 s retry wait is the provider's outage, not our latency: leave those answers out
            "latency": (sum(r["latency_s"] for r in results if not r.get("retried_after_wait")) /
                        max(1, sum(1 for r in results if not r.get("retried_after_wait")))),
            "good": good,
            "llm_calls": sum(1 for r in results if r["model"] != "none"),
            "waited": sum(1 for r in results if r.get("retried_after_wait"))}


def write_table():
    prices = json.load(open("prices.json", encoding="utf-8"))
    base = json.load(open(f"{RESULTS}/baseline.json", encoding="utf-8"))
    mine = json.load(open(f"{RESULTS}/mine.json", encoding="utf-8"))
    grades = list(csv.DictReader(open(f"{RESULTS}/grades.csv", encoding="utf-8")))
    rows = [("Baseline", summary(base, prices, grades, "baseline_good")),
            ("Mine", summary(mine, prices, grades, "mine_good"))]
    lines = ["| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) "
             "| Avg latency (s) | Good answers (out of 15) | LLM calls |",
             "|---|---|---|---|---|---|---|"]
    for name, s in rows:
        lines.append(f"| {name} | {s['in']:.0f} | {s['out']:.0f} | {s['cost_1000']:.2f} | "
                     f"{s['latency']:.2f} | {s['good']} | {s['llm_calls']} of {len(base)} |")
    models = ", ".join(f"{m}: ${p['input']} in / ${p['output']} out per 1M tokens"
                       for m, p in prices["models"].items() if m != "none")
    waited = {name: s["waited"] for name, s in rows if s["waited"]}
    if waited:
        lines += ["", "Note: answers that hit a 30 s retry wait (busy server or rate limit) are left out of "
                  "average latency: " + ", ".join(f"{n} in {name}" for name, n in waited.items()) +
                  ". Their tokens and cost are still counted."]
    lines += ["", f"Cost formula, per answer: (input tokens × input price + output tokens × output price) "
                  f"÷ 1,000,000 × {prices['usd_to_inr']} ₹/USD. Averaged over the 15 answers, × 1,000.",
              f"Prices used: {models}. Token counts are the provider's own usage numbers.",
              f"Table built {datetime.now():%Y-%m-%d %H:%M} from results/baseline.json and results/mine.json."]
    open(f"{RESULTS}/results_table.md", "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    os.makedirs(RESULTS, exist_ok=True)
    if "--table" not in sys.argv:
        import baseline, brew_buddy
        questions = [q.strip() for q in open("eval/questions.txt", encoding="utf-8") if q.strip()]
        print("Running baseline (whole KB, big model)...")
        base = run_version("baseline", baseline.answer, questions)
        print("Running mine (retrieval + routing + skip-LLM)...")
        mine = run_version("mine", brew_buddy.answer, questions)
        write_grading_sheet(questions, base, mine)
        print("\nSaved. Grade the answers in results/grades.csv (y/n), then: python run_eval.py --table\n")
    write_table()
