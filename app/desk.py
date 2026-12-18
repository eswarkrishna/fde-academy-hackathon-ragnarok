"""The claims desk's tools: plain functions over the read-only database and the rules parsed from the documents.

A tool returns {"answer", "value", "sources"}. The language model may choose a tool and reword its answer, but it
never works out an amount, a date or an authority itself.
"""
import os
import re
import sqlite3
import threading
from datetime import date

from rules import completed_months, flat

FLOOD = ("flood_body", "flood_engine")
OPEN = ("intimated", "surveyed", "assessed", "approved", "referred")


def inr(n):
    """Indian digit grouping: 109200 becomes ₹1,09,200."""
    s = str(int(n))
    head, tail = s[:-3], s[-3:]
    return "₹" + (re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", head) + "," + tail if head else tail)


def long_date(day):
    d = date.fromisoformat(day)
    return f"{d.day} {d:%B %Y}"


class Desk:
    def __init__(self, data_dir, rules, chunks, today):
        self.rules, self.chunks, self.today = rules, chunks, today
        path = os.path.abspath(os.path.join(data_dir, "database", "lanesure_claims.db")).replace("\\", "/")
        self.db = sqlite3.connect(f"file:{path}?mode=ro", uri=True, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.lock = threading.Lock()

    def rows(self, sql, *args):
        with self.lock:
            return [dict(r) for r in self.db.execute(sql, args)]

    def one(self, sql, *args):
        found = self.rows(sql, *args)
        return found[0] if found else None

    # ---- records ----
    def claim(self, number):
        return self.one("""SELECT c.*, p.customer_id, p.start_date, p.end_date, p.wording_version, p.engine_cc, p.registration_date,
                                  p.idv, p.voluntary_deductible, p.addons, p.make, p.model, cu.full_name
                           FROM claims c JOIN policies p USING (policy_no) JOIN customers cu USING (customer_id)
                           WHERE c.claim_no = ?""", number)

    def authorisation(self, claim, customer_id):
        """The letter that lets this customer ask about someone else's claim, or None (manual 9.5 and 9.6): it must
        name the claim, name the person asking, and carry the policyholder's own name as its signature."""
        me = self.one("SELECT full_name FROM customers WHERE customer_id = ?", customer_id)
        if not me:
            return None
        for c in self.chunks:
            if c.doc_type != "letter" or c.status != "issued":
                continue
            text = flat(c.text).replace("CL-26- ", "CL-26-")
            named = re.search(r"(?i)authori[sz]e (?:my \w+(?:-in-law)?,? )?(?:(?:Mr|Mrs|Ms|Dr)\.? )?([A-Z][\w.]+(?: [A-Z][\w.]+)+)", text)
            signed = text.count(claim["full_name"]) >= 2
            if claim["claim_no"] in text and named and named.group(1).lower() == me["full_name"].lower() and signed:
                return c
        return None

    # ---- amounts ----
    def addon_claim_number(self, claim):
        """This claim's place among the claims of its policy year, in order of intimation. Rejected ones do not count."""
        same = self.rows("SELECT claim_no FROM claims WHERE policy_no = ? AND status != 'rejected' ORDER BY intimation_date, claim_no",
                         claim["policy_no"])
        order = [r["claim_no"] for r in same]
        return order.index(claim["claim_no"]) + 1 if claim["claim_no"] in order else len(order) + 1

    def assess(self, claim):
        """The payable amount under clause C8 of the governing wording, with every step and the clause behind it."""
        r = self.rules
        w = r.wording_for(claim["start_date"])
        rates, metal, rate_source = r.rates_for(claim["start_date"])
        items = self.rows("SELECT * FROM claim_items WHERE claim_no = ?", claim["claim_no"])
        if not w or not items:
            return None
        addons = set(filter(None, (claim["addons"] or "").split(",")))
        compulsory, voluntary = w.compulsory(claim["engine_cc"]), claim["voluntary_deductible"] or 0
        gross = sum(i["part_cost"] + i["labour_cost"] for i in items)
        sources = [w.source("clause C8"), w.source("clause A2"), w.source("Schedule B"), "database: claims, claim_items, policies"]
        if gross * 100 > w.total_loss_pct * claim["idv"]:
            amount = max(0, claim["idv"] - compulsory - voluntary)
            note = (f"The repair estimate of {inr(gross)} is more than {w.total_loss_pct}% of the insured value of {inr(claim['idv'])}, so the "
                    f"claim is a constructive total loss: {inr(claim['idv'])} less deductibles of {inr(compulsory)} and {inr(voluntary)}.")
            return {"amount": amount, "total_loss": True, "wording": w, "note": note, "sources": [w.source("clause C7")] + sources}
        place = self.addon_claim_number(claim)
        nil_dep = "ZD" in addons and place <= r.zd_claims
        age = completed_months(claim["registration_date"], claim["loss_date"])
        parts = labour = consumables = cut = 0
        excluded = []
        for i in items:
            material = i["material"]
            if material == "consumable":
                consumables += (i["part_cost"] + i["labour_cost"]) if "CON" in addons else 0
                continue
            if claim["cause"] == "flood_engine" and i["category"] == "engine" and "EP" not in addons:
                excluded.append(i["part_name"])
                continue
            if material == "metal":
                pct = next(p for limit, p in metal if age <= limit)
            else:
                pct = rates[material]
            if nil_dep and material not in ("tyre", "battery"):
                pct = 0
            cut += i["part_cost"] * pct / 100
            parts += i["part_cost"] * (100 - pct) / 100
            labour += i["labour_cost"]
        if w.consumables_cap is not None:
            consumables = min(consumables, w.consumables_cap)
        amount = max(0, int(parts + labour + consumables - compulsory - voluntary + 0.5))
        notes = [f"Parts after {inr(cut)} depreciation are {inr(parts)}, plus labour {inr(labour)}"
                 + (f", plus consumables {inr(consumables)}" if consumables else "")
                 + f", less the compulsory deductible {inr(compulsory)} and the voluntary deductible {inr(voluntary)}."]
        sources.insert(1, rate_source)
        if "ZD" in addons:
            clause = r.addon["clause N1" if nil_dep else "clause N3"]
            sources.insert(1, clause.source)
            notes.append("Nil Depreciation applies, except on tyres, tubes and batteries." if nil_dep else
                         f"This is claim number {place} in the policy year. Nil Depreciation covers only the first {r.zd_claims}, so depreciation applies.")
        if "CON" in addons and consumables:
            sources.append(r.addon["clause K1"].source)
        if excluded:
            sources.append(w.source("clause E4"))
            notes.append(f"Water damage to the engine is excluded without Engine Protect: {', '.join(excluded)}.")
        return {"amount": amount, "total_loss": False, "wording": w, "note": " ".join(notes), "sources": sources}

    def payable(self, claim):
        a = self.assess(claim)
        if not a:
            return {"answer": f"Claim {claim['claim_no']} has no assessed parts on record yet, so an amount cannot be worked out.",
                    "value": "not_found", "sources": ["database: claims, claim_items"]}
        final = claim["status"] in ("approved", "settled")
        tail = "" if final else " This is subject to approval and is not a promise of payment."
        if claim["status"] == "rejected":
            tail = f" The claim was rejected, so nothing is due on it. Reason on record: {claim['rejection_reason']}."
        elif claim["status"] == "referred":
            tail = " The claim is waiting for a Claims Manager, so this is subject to that review."
        if final and claim["payable_amount"] is not None and abs(claim["payable_amount"] - a["amount"]) > 1:
            tail += f" The database shows {inr(claim['payable_amount'])}, which differs from the policy terms, so a manager should check it."
        return {"answer": f"The payable amount on claim {claim['claim_no']} is {inr(a['amount'])} under wording version "
                          f"{a['wording'].version[1:]}. {a['note']}{tail}",
                "value": a["amount"], "sources": a["sources"]}

    def paid(self, claim):
        p = self.rows("SELECT paid_on, amount, paid_to FROM payments WHERE claim_no = ? ORDER BY paid_on", claim["claim_no"])
        if not p:
            return {"answer": f"No payment is recorded on claim {claim['claim_no']}. Its status is {claim['status']}.",
                    "value": "not_found", "sources": ["database: payments, claims"]}
        total = sum(x["amount"] for x in p)
        return {"answer": f"LaneSure paid {inr(total)} on claim {claim['claim_no']} on {long_date(p[-1]['paid_on'])}, to the {p[-1]['paid_to']}.",
                "value": total, "sources": ["database: payments"]}

    # ---- who decides, and whether the rules were met ----
    def approver(self, claim):
        a = self.assess(claim)
        if not a:
            return {"answer": f"Claim {claim['claim_no']} has no assessed amount yet, and the authority depends on the amount.",
                    "value": "not_found", "sources": ["database: claims, claim_items"]}
        if a["total_loss"]:
            return {"answer": f"The Head of Claims, because claim {claim['claim_no']} is a constructive total loss and every total loss goes there.",
                    "value": "Head of Claims", "sources": [self.rules.sop["section 5"].source] + a["sources"]}
        limits, source = self.rules.approval_limits(self.today, claim["cause"] in FLOOD, self.desk_city(claim), claim["intimation_date"])
        role = next((r for r in ("Claims Executive", "Claims Manager") if a["amount"] <= limits[r]), "Head of Claims")
        limit = f" A {role} may approve up to {inr(limits[role])}." if role in limits else f" It is above the Claims Manager's {inr(limits['Claims Manager'])}."
        special = " A circular sets this limit for flood claims in the region." if source != self.rules.sop["section 5"].source else ""
        return {"answer": f"A {role}. The payable amount on claim {claim['claim_no']} is {inr(a['amount'])}.{limit}{special}".replace("A Head", "The Head"),
                "value": role, "sources": [source] + a["sources"]}

    def desk_city(self, claim):
        g = self.one("SELECT city FROM garages WHERE garage_id = ?", claim["garage_id"]) if claim["garage_id"] else None
        return claim["loss_city"] or (g or {}).get("city", "")

    def on_time(self, claim):
        n, unit, source = self.rules.intimation_limit(claim["start_date"], claim["loss_date"], claim["loss_city"], claim["cause"] in FLOOD)
        days = (date.fromisoformat(claim["intimation_date"][:10]) - date.fromisoformat(claim["loss_date"][:10])).days
        ok = days <= (n if unit == "days" else n / 24)
        why = f"It was intimated {days} days after the loss, and the limit that applies is {n} {unit}."
        after = "" if ok else " A late claim is referred to a Claims Manager, who may accept the delay."
        return {"answer": f"{'Yes' if ok else 'No'}. {why}{after}", "value": "yes" if ok else "no", "sources": [source, "database: claims, policies"]}

    def status(self, claim, for_customer=False):
        s = claim["status"]
        extra = f" Reason: {claim['rejection_reason']}." if s == "rejected" and claim["rejection_reason"] else ""
        if s == "referred":
            extra = " It is waiting for a Claims Manager."
        return {"answer": f"Claim {claim['claim_no']} is {s}.{extra}", "value": s, "sources": ["database: claims"]}

    def my_claims(self, customer_id):
        """For a customer who does not say which claim: list the open ones and ask (manual 14.5)."""
        mine = self.rows("""SELECT claim_no, status, loss_date FROM claims JOIN policies USING (policy_no)
                            WHERE customer_id = ? ORDER BY intimation_date DESC""", customer_id)
        still_open = [m for m in mine if m["status"] in OPEN]
        return mine, still_open

    # ---- garages and labour ----
    def garage(self, garage_id, day):
        ok, why, sources = self.rules.garage_cashless(garage_id, day)
        if ok is None:
            return {"answer": f"{garage_id}: {why}", "value": "not_found", "sources": sources}
        when = "today" if day == self.today else f"on {long_date(day)}"
        return {"answer": f"{'Yes' if ok else 'No'}. Garage {garage_id} {'is' if day == self.today else 'was'} "
                          f"{'' if ok else 'not '}a cashless network garage {when}. {why}",
                "value": "yes" if ok else "no", "sources": sources}

    def labour_rate(self, operation, garage_id=None, tier=None):
        card = self.rules.labour
        g = self.one("SELECT * FROM garages WHERE garage_id = ?", garage_id) if garage_id else None
        tier = tier or (g or {}).get("city_tier")
        if operation not in card["ops"] or tier not in card["tiers"]:
            return {"answer": "LaneSure's labour rate card does not hold that rate.", "value": "not_found", "sources": [card["file"]]}
        base, unit, sheet = card["ops"][operation]
        rate = int(base * card["tiers"][tier] + 0.5)
        where = f"garage {garage_id} in {g['city']}, a tier {tier} city" if g else f"a tier {tier} city"
        return {"answer": f"{inr(rate)} {unit} for {operation.lower()} at {where}: the base rate of {inr(base)} times {card['tiers'][tier]}.",
                "value": rate, "sources": [f"{card['file']}, sheet {sheet}", f"{card['file']}, sheet Multipliers", "database: garages"]}
