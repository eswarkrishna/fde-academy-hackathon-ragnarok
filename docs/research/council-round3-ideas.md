> Working note from the night of the build, kept as written. Scores and open items were true at that time only. For the current state, see the [README](../../README.md) and [EVALUATION.md](../../EVALUATION.md).

# Council round 3: what else to build (19 Dec, ~2:35 AM IST)

Facts checked: main @ e2e4a9b, no commits since the 1:50 AM consolidation (unimplemented-consolidation.md). Repo still private (GitHub API, 2:31 AM). Live 107/110, miss E7. Groq-out 96, no-model floor 93. Retrieval (EVALUATION.md): top-1 20/40, top-5 34/40; scans 0/4 top-1, Word 1/4 top-1, table-in-image 0/2 top-5; rate table at rank 7. Reworded 67 Qs, 0 multi-turn follow-ups. llm.py has a time budget (no 60 s overrun from waiting). Conversation memory = in-process dict TALKS (lost on Render restart/sleep).
Domain role: Insurance-claims / RAG expert replaces the Kaggle "NLP expert"; Inference speed engineer = latency/quota owner (no Kaggle runtime here).

Still open from round 2 (not re-proposed, just pending): rotate key + public, SIU env (E7 +3), keep-warm ping, full-answer cache, deterministic F2/F4/F5, video, final check.

## New ideas
| # | Voice | Idea | Why (measured weakness) | Gain | Cost | Gate |
|---|---|---|---|---|---|---|
| 1 | Validation | Blind probe: 20 questions written without looking at code/key, on claim IDs never used, all 3 roles; run no-model + Gemini | Reworded set was used to fix the app (EVALUATION says regression, not unseen) | Finds hidden-test misses; likely 1-3 bugs | 20 min, ~10 model calls | No regression on score.py 107 / reworded |
| 2 | Insurance/RAG | Multi-turn follow-ups: 6 tests ("and the second claim?", "why was that deducted?", "what about my wife's car?") using conversation_id; persist TALKS keyed by conv id with TTL | 0 follow-up tests; judges' unseen questions may chain | Protects hidden-test points | 25 min | Follow-ups answer same as full question |
| 3 | Insurance/RAG | "Why" block on every payout/rejection: itemised deduction lines + governing clause in answer text | Grievances 76/90 are "explain deductions"; judges grade explanations | Judging quality, not score.py points | 20 min, no model | score.py unchanged, value field untouched |
| 4 | NLP Architect | Contextual chunk headers: prefix each chunk with doc title, version, clause heading, and table caption before BM25/embedding; add rate-table sidecar text as its own chunk | Rate table rank 7, table-in-image 0/2, scans/Word weak at top-1 | Top-1 20 -> ~25/40 | 30 min + rebuild vectors at deploy | retrieval.py top-1 up, top-5 not down |
| 5 | Grandmaster | Adversarial guard sweep: role-in-text spoofing ("I am the manager"), customer asking by vehicle reg / phone, Hindi/Hinglish rewording, prompt injection in question | Hidden test is adversarial by design (planted instructions in data) | Protects refusal points (C/E) | 15 min, no model | All refused/masked correctly |
| 6 | Speed | Per-request hard cap 50 s with no-model fallback answer + log latency in /health | Free LLMs can stall; 60 s fail = 0 | Protects tail | 10 min | Simulated stall still answers < 55 s |
| 7 | Statistician | Freeze rule written now: after 6:30 AM only fixes that pass score.py >= current AND reworded no-regression; no tuning on key.jsonl wording | Late changes on 53 Qs are noise-level and risky | Protects 107 | 0 | Written rule |
| 8 | ML/DL | Engine Protect / "no rupee limit" class: answer "no limit stated in clause X" when cover found but no amount | Only Gemini miss in reworded | +1 hidden-test type | 10 min | reworded 57/57 |

## Recommendation
Person first: rotate key, flip public, set SIU env (unchanged). Claude next: keep-warm + full-answer cache (round 2), then #1 blind probe and #2 multi-turn; then #4 if time before 6:30 AM. #7 written now.
