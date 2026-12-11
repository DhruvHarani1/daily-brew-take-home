# baseline.py: the naive version. Sends the WHOLE knowledge base every time.
# Copied from the assignment. Only two changes, both marked "CHANGED":
#   1. call_llm is plugged in (it uses llm.py, always with the big model).
#   2. answer() also returns which model it used, so the cost script can price it.
import glob, time, json
import llm


def load_kb():
    text = ""
    for path in sorted(glob.glob("kb/*")):
        text += open(path, encoding="utf-8").read() + "\n"
    return text


SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you
are not sure and offer to connect the customer to the support team.
Never give medical advice.

KNOWLEDGE BASE:
{kb}
"""


def call_llm(system, user):
    """CHANGED: plugged in. The baseline always uses the big model."""
    return llm.call_llm(system, user, model=llm.BIG_MODEL)


def answer(question):
    kb = load_kb()
    start = time.time()
    text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb), question)
    return {"question": question, "answer": text,
            "input_tokens": tok_in, "output_tokens": tok_out,
            "latency_s": round(time.time() - start, 2),
            "model": llm.BIG_MODEL}  # CHANGED: added


if __name__ == "__main__":
    questions = [q.strip() for q in open("eval/questions.txt", encoding="utf-8") if q.strip()]
    results = [answer(q) for q in questions]
    json.dump(results, open("results_baseline.json", "w"), indent=2, ensure_ascii=False)
    print("done:", len(results), "questions")
