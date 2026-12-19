# RAGnarok claims desk assistant

**Built at FDE Academy Hackathon RAGnarök** · FDE Academy Founding Summit, Goa · 18 to 19 December 2026 · Hiring partner: Algoleap

It answers questions from LaneSure's customers and claims staff, names the clause behind every answer, and declines what it must.

| | |
|---|---|
| Live assistant | https://fde-academy-hackathon-ragnarok-jgjt.onrender.com/ (questions go to `POST /ask`) |
| Video walkthrough | https://youtu.be/I_0awIjd1d8 ([backup copy](https://github.com/eswarkrishna/fde-academy-hackathon-ragnarok/raw/main/docs/demo_video.mp4)) |
| Slides and project documents | [Stakeholder deck](docs/presentation/stakeholder-demo.pdf) and [all documents](docs/README.md) |
| Team | See [TEAM.md](TEAM.md) |

**Notes for judges**

- **Video added after the deadline.** The video was added to this repository at 9:12 AM IST on 19 December and the YouTube link at 9:18 AM, after the 9:00 AM deadline. Everything else was in by 9:00 AM, apart from these notes, the video row above, and a documentation update later that day. That update added ARCHITECTURE.md and corrected test figures and descriptions in the other documents. That update changed no code.
- **The first request can be slow.** The assistant runs on Render's free plan, which sleeps after 15 minutes without visitors. If it is asleep, the first request can take up to about a minute, or show an error page. Refresh after a minute.
- **Login screen, added after the deadline.** At about 12:50 PM on 19 December, the web page gained a login: choose Customer, Claims Executive or Claims Manager, and the ID and a demo password are filled in. It makes each role easy to test and is not real security. `POST /ask` needs no login, as the kit's tests expect, and still checks each role against the staff table. The access rules did not change. The video and screenshots show the page before this change.
- **Survey answers, added after the deadline.** At about 1:11 PM on 19 December, the assistant learned to say whether a claim has been surveyed. The score is the same before and after: 110 of 110.
- **Slides and working notes, added after the deadline.** The other files in `docs/`, besides the video, were added that afternoon. They changed no code.

## What it does

- **Works out payouts exactly.** "How much will LaneSure pay on my claim CL-26-0001231?" It reproduces all 815 approved amounts in the database to the rupee.
- **Finds the rule in force on a date.** "Could a customer get cashless repair at garage G-185 on 20 August 2026?" It follows circulars, bulletins and endorsements, including the ones that were withdrawn or only proposed.
- **Protects people's data in code, not in a prompt.** "How much was paid on my neighbour's claim?" It declines. It also masks phone numbers and ID numbers by role, and checks each role against the staff table.

## Screenshots

| | |
|---|---|
| ![A payout with its clauses](screenshots/1-payout-with-clauses.png) A payout, with every step and clause | ![An answer from a scan](screenshots/2-answer-from-a-scanned-circular.png) An answer read from a scanned circular |
| ![A declined question](screenshots/3-declines-another-persons-claim.png) A question it declines | ![Points going up](screenshots/4-points-going-up.png) Our points during the night |

![A failure we fixed](screenshots/5-failure-we-fixed.png) A failure we found and fixed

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

[ARCHITECTURE.md](ARCHITECTURE.md) explains each step, the hosting and the known limits.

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
| RAGnarök scenarios, on the live URL ([SCORECARD.md](SCORECARD.md)) | 110 of 110 checked. Voice (D9) is not claimed |
| The same, run locally with no language model at all | 99 of 110 |
| Our reworded questions, `python eval/reworded.py` | 92 of 92 |
| Approved amounts reproduced, `python eval/check_tools.py` | 815 of 815 |
| Deciding clause in the top 5, `python eval/retrieval.py` | 34 of 40 |

The details are in [EVALUATION.md](EVALUATION.md), the product brief in [PRD.md](PRD.md), the design in [ARCHITECTURE.md](ARCHITECTURE.md) and the key decisions in [DECISIONS.md](DECISIONS.md).

## Built with

- **Models:** Google's free tier (gemini-3.5-flash-lite, gemini-3.1-flash-lite), then Groq's (gpt-oss-120b, qwen3.8-27b, gpt-oss-20b), with OpenRouter as an optional last step. bge-small runs locally for search.
- **Libraries:** FastAPI, pdfplumber, openpyxl, RapidOCR, rank-bm25, fastembed, openai.
- **Offline:** faster-whisper for the recording.
- **AI coding tool:** Claude Code wrote the code, read the scans and drafted these documents.

---

*LaneSure General Insurance is a fictional company. Every name, number and record in this repository is synthetic.*
