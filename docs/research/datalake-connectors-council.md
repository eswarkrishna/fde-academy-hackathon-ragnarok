> Working note from the night of the build, kept as written. Scores and open items were true at that time only. For the current state, see the [README](../../README.md) and [EVALUATION.md](../../EVALUATION.md).

# Council: move data sources to a data lake + connectors? (4:15 AM IST 19 Dec, main d4f0527)

## Verdict
Possible technically, but NOT as a migration before 9 AM. The official contract (hackathon/API.md) says the app reads a local
folder via DATA_DIR holding documents/ and database/, and DECISIONS.md D3 notes the hidden test can point the app at a CHANGED
data folder. If the app read from a lake, judges' swapped folder would be ignored -> hidden-test score can collapse.
Safe form: an additive, off-by-default "source adapter" (DATA_URI=gs://... or s3://...) that syncs to a local cache, then
the existing loaders run unchanged. DATA_DIR always wins.

## Voices (domain role: Data-platform / integration architect replaces NLP expert, since the ask is data plumbing, not language)
- Grandmaster (hackathon strategy): points come from 45 scenarios + hidden reworded questions + retrieval-design grade. A lake earns
  0 scorer points; it can only help the design narrative. Spend remaining hours on freeze + video + Render env (E7 +3).
- Validation specialist: gate = score.py 110/110 and 64/64 reworded unchanged with DATA_URI unset AND with DATA_DIR pointed at a
  copied, edited folder. Any change that touches ingest.load() path handling must pass both.
- Data-platform architect: production design = connectors per source system: claims DB (SQLAlchemy URL, read-only replica),
  DMS/SharePoint/GCS bucket for documents (list + hash-diff sync), with the existing file-hash sidecar cache (D4) making re-sync
  incremental. Keep "lake" = raw zone (originals) + curated zone (extracted text, chunks, sidecars).
- ML/DL expert: retrieval quality is unaffected by where bytes live; risk is only in path/relpath keys (sources must still name the
  file, e.g. "...v4.pdf, clause F1"). Lake keys must map back to the same relative names or scorer source checks fail.
- Speed engineer: GCS sync of 11 MB on Render cold start ~2-5 s, adds a network failure point inside the 60 s budget and to cold start.
  If added, sync at build time / startup only, never per request.
- Security (role-safety): cloud creds become a new secret on Render; SIU password-protected PDF would sit in a bucket. Needs IAM,
  read-only service account. Another secret to manage tonight (Groq key already leaked once).
- Strategy lessons: own pipeline, freeze rule after 6:30 AM; don't add moving parts in the last hours.

## Ideas ranked
1. Write the lake + connector design into DECISIONS.md (Decision N) and PRD "production path" section. Cost ~15 min, no code risk.
   Gain: retrieval-design / explanation grade. RECOMMENDED.
2. Optional thin adapter app/sources.py: if DATA_URI set and DATA_DIR unset, download to /tmp/data then DATA_DIR=/tmp/data. ~45 min
   + tests. Gain: demo-able connector. Risk: medium (new secret, cold start). Only if done before 6:30 AM freeze and gate passes.
3. Full migration (app reads lake directly): REJECTED, breaks DATA_DIR contract and hidden test.
