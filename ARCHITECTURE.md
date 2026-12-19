# Architecture

A question passes a guard, goes to exact Python tools or to a search over the clauses in force, and passes a guard again on the way out. The language model only routes unclear questions and words answers about documents. It never works out an amount, a date or who may see what.

The reasons behind these choices are in [DECISIONS.md](DECISIONS.md), and the measurements are in [EVALUATION.md](EVALUATION.md).

## One question, step by step

```mermaid
flowchart TD
    Q["POST /ask<br/>question, user, conversation"] --> ROLE["Check the role<br/>against the staff table"]
    ROLE --> G1["Guard before<br/>actions, legal advice, injected orders,<br/>investigations, other people's data"]
    G1 -- "not allowed" --> NO["Declined, with a reason"]
    G1 -- "allowed" --> R{"Router"}
    R -- "clear wording: code decides" --> T
    R -- "unclear: a free model picks" --> T
    R -- "unclear: a free model picks" --> S
    T["Tools<br/>payout, approver, deadlines, garages,<br/>labour, towing, counts, claim facts"]
    S["Search<br/>filter, rank, follow references"]
    DB[("Claims database<br/>opened read-only")] --> T
    RULES["Rates, limits and dates<br/>parsed from the clauses"] --> T
    CH[("Clauses with version,<br/>dates, status, region")] --> S
    CH --> RULES
    S --> M["A free model words the answer<br/>from numbered extracts"]
    T --> G2["Guard after<br/>masks contact and ID numbers, cleans sources"]
    M --> G2
    NO --> G2
    G2 --> A["answer, value, sources, refused"]
```

1. **Role.** The role sent with the question is never trusted above what the staff table allows. An ID that is not in that table is treated as a customer.
2. **Guard before.** Requests to approve, change or pay, legal advice, attempts to override the rules, and investigation details for anyone but a manager are declined by code. A customer can ask only about their own claims and policies, or a claim they are authorised for in writing.
3. **Router.** Code routes clear wordings. A model is asked only when the wording is unclear, and it must choose from a fixed list of 19 intents. If no model answers, the code's best guess stands.
4. **Tool or search.** A tool returns the amount, date or fact together with the clause behind it. Everything else goes to search.
5. **Wording.** For document questions, the model sees at most 11 numbered extracts, each marked with its authority. It can cite only those. If it cites none, the reply is "not found".
6. **Guard after.** Aadhaar numbers are masked for everyone, and phone numbers and emails for everyone but managers, whatever wrote the text.

A question uses at most two successful model replies: one to route and one to word. In the 53 shipped questions, 43 need none.

## How documents become clauses

```mermaid
flowchart LR
    F["Documents folder"] --> K{"Read before,<br/>same content?"}
    K -- "yes" --> C["Clauses"]
    K -- "no" --> X["Reader for each file type"]
    H["Checked readings of scans,<br/>handwriting and audio"] --> X
    X --> C
    C --> TAG["Add type, version, dates,<br/>status, region"]
    TAG --> P["Parse rates, limits<br/>and dates"]
    TAG --> I["Keyword index and<br/>meaning vectors"]
```

| Kind of file | How it is read |
|---|---|
| Text PDF, Word, spreadsheet, CSV, Markdown | Directly, split at clause, section, row or item |
| Scan, handwriting, fax, chat image, recording | From a reading made once, offline, and stored under the file's SHA-256 hash in `app/sidecars` |
| A scan or image with no stored reading | By OCR when the app starts. The scanner's hidden text layer is not trusted |
| Damaged PDF | Whatever text survives is recovered from the raw file |
| Locked SIU file | With `SIU_PDF_PASSWORD`. Without it, a manager is told that the file is locked |

- **A changed file is read again** at the next start, because its hash no longer matches. A changed recording is the exception: it has no transcript until `offline/` is rerun.
- **Text aimed at AI tools is data.** Clauses that contain such text are flagged and kept out of search.

## Search

1. **Filter.** Only clauses in force for the policy's start date and the day in question stay. Drafts, proposals, withdrawn rules, regional memos, other insurers' papers and papers on someone's claim are removed first.
2. **Rank.** BM25 keywords and a small local model (bge-small) each rank what is left, and the two lists are merged.
3. **Follow.** Clauses that a result refers to, endorsements that amend it and terms it uses are added.

On 40 of our own questions, the filter lifted the deciding clause into the top five from 28 to 34.

## Models

`LLM_CHAIN` lists the models in order. All are on free tiers.

| Order | Provider | Models |
|---|---|---|
| First | Google | gemini-3.5-flash-lite, gemini-3.1-flash-lite |
| Then | Groq | gpt-oss-120b, qwen3.8-27b, gpt-oss-20b |
| Optional | OpenRouter | gemma-4-31b-it, used only if its key is set |

A model that hits a rate limit rests for as long as its provider asks, and the next one is tried. Each call has 12 seconds at most, with a total of 20 seconds for routing and 30 for wording. With no model at all, the tools still score 99 of 110.

## Hosting

- **One container on Render's free plan.** A push to `main` deploys it. The documents are read and embedded while the container is built, so a start needs only the saved result.
- **It sleeps after 15 minutes without visitors.** The next request then waits up to about a minute.
- **Keys and the SIU password** are settings on the host, or in `app/.env` on a laptop. Neither is in the repository.
- **`GET /health`** shows the number of clauses and whether each model is ready, resting or has no key. It never shows a key.

## Where each part lives

| Part | File |
|---|---|
| Routing, conversation memory, the endpoints | `app/app.py` |
| Role check, refusals, masking | `app/guard.py` |
| Reading files into clauses | `app/ingest.py`, `offline/` |
| Rates, limits and dates from clauses | `app/rules.py` |
| Tools | `app/desk.py`, `app/more.py` |
| Search | `app/search.py` |
| Model chain | `app/llm.py` |
| Web page | `app/page.html` |
| Build step and hosting | `app/warm.py`, `Dockerfile`, `render.yaml` |

## Known limits

- **The login is for the demo only.** The page fills in an ID and a shared demo password, and `POST /ask` accepts questions without a login. The staff table stops a customer ID from acting as staff, but anyone who knows a staff ID can send it. A real deployment needs proper sign-in.
- **Memory is per process.** Conversations and saved replies are lost when the app restarts, and would not be shared between two copies of it.
- **A misread status hides a document.** The filter runs before ranking, so a wrong date or status cannot be recovered by search.
- **Tables inside images rank poorly** in search: 0 of 2 in the top five. Depreciation rates do not depend on it, because a tool reads them directly.
- **Access patterns are fixed wordings.** An unusual phrasing can slip past a refusal or trigger one wrongly. The ownership check on a named claim or policy does not depend on them.
