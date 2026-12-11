| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) | LLM calls |
|---|---|---|---|---|---|---|
| Baseline | 1164 | 65 | 214.47 | 1.96 | 15 | 15 of 15 |
| Mine | 244 | 51 | 37.79 | 1.59 | 12 | 13 of 15 |

Note: answers that hit a 30 s retry wait (busy server or rate limit) are left out of average latency: 1 in Baseline, 1 in Mine. Their tokens and cost are still counted.

Cost formula, per answer: (input tokens × input price + output tokens × output price) ÷ 1,000,000 × 92.0 ₹/USD. Averaged over the 15 answers, × 1,000.
Prices used: gemini-3.5-flash: $1.5 in / $9.0 out per 1M tokens, gemini-3.5-flash-lite: $0.3 in / $2.5 out per 1M tokens. Token counts are the provider's own usage numbers.
Table built 2026-12-11 08:09 from results/run1/baseline.json and results/run1/mine.json.
