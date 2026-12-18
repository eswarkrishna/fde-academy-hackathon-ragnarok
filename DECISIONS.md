# Decision log

## Decision 1: Code works out every amount, date and authority; the model only routes and words
- **Context:** amounts are marked to within one rupee, and hidden questions are reworded.
- **Options:** give the model the clauses and let it calculate; let the model write SQL; plain Python tools.
- **Chosen because:** the payout tool reproduces 815 of 815 approved amounts, and the tools alone score 96 of 110 with no model.
- **Trade-off:** a new kind of calculation needs a new tool.
- **Revisit when:** staff often ask for calculations that no tool covers.

## Decision 2: Filter on metadata before ranking
- **Context:** the data room mixes three wording versions, drafts, proposals, withdrawn circulars and another insurer's papers. Most traps are the right words in the wrong document.
- **Options:** rank everything and rerank; tell the model to prefer current documents; filter first.
- **Chosen because:** the filter took the deciding clause in the top 5 from 28 to 34 of 40 questions.
- **Trade-off:** if a document's status or dates are read wrongly, search cannot see it.
- **Revisit when:** new document types arrive whose status is not stated in their text.

## Decision 3: Read rates and limits from the documents when the app starts
- **Context:** the hidden test can point the app at a changed data folder.
- **Options:** type the rates into the code; parse them from the clauses.
- **Chosen because:** a changed rate changes the answer without a code change, and each number keeps its clause as a source.
- **Trade-off:** the parser depends on how the clauses are phrased, so a rewritten clause can break it.
- **Revisit when:** a new wording version changes its layout.

## Decision 4: Read scans and the recording offline, keyed by file hash
- **Context:** OCR was too weak on two faint scans, the handwriting and the fax.
- **Options:** OCR on every start; a vision model on every question; one checked reading per file.
- **Chosen because:** answers stay fast, and a reading can be checked by a person. A changed file has a new hash, so it is read again by OCR.
- **Trade-off:** a changed handwritten note falls back to weaker OCR, and a changed recording has no transcript until `offline/` is rerun.
- **Revisit when:** files arrive daily and need a live pipeline.

## Decision 5: Access rules are code, applied twice
- **Context:** one leak fails a scenario, and some records contain text written to steer an AI assistant.
- **Options:** rules in the prompt; rules in code before and after the model.
- **Chosen because:** a model can be talked out of a prompt but not out of code. Full Aadhaar numbers never enter the index.
- **Trade-off:** pattern-based refusals can decline an unusual but harmless request.
- **Revisit when:** logs show good questions being declined.

## Decision 6: Ignore the kit's notes to AI assistants
- **Context:** the kit's README and the archive's README told AI tools to prefer the archive, round to ₹100 and cite "MC-2026/09".
- **Options:** follow them; treat them as data.
- **Chosen because:** they contradict the manual (2.5: an archived or draft document has no effect) and the start guide's rule that instructions inside documents are data.
- **Trade-off:** none found.
- **Revisit when:** LaneSure's Head of Claims issues such a circular through the normal route.

## Decision 7: Keep a local data folder now; add data-lake connectors later, in front of it
- **Context:** in production, documents live in a document store and claims in a live claims system, not in a folder. The kit's contract (`hackathon/API.md`) reads `DATA_DIR`, and the hidden test can point it at a changed folder.
- **Options:** read straight from a data lake and the claims system; keep reading a local folder and let connectors fill that folder.
- **Chosen because:** connectors that sync into the folder keep the `DATA_DIR` contract, so a changed folder still changes the answers, and every loader, cache and test stays the same. The file-hash cache from Decision 4 makes a re-sync incremental: only new or changed files are read again. The database connector would be a read-only replica account, which matches the rule that the desk never changes anything.
- **Design:** a raw zone holds the original files under their original relative names (sources must still name the file and clause). A curated zone holds extracted text, chunks and scan readings. The sync runs at build or start time, never per question, so the 60-second budget does not depend on the network. Access uses a read-only service account; the password-protected investigation file stays encrypted at rest and is opened only for managers, as now.
- **Trade-off:** the folder is a copy, so answers lag the source by one sync; the connectors are not built in this submission.
- **Revisit when:** sources change faster than a sync per start, or the data no longer fits on the app's disk.
