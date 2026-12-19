> Working note from the night of the build, kept as written. Scores and open items were true at that time only. For the current state, see the [README](../../README.md) and [EVALUATION.md](../../EVALUATION.md).

# What is still not done (council consolidation, 19 Dec ~1:50 AM IST)

Sources: plans/task-list.md, plans/council-plan.md, research_notes/phase-verification-council.md, repo main @ e2e4a9b (EVALUATION.md, render.yaml, git history).

Current: live 107/110 (only miss E7). Groq exhausted: 96. Gemini-only local: 107. No-model floor (1:30 AM check): 93.

## A. Only the person can do (gates)
| # | Item | Why | Cost | Gain |
|---|---|---|---|---|
| 1 | Rotate Groq key (it is in the Git history), then make repo public | Eligibility; public repo would leak a live key | 5 min | Gate |
| 2 | Set SIU_PDF_PASSWORD on Render, re-score E7 | The one live miss | 5 min | +3 pts |
| 3 | Record 8-10 min video (video_script.md) | D9 voice is judged only from video | 30-40 min | +4 pts + judging |
| 4 | Final check of live URL + score.py near 8:45 AM, then freeze | URL must live till 11 AM | 10 min | Protects all |

## B. Build gaps Claude can do
| # | Item | Voice | Cost | Gain | Gate |
|---|---|---|---|---|---|
| 5 | Keep-warm ping on /health every 10 min (free external cron) | Speed engineer | 10 min | Protects hidden test from 60 s cold-start fails | First call < 5 s after idle |
| 6 | Full-answer cache on (question, user id, role); today only routing is cached | ML/Speed | 20 min | Saves model quota for judges (Groq-out = 96) | score.py unchanged, repeat call has 0 model hits |
| 7 | Raise no-model floor: deterministic F2 (manual vs wording), F5; re-check F4 (6404268 may have fixed) | Validation + Insurance | 30-45 min | +2-6 on no-model floor | score.py no-model up, reworded still 39/39 |
| 8 | Hidden-test reworded probe with Groq off (fallback only) on new claim IDs | Statistician | 10 min, few Gemini calls | Confidence, not points | No regression vs 39/39 |

## C. Dropped / changed on purpose (not re-proposed)
Cloud Run -> Render (works; moving now is risk with no point gain). Fine-tuning, rerankers, agent frameworks: left out by plan.
Already done since the 1:30 AM check: Gemini added to fallback chain; evals on fallback-only models (Gemini-only 107).

## Recommendation
Now: 1 and 2 (person, 10 min total, +3 and eligibility). Claude in parallel: 5 then 6. Then 7 if time before 6:30 AM. Video after 6:30 AM, final check 8:45 AM.
