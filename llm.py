# llm.py: the one place that talks to an LLM provider.
# Provider: Google Gemini (free tier available, and every response reports token usage).
# Uses only the Python standard library, so there is nothing to pip install.
import json, os, time, urllib.request, urllib.error


def load_env(path=".env"):
    """Tiny .env reader: KEY=value lines. Real environment variables win."""
    if not os.path.exists(path):
        return
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


load_env()
BIG_MODEL = os.environ.get("BIG_MODEL", "gemini-3.5-flash")
SMALL_MODEL = os.environ.get("SMALL_MODEL", "gemini-3.5-flash-lite")
waits = 0  # how many times we had to wait and retry (see run_eval.py)
TRIES = 5        # Gemini returns 503 "high demand" for minutes at a time
URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def thinking_config(model):
    """Keep hidden "thinking" as low as the model allows, so both versions are compared fairly.
    Gemini 2.5 turns it off with thinkingBudget 0; Gemini 3.x refuses that and takes thinkingLevel."""
    if model.startswith("gemini-2.5"):
        return {"thinkingBudget": 0}
    return {"thinkingLevel": "minimal"}


def call_llm(system, user, model=BIG_MODEL):
    """Send one question. Returns (answer_text, input_tokens, output_tokens).
    Token numbers come from the provider's own usageMetadata, not from our guess."""
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise SystemExit("GEMINI_API_KEY is missing. Copy .env.example to .env and put your key in it.")
    body = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 400,
                             "thinkingConfig": thinking_config(model)},
    }
    req = urllib.request.Request(
        URL.format(model=model), data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": key})

    global waits
    for attempt in range(TRIES):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.load(resp)
            if data.get("candidates"):
                break
            problem = f"no answer in response: {str(data)[:200]}"
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504):  # a real error (bad key, bad model): stop
                raise SystemExit(f"LLM call failed: HTTP {e.code}: {e.read().decode()[:300]}")
            problem = f"HTTP {e.code}"
        except urllib.error.URLError as e:
            problem = f"network error: {e.reason}"
        if attempt == TRIES - 1:
            raise SystemExit(f"LLM call failed {TRIES} times: {problem}")
        # Rate limit or temporary error: wait and retry. The wait ends up inside this
        # question's latency, so we count it and run_eval.py marks the row.
        print(f"  {problem}, waiting 30 s and retrying")
        waits += 1
        time.sleep(30)

    parts = data["candidates"][0].get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts).strip()
    usage = data.get("usageMetadata", {})
    tok_in = usage.get("promptTokenCount", 0)
    # Thinking tokens are billed as output, so count them too (0 when thinking is off).
    tok_out = usage.get("candidatesTokenCount", 0) + usage.get("thoughtsTokenCount", 0)
    return text, tok_in, tok_out
