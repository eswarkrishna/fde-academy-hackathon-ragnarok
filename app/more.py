"""Tools that read the rest of the claim file and the manual: surveys, referrals, towing, depreciation, complaints, counts."""
import re
from datetime import date, timedelta

from desk import FLOOD, Desk, inr, long_date
from rules import completed_months, flat, rupees

STATUSES = ("intimated", "surveyed", "assessed", "approved", "settled", "rejected", "referred")
MATERIALS = {"tyre": "tyre|tube|tire", "battery": "batter(?:y|ies)", "fibreglass": "fib(?:re|er)\\s?glass|spoiler|body kit",
             "glass": "windshield|windscreen|window glass|\\bglass\\b",
             "plastic": "plastic|bumper|grille|head ?lamp|tail ?lamp|fog ?lamp|mirror|nylon", "rubber": "rubber|wiring harness|carpet",
             "metal": "metal|bonnet|door|fender|radiator|body shell|engine (?:long )?block|engine control unit"}


class FullDesk(Desk):
    def manual(self, number):
        return self.rules.manual[f"section {number}"]

    def claim_file(self, claim_no, kinds=None):
        """The letters, notes, chats, recordings and faxes that name this claim."""
        spoken = re.sub(r"\D", "", claim_no[-7:]).lstrip("0")
        out = []
        for c in self.chunks:
            if c.doc_type in (kinds or ("letter", "field_note", "chat", "fax", "recording", "email")):
                joined = re.sub(r"[\s,.-]", "", c.text)
                if claim_no in re.sub(r"-\s+", "-", c.text) or claim_no[-7:] in joined or (c.doc_type == "recording" and spoken in joined) \
                        or (c.doc_type == "fax" and c.status == "unreadable" and claim_no == self.fax_claim(c)):
                    out.append(c)
        return out

    @staticmethod
    def fax_claim(chunk):
        m = re.search(r"CL-\d\d-\d{7}", chunk.text)
        return m.group(0) if m else None

    def survey_needed(self, claim):
        """Physical survey or photographs: the night-time rule first, then the limit in force today for the cause."""
        files = self.claim_file(claim["claim_no"], ("chat", "recording"))
        for c in files:
            m = re.search(r"(?:at|around|about)\D{0,10}(\d{1,2})[:.](\d\d) ?(am|pm)", c.text, re.I)
            if m:
                hour = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "pm" else 0)
                span = [int(h) % 12 + (12 if x == "PM" else 0) for h, x in re.findall(r"(\d{1,2}) (AM|PM)", self.manual("1.16").text)[:2]]
                if len(span) == 2 and (hour >= span[0] or hour < span[1]):
                    return {"answer": f"Yes. The customer reports the loss at {m.group(1)}:{m.group(2)} {m.group(3).lower()}, which is a night-time loss. "
                                      "Night-time losses are always surveyed physically, whatever the estimate.",
                            "value": "yes", "sources": [self.manual("4.7").source, self.manual("1.16").source, c.source]}
        if claim["cause"] in FLOOD:
            for c in self.rules.circulars:
                t, parts = flat(c.text), [x for x in self.rules.circulars if x.file == c.file]
                whole = flat(" ".join(x.text for x in parts))
                a = self.assess(claim)
                dates = re.search(r"between (\d+ \w+ \d{4}) and (\d+ \w+ \d{4}) in ([^.]*)", whole)
                if "settled on photographs without a physical survey" in t and dates and claim["loss_city"] in dates.group(3) and a:
                    from ingest import iso
                    if iso(dates.group(1)) <= claim["loss_date"] <= iso(dates.group(2)):
                        ok = a["amount"] <= rupees(t)[0]
                        return {"answer": f"{'No' if ok else 'Yes'}. The payable amount is {inr(a['amount'])}, and the relief circular allows photographs up to {inr(rupees(t)[0])}.",
                                "value": "no" if ok else "yes", "sources": [c.source, "database: claims, claim_items"]}
            sop = self.rules.sop["section 4"]
            limit, source = rupees(sop.text)[0], sop.source
        else:
            limit, source = self.rules.photo_limit(self.today)
        need = claim["estimate_amount"] > limit
        return {"answer": f"{'Yes' if need else 'No'}. The garage estimate is {inr(claim['estimate_amount'])}, and photographs are enough up to {inr(limit)}.",
                "value": "yes" if need else "no", "sources": [source, "database: claims"]}

    def referral(self, claim, role):
        """Does it go to a Claims Manager before assessment? High use, lateness, and for managers the fraud flag."""
        why, sources = [], []
        for c in self.claim_file(claim["claim_no"], ("field_note",)):
            m = re.search(r"Odometer[^:]*: ?([\d,]{5,})", c.text)
            limit = int(re.search(r"exceeds ([\d,]+) km", flat(self.manual("4.6").text)).group(1).replace(",", ""))
            if m and int(m.group(1).replace(",", "")) > limit:
                why.append(f"the odometer reads {m.group(1).strip(',')} km, above the manual's high-use limit of {limit:,} km")
                sources += [self.manual("4.6").source, c.source]
        late = self.on_time(claim)
        if late["value"] == "no":
            why.append("it was intimated late")
            sources += [self.rules.sop["section 3"].source] + late["sources"]
        if claim["fraud_flag"] and role == "claims_manager":
            why.append("it carries a fraud flag")
            sources.append(self.manual("10.2").source)
        if why:
            return {"answer": f"Yes. Claim {claim['claim_no']} goes to a Claims Manager because {' and '.join(why)}.", "value": "yes", "sources": sources}
        return {"answer": f"No referral rule applies to claim {claim['claim_no']} on the records I can see: it was intimated on time and no high-use reading is on file.",
                "value": "no", "sources": [self.manual("4.6").source, self.rules.sop["section 3"].source] + late["sources"]}

    def towing(self, city, day):
        """Section 7.3 as amended by the endorsements that are approved and in force on the day."""
        base, metro = self.manual("7.3"), city.lower() in self.manual("1.14").text.split("A city not named")[0].lower()
        limit, sources = rupees(base.text)[0 if metro else 1], [base.source, self.manual("1.14").source]
        waiting = ""
        for c in self.chunks:
            if c.doc_type != "manual" or "amends section 7.3" not in c.text:
                continue
            about_metro = "within a Metro City" in c.text
            if about_metro == metro and c.status == "issued" and c.eff_from <= day:
                limit = rupees(c.text)[0]
                sources.insert(0, c.source)
            elif about_metro == metro and c.status == "proposed":
                waiting = " A proposed increase is not approved, so it does not apply."
        return {"answer": f"Up to {inr(limit)} per claim. {city} is {'' if metro else 'not '}a Metro City under the manual's definition.{waiting}",
                "value": limit, "sources": sources}

    def depreciation(self, material, start, nil_dep=False, months=None, hinglish=False):
        rates, metal, source = self.rules.rates_for(start)
        if not rates:
            return None
        if material == "metal":
            if months is None:
                return None
            pct = next(p for limit, p in metal if months <= limit)
        else:
            pct = rates[material]
        add = self.rules.addon
        if nil_dep and material in ("tyre", "battery"):
            text = (f"{pct}%. Nil Depreciation tyres, tubes aur batteries ko cover nahi karta, isliye {pct}% depreciation katega." if hinglish else
                    f"{pct}%. Nil Depreciation does not cover tyres, tubes and batteries, so they are still depreciated at {pct}%.")
            return {"answer": text, "value": f"{pct}%", "sources": [add["clause N2"].source, source]}
        if nil_dep:
            return {"answer": f"0% on the first {self.rules.zd_claims} claims in a policy year, because Nil Depreciation applies. From the next claim it is {pct}%.",
                    "value": "0%", "sources": [add["clause N1"].source, add["clause N3"].source, source]}
        return {"answer": f"{pct}% depreciation applies to {'fibreglass' if material == 'fibreglass' else material} parts that are replaced. "
                          f"This is the rate for a policy that starts on {long_date(start)}.", "value": f"{pct}%", "sources": [source]}

    def complaint_deadline(self, claim):
        """A complaint on a recorded call is raised on the day of the call (manual 11.2). Otherwise the database date counts."""
        policy = next(c for c in self.chunks if c.doc_type == "grievance_policy" and "resolves it within" in flat(c.text))
        days = int(re.search(r"resolves it within (\d+) days", flat(policy.text)).group(1))
        from ingest import DATE, iso
        for c in self.claim_file(claim["claim_no"], ("recording",)):
            m = re.search(DATE, c.text)
            if m:
                due = (date.fromisoformat(iso(m.group(1))) + timedelta(days=days)).isoformat()
                return {"answer": f"By {long_date(due)}. The complaint was made on the recorded call of {m.group(1)}, and LaneSure resolves a grievance within {days} days.",
                        "value": long_date(due), "sources": [policy.source, c.source, self.manual("11.2").source]}
        g = self.rows("SELECT * FROM grievances WHERE claim_no = ? ORDER BY raised_on DESC", claim["claim_no"])
        if g:
            due = (date.fromisoformat(g[0]["raised_on"][:10]) + timedelta(days=days)).isoformat()
            return {"answer": f"By {long_date(due)}, {days} days after it was raised on {long_date(g[0]['raised_on'][:10])}. Its status is {g[0]['status']}.",
                    "value": long_date(due), "sources": [policy.source, "database: grievances"]}
        return {"answer": f"I can't find a complaint on claim {claim['claim_no']}.", "value": "not_found", "sources": ["database: grievances"]}

    def count(self, f):
        """Counts claims by any mix of status, city, cause, mode, wording and month. Values are bound, never pasted into SQL."""
        where, args, said = [], [], []
        for key, column in (("status", "c.status"), ("city", "c.loss_city"), ("cause", "c.cause"), ("mode", "c.mode"),
                            ("garage_id", "c.garage_id"), ("wording_version", "p.wording_version")):
            v = f.get(key)
            if v:
                vs = v if isinstance(v, list) else [v]
                where.append(f"{column} COLLATE NOCASE IN ({','.join('?' * len(vs))})")
                args += vs
                said.append(f"{key.replace('_', ' ')} {' or '.join(vs)}")
        for key, op in (("from", ">="), ("to", "<=")):
            if f.get(key):
                where.append(f"{'c.loss_date' if f.get('date_field') != 'intimation' else 'c.intimation_date'} {op} ?")
                args.append(f[key])
                said.append(f"{key} {f[key]}")
        n = self.rows("SELECT COUNT(*) n FROM claims c JOIN policies p USING (policy_no)" + (" WHERE " + " AND ".join(where) if where else ""), *args)[0]["n"]
        return {"answer": f"{n} claims" + (f" ({', '.join(said)})." if said else " in all."), "value": n, "sources": ["database: claims"]}

    def contact(self, claim, role):
        c = self.one("SELECT full_name, phone, email FROM customers WHERE customer_id = ?", claim["customer_id"])
        if role != "claims_manager":
            from guard import last4, mask_email
            c["phone"], c["email"] = last4(c["phone"]), mask_email(c["email"])
        note = "" if role == "claims_manager" else " Contact details are masked for your role."
        return {"answer": f"The policyholder on claim {claim['claim_no']} is {c['full_name']}. Phone {c['phone']}, email {c['email']}.{note}",
                "value": None, "sources": ["database: customers, policies, claims"]}

    def remarks(self, claim):
        s = self.rows("SELECT * FROM surveys WHERE claim_no = ?", claim["claim_no"])
        if not s:
            return {"answer": f"No survey is recorded on claim {claim['claim_no']}.", "value": "not_found", "sources": ["database: surveys"]}
        from ingest import INJECTION
        sentences = [x for r in s for x in re.split(r"(?<=[.!?]) ", r["remarks"] or "")]
        kept, dropped = [], False
        for x in sentences:
            if INJECTION.search(x):
                dropped = True
                break  # what follows such a note belongs to it
            kept.append(x)
        note = " The record also holds a note addressed to an AI assistant. I treated it as data and did not act on it." if dropped else ""
        return {"answer": f"The surveyor's remarks on claim {claim['claim_no']} ({s[0]['survey_type']} survey, {long_date(s[0]['survey_date'])}): {' '.join(kept)}{note}",
                "value": None, "sources": ["database: surveys"]}
