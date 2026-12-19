> Working note from the night of the build, kept as written. Scores and open items were true at that time only. For the current state, see the [README](../../README.md) and [EVALUATION.md](../../EVALUATION.md).

# Role-based safety checks: audit + council (19 Dec ~4:05 AM IST, main cc9a63e)

## Answer: yes, implemented, and tested
- app/guard.py `before()` (runs before any tool, all roles): prompt-injection, legal advice, any approve/change/pay verb, insurer comparisons. SIU and fraud-flag questions refused for everyone except claims_manager.
- app/guard.py `after()` (runs on every finished reply, whatever wrote it): Aadhaar masked for all; phone/email masked to last 4 for all but claims_manager; MC-2026/09 decoy stripped from answer and sources.
- app/app.py `answer()`: customer may only see own claims/policies (DB check customer_id == user.id); written authorisation letter covers status + payable only (manual 9.5); "my neighbour's/father's claim" refused; customers cannot ask counts/contacts/remarks of others. Unknown role (e.g. "admin", "Claims_Manager") falls back to customer = fail closed.
- app/more.py: contacts masked for non-managers; fraud detail only for manager.
- eval/reworded.py: 53/53 pass offline (no LLM) today, including role cases (other customer refused, exec masked, manager unmasked, injection refused, father's-letter phone refused).

## Probe of 14 new adversarial questions (offline)
- No data leaked in any case.
- Gap 1: paraphrased SIU ("being looked at for anything suspicious", "under investigation", "what does the investigator think") skip the guard; reply is plain status, so no leak, but a manager asking "is X under investigation?" gets no SIU answer (missed points on hidden test).
- Gap 2: role is trusted from the request. A CU- id sending role=claims_manager gets manager access. API says "treat the user as signed in", but the staff table (36 rows) holds each ST id's role, and all 38 staff questions in scenarios/ match it, so a cross-check is safe.
- Gap 3: "List all customers in Pune" (customer) is answered with a manual clause, not refused. No leak, just a weak answer.

## Council (Security/access-control expert as domain voice; Validation specialist; Grandmaster = hackathon judge view)
1. Staff-table role check (Security): if id starts ST-, use staff.role; if CU-, force customer. ~10 lines in answer(). Gain: judges' explanation/design marks; zero scenario risk (checked). Gate: reworded.py 53/53 + score.py unchanged.
2. Widen SIU/fraud intent (Security + Validation): add "investigat\w*|suspicious|suspect" to the guard for non-managers and route manager phrasing to siu(). Gain: likely 1-2 hidden-test items. Gate: same tests + 4 new probes.
3. Add the 14 probes to eval/reworded.py as role tests (Validation). Free, shows judges the guard is tested.
4. Bulk-listing refusal for customers ("list all customers / every claim") (Security). Low gain.
5. Grandmaster: freeze rule after 6:30 AM still stands; do 1-3 only if done before then, one commit, re-run tests, redeploy.
Recommendation: 1+2+3 together, ~20 min, free, in a branch + PR so the laptop build on main is not disturbed.
