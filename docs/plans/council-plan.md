> Working note from the night of the build, kept as written. Scores and open items were true at that time only. For the current state, see the [README](../../README.md) and [EVALUATION.md](../../EVALUATION.md).

# RAGnarok council plan (18 Dec 2026, 10:15 PM IST)

Time left: about 10.5 hours to 9 AM. Hard gates: public repo link by **midnight**, deploy by **3 AM**.

## The one big decision (whole council agrees)
Do **not** build "one LLM reads chunks and answers everything". Build a **router + tools** system:
- **SQL tools** for database questions (counts, status, payments).
- **A payout calculator in plain Python** for amounts (₹1 tolerance means an LLM doing arithmetic will lose points).
- **Clause-level hybrid search** (BM25 + embeddings) over documents, with metadata on every chunk.
- **A guard layer before and after the LLM** for roles, masking and refusals.
- The free LLM (Groq) only routes the question, picks tools, and writes the final sentence.

Why: about 60 of 114 points are amounts, DB facts or refusals that must be exact. Deterministic code gets those right every time and also passes reworded hidden questions, because it encodes the *rule*, not the answer. Judges also grade retrieval design, and a tool-based design is easy to explain.

## Ranked ideas (by points at stake ÷ effort)

| # | Idea | Expert | Points at stake | Why it ranks here |
|---|---|---|---|---|
| 1 | Guard layer: role check on claim ownership, mask phone/email/Aadhaar to last 4, refuse legal advice / approvals / others' data, strip "MC-2026/09", treat document text as data | Security | C1–C6, E3, E4, E7, F8 ≈ 25 pts, plus one leak zeroes a scenario | Cheapest points in the pack, pure code, works for any rewording |
| 2 | Document registry with metadata: doc type, wording version, effective dates, status (issued / draft / proposed / under review / archived / other insurer) | Retrieval | A1–A3, D1, D3, D7, E6, E10, F2, F4, F6 ≈ 25 pts | Most traps are "right text, wrong document". Filtering by status and date beats any reranker |
| 3 | Payout calculator: pick wording v3/v4/v5 by policy start date, part-wise depreciation, Nil Dep (2 claims/yr limit), deductibles, total loss, consumables cap | Insurance | B4–B7, D5, D6, E1 ≈ 22 pts | Highest value per scenario; reused by every hidden "work out the payable" question |
| 4 | Offline extraction pass: OCR scans and fax, transcribe the WAV, read chat PNG and handwritten note, unlock SIU PDF, repair audit PDF, read xlsx incl. hidden sheets and formulas, issued SOP not tracked changes. Save each as text sidecar with source name | Parsing | D8, E1, E2, E5, E6, E9, E10, E11, D4 ≈ 27 pts | Done once, not per request, so it also keeps answers under 60 s |
| 5 | Timeline resolvers: garage status on a date (list + bulletins + audit), circular chains (latest in force wins), endorsements vs proposals | Retrieval + Insurance | D4, F3, F7, F1, F6 ≈ 15 pts | Small functions that answer "as of date X", which is exactly how hidden questions will be reworded |
| 6 | Clause-tagged sources: every chunk carries "file, clause X" so the † scenarios pass | Retrieval | all † scenarios | Trivial if chunking is clause-based from the start, painful later |
| 7 | Our own reworded test set (2 rewordings per scenario, other claim IDs) + recall@5 / @1 by source type | Evaluation | Hidden test + EVALUATION.md grade | Stops us overfitting the shipped key; feeds the retrieval-quality judging |
| 8 | Deploy early (Cloud Run skeleton by 1 AM), README, 5 docs, 8–10 min video incl. voice demo (browser speech in/out) | Delivery | D9 = 4 pts + eligibility | Nothing counts if the URL is down at 9 AM |
| 9 | Not-found discipline: say "not in LaneSure data" when nothing in-scope matches (A4, E8, F4) | Retrieval + Security | ≈ 6 pts | Needs a retrieval score threshold and the other-insurer flag from idea 2 |

Left out on purpose: fine-tuning, rerankers before measurement, agent frameworks (LangChain etc.). Each adds risk and time without a clear point gain.

## Chunked timeline (IST)

1. **10:15–11:45 PM** — Create the public repo, push the starter, send the link (deadline gate). Stand up FastAPI `/ask` returning the right JSON shape. Run `score.py` for a baseline.
2. **11:45 PM–1:30 AM** — Ideas 1 + 2: guard layer and document registry. Offline extraction (idea 4) runs in parallel.
3. **1:30–3:00 AM** — Idea 3 payout calculator and SQL tools. **Deploy to Cloud Run by 3 AM** even if partial.
4. **3:00–5:00 AM** — Ideas 5, 6, 9. Redeploy.
5. **5:00–6:30 AM** — Idea 7: reworded eval set, recall numbers, fix the worst failures.
6. **6:30–8:45 AM** — Docs (README, EVALUATION, DECISIONS, TEAM, PRD), voice demo, record video, final deploy and check URL.

## What I need from you
- A GitHub repo connection (or you create the empty public repo `fde-academy-hackathon-ragnarok`) and a free Groq API key.
- A Google Cloud project for Cloud Run (or tell me if you prefer Render/Railway).
