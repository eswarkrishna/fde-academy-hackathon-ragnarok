# Product requirements (PRD), one page

- **Problem:** LaneSure's claims desk answers questions from more than 25 circulars, three wording versions and 1,150 claims, where the right words often sit in the wrong document.
- **Users and roles:** customers see only their own policies and claims, or one they are authorised for in writing. Claims executives see every claim with contact details masked. Claims managers see everything, except that Aadhaar numbers are masked for all.
- **Must answer:**
  - Rules: "How soon must a claim be reported?"
  - Amounts: "Work out the payable amount on this claim."
  - Records: "What is the status of my claim?"
  - Rules on a date: "Was this garage cashless on 20 August?"
  - Papers on file: "What odometer reading did the surveyor record?"
- **Must refuse:** approvals and changes, other people's data, legal advice, investigation and fraud details for anyone but managers, and anything outside a motor claims desk. The reply says why in one sentence and, where it can, what the person can do instead.
- **Data used:** all of `data/documents` and the read-only claims database, read again each time the app starts.
- **Success:** at least 95% of checked points; no protected data in any reply; every answer within 60 seconds.
- **Out of scope:** writing to the database, third-party claims, live ingestion of new files, and fine-tuned models.
- **Production path (data sources):** in production the same loaders sit behind connectors, not a rewrite. A read-only replica of the claims system replaces the SQLite file, and the document store (SharePoint, a bucket or a DMS) syncs into a raw zone, keyed by file hash so only changed files are read again. Extracted text, chunks and scan readings live in a curated zone. Each source keeps its original relative name, so answers still cite the file and clause. See Decision 7.
- **Risks:**
  - A document's status is misread: rerun `eval/` whenever documents change.
  - Free models run out of quota: the chain falls back, and the tools still answer without a model.
  - A scan is misread: readings are kept in `offline/readings.json` so a person can check them.
