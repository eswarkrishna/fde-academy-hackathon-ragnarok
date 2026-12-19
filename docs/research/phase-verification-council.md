> Working note from the night of the build, kept as written. Scores and open items were true at that time only. For the current state, see the [README](../../README.md) and [EVALUATION.md](../../EVALUATION.md).

# Phase verification + council review (19 Dec, ~1:30 AM IST)

Checked repo branch claude/project-thread-hxlkr4 (= main, commit 6b2ce26) against plans/task-list.md.

## Phase by phase
| Phase | Task | State | Evidence |
|---|---|---|---|
| 0 | Repo created, starter pushed | Done | main has kit + app |
| 0 | Repo public | NOT DONE | GitHub API: private=true |
| 1 | POST /ask contract | Done | app/app.py, score.py runs |
| 1 | LLM fallback chain | Done (changed) | Groq 120b -> qwen3.8-27b -> 20b -> OpenRouter gemma-4-31b (not Gemini Flash); no-model path answers from tools |
| 1 | Answer cache | Partial | cached_route caches routing only, not the full answer |
| 1 | Baseline logged | Done | EVALUATION.md 94 -> 98 -> 107 |
| 2 | Guard layer | Done | app/guard.py: mask last 4, MC-2026/09 strip, refusals |
| 2 | Document registry | Done | ingest.py status field (draft, proposed, withdrawn, other_insurer...) |
| 2 | Offline extraction | Done except SIU | offline/readings.json: scans, fax, field note, chat PNG, WAV, rate image |
| 2 | Clause chunks + hybrid search | Done | search.py; recall@5 34/40 |
| 3 | SQL tools | Done | desk.py |
| 3 | Payout calculator | Done | check_tools.py: 815/815 amounts, 23/23 rule checks (re-run today) |
| 3 | Router | Done | app.py |
| 3 | Deploy | Done (Render, not Cloud Run) | README URL; not reachable from this container to confirm |
| 4 | Timeline resolvers | Done | D4, F1, F3, F6, F7 pass |
| 4 | Not-found rule | Partial | E8 passes; F4 fails without model |
| 5 | Reworded set + recall | Done | eval/reworded.py 39/39 no-model today; retrieval table |
| 5 | Evals on fallback models | Unknown | not recorded |
| 6 | 5 docs | Done | README, EVALUATION, DECISIONS, TEAM, PRD |
| 6 | Voice demo | Done | app/page.html Web Speech in/out |
| 6 | Video | Person's step | video_script.md exists |
| 6 | Final live check | Not verified here | Render host blocked from container |

Re-run today, no model and no embeddings (HF blocked here): 93/110. Misses: E7 (SIU locked), F2, F4, F5, two L1 points. Docs report 107 with model + embeddings.

## Risks found
1. Repo private. Groq key was committed once in an example file and is still in history: rotate the key before going public.
2. SIU_PDF_PASSWORD not set on Render (render.yaml). Setting it would likely recover E7 (3 pts); guard must keep SIU content manager-only. Auto mode blocked me from testing it locally, so person decides.
3. Render free plan sleeps after idle; a cold start can exceed the 60 s limit on judges' first call. Free fix: external ping every 10 min until 11 AM.
4. Free LLM cap (~100/day/model). Floor without model is 93; make F4/F2/F5 deterministic to raise the floor.

## Council ideas (ranked by points per effort)
1. Security/Delivery: rotate key, flip public. Gate, 0 pts but eligibility.
2. Validation: set SIU password env on Render, re-score E7. +3 pts, 5 min.
3. Speed: keep-warm ping on /health. Protects every hidden-test point.
4. Retrieval + Insurance: deterministic "other insurer -> not in LaneSure data" (F4) and manual-vs-wording (F2) rules. +2-4 pts on no-model floor, ~30 min, gate: score.py no-model + reworded still 39/39.
5. ML: full-answer cache keyed on (question, user, role). Saves quota for judges, ~20 min.
6. Statistician: run reworded set once on the fallback model only to confirm the floor; don't tune on key.jsonl.
