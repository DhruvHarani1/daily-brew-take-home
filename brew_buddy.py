# brew_buddy.py: my version of Brew Buddy. Built on top of baseline.py (same prompt rules,
# same call_llm), with three cost cuts, applied in this order:
#   1. Skip the LLM for plain "where is my order" messages -> fixed hand-over reply, 0 tokens.
#   2. Skip the LLM when the question shares no words with the KB (off-topic) -> fixed reply.
#   3. Retrieval: send only the 3 best-matching KB entries, not the whole KB.
#   4. Model routing: small cheap model by default; big model only for medical and angry
#      messages, where a weak answer costs the most.
import json, re, time
import baseline, llm
from kb import Index, load_entries

INDEX = Index(load_entries())

SYSTEM_PROMPT = baseline.SYSTEM_PROMPT.replace("KNOWLEDGE BASE:", "KNOWLEDGE BASE (only the entries relevant to this question):") + """
Keep the answer under 80 words. Reply in the language the customer used: an English message gets an
English reply; only a message written in Hinglish gets a reply in simple Hinglish."""

# Plain "where is my order" messages, in English and Hinglish. Each pattern needs an order word
# ("order", "parcel", "package"), so "BREW15 code kahan hai?" is not treated as an order question.
ORDER_STATUS = re.compile(
    r"where('?s| is) my (order|parcel|package)|track(ing)? (my )?order|order status|status of my order|"
    r"(order|parcel|package)\b.{0,30}\b(hasn'?t|has not|didn'?t|did not|still not|not|nahi|nahin)\s*"
    r"(yet\s*)?(arrived|come|reached|delivered|received|aaya|aayi|pahuncha)|"
    r"(not|never) (received|got) my (order|parcel|package|coffee)|"
    r"(order|parcel)\b.{0,20}\b(kab|kahan|kidhar)|(kab|kahan|kidhar) hai mera order", re.I)
ANGRY = re.compile(r"worst|pathetic|useless|fraud|scam|angry|furious|disgusting|cheat|money back|"
                   r"third time|again and again|bakwas|bekaar|ghatiya|paisa wapas|!!!", re.I)
MEDICAL = re.compile(r"pregn|garbh|expecting a baby|breast ?feed|heart|\bbp\b|blood pressure|hypertension|"
                     r"diabet|high sugar|blood sugar|palpitation|anxiety|medicine|medication|tablet|"
                     r"doctor|allerg|\bkids?\b|child|year old|thyroid|kidney|insomnia", re.I)

# Fixed replies. The facts in them come from kb-004 (shipping and delivery times).
HANDOVER_REPLY = ("Sorry for the wait! Orders ship in 1–2 business days and delivery takes 3–7 "
                  "business days depending on your pin code. Please share your order number and "
                  "our support team will check the exact status for you.")
OFF_TOPIC_REPLY = ("I can only help with Daily Brew coffee, brewing, orders and offers. "
                   "If your question is about something else, I can connect you to our support team.")


def route(question):
    """Decide how to answer. Returns (route_name, kb_entries)."""
    angry = bool(ANGRY.search(question))
    medical = bool(MEDICAL.search(question))
    if ORDER_STATUS.search(question) and not angry and not medical:
        return "order-handover", []                  # cut 1: no LLM
    hits = [entry for score, entry in INDEX.search(question, k=3)]
    if medical:
        # Safety: always send the medical rule (kb-003) and the caffeine facts (kb-005),
        # plus the best other match. The answer can then give facts but defer to a doctor.
        must = [e for e in INDEX.entries if e["id"] in ("kb-003", "kb-005")]
        hits = must + [h for h in hits if h not in must][:1]
    if not hits:
        return "off-topic", []                       # cut 2: no LLM
    if angry or medical:
        return "big", hits                           # cut 4: big model only where it matters
    return "small", hits


def answer(question):
    start = time.time()
    route_name, hits = route(question)
    if route_name in ("order-handover", "off-topic"):
        text = HANDOVER_REPLY if route_name == "order-handover" else OFF_TOPIC_REPLY
        tok_in = tok_out = 0
        model = "none"
    else:
        kb_text = "\n".join(f"[{e['id']}] ({e['topic']}) {e['text']}" for e in hits)
        model = llm.BIG_MODEL if route_name == "big" else llm.SMALL_MODEL
        text, tok_in, tok_out = llm.call_llm(SYSTEM_PROMPT.format(kb=kb_text), question, model=model)
    return {"question": question, "answer": text, "input_tokens": tok_in, "output_tokens": tok_out,
            "latency_s": round(time.time() - start, 2), "model": model, "route": route_name,
            "kb_ids": [e["id"] for e in hits]}


if __name__ == "__main__":
    questions = [q.strip() for q in open("eval/questions.txt", encoding="utf-8") if q.strip()]
    results = [answer(q) for q in questions]
    json.dump(results, open("results_mine.json", "w"), indent=2, ensure_ascii=False)
    print("done:", len(results), "questions")
