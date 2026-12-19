# RAGnarok model comparison, 19 Dec 2026

Code: commit 8ea5535 (copy made with git archive; the repo was not touched). One model at a time, same prompts, 12 s call limit and 2 tries as app/llm.py.
Rate-limit waits were left out of the timings and did not count as failures. Scenario score: 53 questions, 19 model calls. Reworded: 82 questions, 18 of them document questions.

| Model | Score | Reworded passed/tested | Of which document questions | Median call | 90th pct | Failed calls |
|---|---|---|---|---|---|---|
| gemini-3.1-flash-lite | 110/110 | 82/82 | 18/18 | 1.09 s | 1.97 s | 0 of 64 |
| gemini-3.5-flash-lite | 110/110 | 57/57 | 1/1 | 0.82 s | 1.00 s | 0 of 21 |
| qwen3.8-27b (Groq) | 110/110 | 57/57 | 1/1 | 0.45 s | 0.69 s | 0 of 21 |
| gpt-oss-120b (Groq) | 110/110 | 57/57 | 1/1 | 0.86 s | 1.22 s | 0 of 21 |
| gpt-oss-20b (Groq) | 108/110 | 60/60 | 4/4 | 0.82 s | 1.29 s | 0 of 26 |
| gemma-4-26b-a4b-it (Gemini API) | 107/110 | 79/82 | 15/18 | 10.1 s | 12.3 s | 25 of 64 |
| no model | 99/110 | 71/82 | 7/18 | - | - | - |

No result: gemma-4-31b-it (10 of 10 calls failed, 503 or timeout); gemini 3.5/3.6/3.7/3.8-flash (no reply to a one-line prompt in 40 s, 3.8 later 503); gemini-2.5-flash-lite (404, closed to new users); OpenRouter (no key in app/.env).

## Council
- Validation: the top four tie. The sets were used to tune the app, so 110 is not evidence about unseen questions.
- Statistician: one run, 19 model calls in the scenario set; a 2-point gap is one question. Reworded runs on 3.5-flash-lite and Groq stopped early on daily quota.
- Error analysis: 20b said Engine Protect is capped at Rs 50,000 (manual 6.4) though the wording grants it without a cap: a confident wrong answer. Gemma's F2 loss and at least some of its other losses were the no-model fallback after failed calls.
- LLM expert: gpt-oss models write about 250-290 tokens a call (reasoning) against about 70-80 for Gemini Lite and Qwen.
- Speed: Qwen is fastest; Gemma is too slow for the 12 s limit.
- Architect: keep two providers. Daily limits per model: Gemini Lite 500 (seen for 3.5), Groq 100.
- Grandmaster: protect quota before the hidden test; 3.5-flash-lite reached its 500 a day during this run.

Ranking for the chain: 3.5-flash-lite, 3.1-flash-lite, qwen3.8-27b, gpt-oss-120b, gpt-oss-20b.
Only change from today: Qwen ahead of gpt-oss-120b. Not applied.
Still open: 17 document questions on 3.5-flash-lite, Qwen and 120b, 14 on 20b (needs fresh daily quota).
