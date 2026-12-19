> Working note from the night of the build, kept as written. Scores and open items were true at that time only. For the current state, see the [README](../../README.md) and [EVALUATION.md](../../EVALUATION.md).

# Why LaneSure needs this assistant (council notes, 18 Dec 2026)

## Evidence from the data room
- grievances table (90 rows): 76 = "amount paid is lower than the garage bill, explain the deductions"; 7 = "rejected and nobody explained the clause"; 6 = "stuck with the manager, why was it referred". So ~99% of complaints are "explain the rule behind the number".
- 13_Helpline_Call_Transcripts.md: agents answer by quoting clauses (C8 deductions, G2 NCB), refusing third parties, checking garage suspensions by date, and answering in Hinglish. That is the job being automated.
- Data room: ~100 files, 3 policy wording versions picked by start date, circular chains, weekly bulletins changing garages, FAQ/brochure that contradict the wording, scans, audio, images, drafts and another insurer's docs.
- DB: 3,000 policies, 1,150 claims, 4,454 claim items, 120 garages, 36 staff.

## Pain points (the "why")
1. Answers are slow and inconsistent: the right answer depends on which wording version, which circular is latest, which garage bulletin applies on which date. Humans get this wrong; FAQ/brochure are wrong vs wording.
2. Customers don't trust payouts: deductions (depreciation, compulsory + voluntary deductible, Nil Dep limits) are not explained -> grievances with regulatory timelines (grievance policy sets resolve-by dates).
3. Compliance/privacy risk: executives must see masked phone/ID, only managers see fraud/SIU, customers only their own data, nobody may approve. A leak or a wrong promise is a regulatory and legal problem.
4. Knowledge locked in messy formats: scans, handwriting, fax, audio, xlsx hidden sheets. Staff can't search them.
5. Cost: every "explain my deduction" call costs desk time; 1,150 claims vs 36 staff.

## Council view
- Insurance claims expert (domain voice, replaces NLP expert because this is enterprise RAG, not a Kaggle text task): the business value is "right number + clause + correct as of date". Explainability IS the product.
- Security/compliance: value is lost entirely by one leak; guard layer is a product requirement, not polish.
- NLP Architect: router + deterministic tools fits the "why": numbers from code, rules from versioned docs, LLM only words it.
- Validation specialist: success metrics should mirror the pain: deduction-explanation accuracy (Rs1), clause-citation rate, refusal precision, zero leaks, p95 latency < 60s.
- Grandmaster (hackathon judging): judges grade PRD + video on understanding the client; leading with the grievance numbers is a cheap scoring win.
- Statistician: 76/90 is from synthetic data; present it as "in the data room" not as a real-world rate.

## Implication for the build (ranked)
1. Payout calculator + deduction breakdown with clause per line (addresses 76/90 grievances).
2. Rejection/referral explainer: reason + clause + manual rule (13/90).
3. Version/date-aware doc registry (wrong-document answers are the root cause of bad info).
4. Guard layer (privacy + no approvals).
5. PRD problem line: "84% of LaneSure grievances (76 of 90) ask why the payout is lower than the bill; the desk has 36 staff for 1,150 claims and answers depend on 3 wording versions and changing circulars."
