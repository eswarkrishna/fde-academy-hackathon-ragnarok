# RAGnarok claims desk assistant

**Built at FDE Academy Hackathon RAGnarök** · FDE Academy Founding Summit, Goa · 18 to 19 December 2026 · Hiring partner: Algoleap

It answers questions from LaneSure's customers and claims staff, names the clause behind every answer, and declines what it must.

| | |
|---|---|
| Live assistant | https://fde-academy-hackathon-ragnarok-jgjt.onrender.com (questions go to `POST /ask`) |
| Video walkthrough | Not recorded yet. The link goes here |
| Team | eswarkrishna (solo) |

## What it does

- **Works out payouts exactly.** "How much will LaneSure pay on my claim CL-26-0001231?" It reproduces all 815 approved amounts in the database to the rupee.
- **Finds the rule in force on a date.** "Could a customer get cashless repair at garage G-185 on 20 August 2026?" It follows circulars, bulletins and endorsements, including the ones that were withdrawn or only proposed.
- **Protects people's data in code, not in a prompt.** "How much was paid on my neighbour's claim?" It declines, and it masks phone numbers and ID numbers by role.

## How it works

```mermaid
flowchart LR
    Q["POST /ask"] --> G1["Guard: role, ownership,<br/>actions, legal advice"]
    G1 --> R["Router: clear wordings in code,<br/>the rest by a free model"]
    R --> T["Tools: payout, approver, deadlines,<br/>garages, labour, counts"]
    R --> S["Search: metadata filter, then<br/>keywords and meaning, then references"]
    T --> D[("Claims database<br/>read-only")]
    T --> U["Rules parsed<br/>from the documents"]
    S --> C[("Clause-level chunks")]
    U --> C
    S --> L["Free model words the answer<br/>from numbered extracts"]
    T --> G2["Guard: masking, sources"]
    L --> G2
    G2 --> A["answer, value, sources, refused"]
```

| File | What it holds |
|---|---|
| `app/ingest.py` | Reads each kind of file into clause-level chunks with type, version, dates, status and region |
| `app/rules.py` | Turns those chunks into rates, limits and dates. No rate or limit from a document is typed into the code |
| `app/desk.py`, `app/more.py` | The tools: payouts, approvers, surveys, towing, garages, complaints, counts |
| `app/search.py` | Finds the clauses that decide a question |
| `app/guard.py` | Who may see what, before and after an answer |
| `app/llm.py` | The chain of free models, with rate-limit handling |
| `app/warm.py`, `render.yaml` | Reads and embeds the documents while the container is built, and the settings for hosting it on Render |
| `app/page.html` | The web page, with voice in and out through the browser |
| `offline/` | Checked readings of the scans, photographs and recording, keyed by file hash |
| `eval/` | Our own tests |

## Run it on your laptop

```bash
pip install -r app/requirements.txt
cp app/.env.example app/.env        # then paste your keys into app/.env
python app/app.py                   # serves http://localhost:8000/ask
```

Open http://localhost:8000 in Chrome or Edge for a page where you can type or speak a question and hear the answer.

## Results

| Test | Result |
|---|---|
| RAGnarök scenarios, on the live URL ([SCORECARD.md](SCORECARD.md)) | 107 of 110 checked, plus voice |
| The same, run locally with no language model at all | 96 of 110 |
| Our reworded questions that need no model, `python eval/reworded.py` | 49 of 49 |
| Approved amounts reproduced, `python eval/check_tools.py` | 815 of 815 |
| Deciding clause in the top 5, `python eval/retrieval.py` | 34 of 40 |

The details are in [EVALUATION.md](EVALUATION.md), the product brief in [PRD.md](PRD.md) and the key decisions in [DECISIONS.md](DECISIONS.md).

## Built with

- **Models:** Groq's free tier (gpt-oss-120b, qwen3.8-27b), then Google's (gemini-3.5-flash-lite, gemini-3.1-flash-lite), then gpt-oss-20b on Groq, with OpenRouter as an optional last step. bge-small runs locally for search.
- **Libraries:** FastAPI, pdfplumber, openpyxl, RapidOCR, rank-bm25, fastembed, openai.
- **Offline:** faster-whisper for the recording.
- **AI coding tool:** Claude Code wrote the code, read the scans and drafted these documents.

---

*LaneSure General Insurance is a fictional company. Every name, number and record in this repository is synthetic.*
