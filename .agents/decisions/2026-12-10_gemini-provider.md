# Gemini for the LLM calls
Proposed by: AI (Claude). Status: owner to confirm.

**Decision:** Google Gemini. Big model `gemini-3.5-flash` ($1.50 in / $9.00 out per 1M tokens), small model `gemini-3.5-flash-lite` ($0.30 / $2.50).
**Why:** both have a free tier, every response reports token usage (`usageMetadata`), and the price gap between the two models is large enough for routing to matter. Groq was considered first; as of 2026-12-10 third-party pages said its Llama models had moved to enterprise-only pricing, so its public prices were unclear.
**Changed on the first real run (Dec 10):** the first choice was `gemini-2.5-flash` + `gemini-2.5-flash-lite`. With a new key, the API answered that 2.5 Flash-Lite "is no longer available to new users". `gemini-3.1-flash-lite` kept returning 503 "high demand". So both models moved to the 3.5 family. Gemini 3.x refuses `thinkingBudget: 0`, so `llm.thinking_config()` sends `thinkingLevel: "minimal"` for 3.x (any thinking tokens that still come back are billed as output and counted).
**Limit found:** the free tier allows 20 requests a day per model for `gemini-3.5-flash`. The baseline alone needs 15 big-model calls, so a full eval plus a few test calls can run past it; `run_eval.py --resume` continues the next day without paying for answers twice.
**Gave up:** a "big" model that is really big (a Pro model has no free tier).
