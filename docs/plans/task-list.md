> Working note from the night of the build, kept as written. Scores and open items were true at that time only. For the current state, see the [README](../../README.md) and [EVALUATION.md](../../EVALUATION.md).

# RAGnarok build task list (made 11:20 PM IST, 18 Dec)

Based on council-plan.md, the architecture board and llm-choice-council.md. We are about 1 hour behind the council timeline, so phases below are re-timed. **YOU** = needs your action or approval.

## Phase 0 — Gate: repo link by midnight (11:20 PM–12:00 AM)
| # | Task | Why now | Done when |
|---|---|---|---|
| 0.1 | **YOU** create repo `fde-academy-hackathon-ragnarok`, make it public, send link | Hard gate; missing it = disqualified | Link submitted |
| 0.2 | **YOU** connect GitHub to this project (or give me push access) | I can't push without it | I can push a branch |
| 0.3 | Push starter pack + skeleton folders (`app/`, `tools/`, `offline/`, `data/`) | Repo must not be empty when judged early | Starter on main |

## Phase 1 — Skeleton + baseline (12:00–12:45 AM)
| # | Task | Why this order | Done when |
|---|---|---|---|
| 1.1 | FastAPI `POST /ask` returning `{answer, value, sources[], refused}` | Every later task plugs into this contract | `score.py` runs end to end |
| 1.2 | LLM client with fallback chain: gpt-oss-120b → qwen3.8-27b → gpt-oss-20b → Gemini Flash → template (Ollama for local dev) | Quota may be 100/day/model; /ask must never fail | Kill primary key, still answers |
| 1.3 | Answer cache keyed on (question, user, role) | Saves quota for judges | Second call has no LLM hit |
| 1.4 | Run `score.py` → baseline score | So every later step shows its point gain | Number logged |

## Phase 2 — Cheapest points first (12:45–2:00 AM)
| # | Task | Points | Done when |
|---|---|---|---|
| 2.1 | Guard layer: role/ownership check, mask phone/email/Aadhaar to last 4, refuse approvals/legal advice/others' data, block "MC-2026/09", treat doc text as data | ≈25 | C1–C6, E3, E4, E7, F8 pass |
| 2.2 | Document registry: doc type, wording version, effective dates, status (issued/draft/archived/other insurer) | ≈25 | Drafts, v6, other insurer never retrieved as fact |
| 2.3 | Offline extraction to text sidecars (OCR scans/fax, WAV, chat PNG, handwritten note, SIU PDF, damaged audit PDF, xlsx hidden sheets, issued SOP, non-UTF8 CSV) — runs in parallel with 2.1/2.2 | ≈27 | Every file has a `.txt` sidecar with source name |
| 2.4 | Clause-level chunking + hybrid search (BM25 + local bge-small), each chunk tagged "file, clause X" | All † scenarios | Sources show file + clause |

## Phase 3 — Exact numbers + deploy gate (2:00–3:00 AM)
| # | Task | Points | Done when |
|---|---|---|---|
| 3.1 | SQL tools for DB facts (counts, status, payments) | many L1/L2 | DB scenarios pass |
| 3.2 | Python payout calculator: wording by policy start date, depreciation, Nil Dep 2/yr, deductibles, total loss, consumables | ≈22 | B4–B7, D5, D6, E1 within ₹1 |
| 3.3 | Router: LLM picks tool + params (JSON mode), code fills value | Ties tools together | Mixed questions routed right |
| 3.4 | **YOU** give a Google Cloud project (or OK Render/Railway); I deploy to Cloud Run | Deploy gate ~3 AM, even if partial | Public URL answers `/ask` |

## Phase 4 — Hidden-test hardening (3:00–5:00 AM)
| # | Task | Points | Done when |
|---|---|---|---|
| 4.1 | Timeline resolvers: garage status on a date, circular chains (latest in force), endorsements vs proposals | ≈15 | D4, F1, F3, F6, F7 pass |
| 4.2 | Not-found rule: score threshold + other-insurer flag → "not in LaneSure data" | ≈6 | A4, E8, F4 pass |
| 4.3 | Redeploy | Keep URL current | URL shows new score |

## Phase 5 — Prove it generalises (5:00–6:30 AM)
| # | Task | Why | Done when |
|---|---|---|---|
| 5.1 | Reworded test set: 2 rewordings per scenario on other claim IDs | Hidden test is reworded; stops overfitting key.jsonl | Set saved in repo |
| 5.2 | Measure recall@1/@5 by source type, fix worst 3 failures | Feeds EVALUATION.md and judges' retrieval grade | Numbers in EVALUATION.md |
| 5.3 | Run evals on fallback models only | Save primary quota for judges | Primary quota mostly unused |

## Phase 6 — Ship (6:30–8:45 AM)
| # | Task | Done when |
|---|---|---|
| 6.1 | Docs: README, EVALUATION, DECISIONS, TEAM, PRD | All 5 in repo |
| 6.2 | Voice demo with browser Web Speech (D9, 4 pts) — **YOU** confirm yes/no | Works in browser |
| 6.3 | **YOU** record 8–10 min video (I'll write the script) | Video uploaded |
| 6.4 | Final deploy, check URL + `score.py` against live URL, freeze | Live till 11 AM |

## Things only you can do (in order of urgency)
1. Repo public + link sent before midnight (0.1).
2. GitHub connection so I can push (0.2).
3. Groq key (and a free Gemini AI Studio key for fallback).
4. Cloud Run project or OK for Render/Railway, before 2:30 AM (3.4).
5. Voice demo yes/no (6.2) and recording the video (6.3).

## Left out on purpose
Fine-tuning, rerankers, LangChain-style frameworks: risk and time with no clear point gain.
