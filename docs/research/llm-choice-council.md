> Working note from the night of the build, kept as written. Scores and open items were true at that time only. For the current state, see the [README](../../README.md) and [EVALUATION.md](../../EVALUATION.md).

# Council: which LLM for production (18 Dec 2026)

## Facts checked
- Rules: free LLMs only (Groq / OpenRouter / Gemini / local). <60 s per answer. URL must stay live to 11 AM while judges run hidden reworded questions.
- Groq production models (changelog, Sep 2026): openai/gpt-oss-120b, openai/gpt-oss-20b, qwen/qwen3.8-27b, moonshotai/kimi-k2-instruct-0905. llama-3.3-70b and llama-3.1-8b are deprecated, so do not build on them.
- Groq free cap: about 1,000 requests/day per model on 5 Dec, reported to drop to 100/day per model from 14 Dec 2026 (third-party source, verify in console after key creation). Limits are per model, so models can be stacked.
- Gemini free tier exists in AI Studio; exact current limits must be read in the console (third-party tables are stale).

## Voices
- LLM expert: gpt-oss-120b is strongest free model on Groq for tool/JSON routing and short grounded wording; very fast (hundreds tok/s). qwen3.8-27b good Hinglish + JSON; gpt-oss-20b as cheap fallback. Gemini Flash is multimodal: best for one-off extraction of PNG chat, handwritten note, scans.
- NLP architect: LLM does only 2 jobs (route + word the answer). Numbers, clauses, refusals come from code. So model quality matters less than reliability and quota.
- Speed engineer: Groq gives ~1-3 s per call; Gemini Flash ~2-5 s. Both far under 60 s. Embeddings run locally (bge-small / e5-small via fastembed on CPU), no API quota.
- Validation specialist: 100 RPD/model is the real risk. Our eval runs (53 q x several rounds) plus judges' hidden test could exhaust one model. Need fallback chain and a no-LLM template path that still returns value + sources + refused.
- Grandmaster: judges grade design; "provider fallback chain + cache + deterministic core" is easy to explain in DECISIONS.md.
- Statistician: do not compare models on 53 shipped questions only; use the reworded set; a model swap must not drop score.

## Recommendation
1. Primary: Groq openai/gpt-oss-120b (route + answer, JSON mode, temperature 0).
2. Fallback 1: Groq qwen/qwen3.8-27b, then openai/gpt-oss-20b (separate per-model quotas).
3. Fallback 2: Gemini Flash (free AI Studio key), different provider so a Groq outage or quota does not kill the demo.
4. Last resort: template answer from tool output (no LLM) so /ask never fails.
5. Cache answers by (question, user, role) hash; run our evals on the fallback models to save primary quota for judges.
6. Offline extraction (images, handwriting): Gemini Flash once, saved as text sidecars. Audio: Groq whisper if still listed, else Gemini audio input.
7. Voice demo: browser Web Speech API (no LLM quota).
