"""Turns the documents into numbers and dates that code can use.

No rate, limit or date is typed in here. Each one is parsed from the clause that sets it, and travels with that
clause's source, so a changed data room changes the answers and every amount can name its clause.
"""
import os
import re
from dataclasses import dataclass
from datetime import date

from ingest import DATE, iso

WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "ten": 10}


def flat(text):
    return re.sub(r"\s+", " ", text)


def rupees(text):
    """Every rupee amount in a text. OCR can read the rupee sign as another character, so Rs and ? are accepted too."""
    return [int(x.replace(",", "")) for x in re.findall(r"(?:₹|Rs\.?|INR|\?)\s?(\d[\d,]*\d|\d)", text)]


@dataclass
class Rule:
    value: object
    source: str


class Wording:
    """One version of the policy wording, read from its clauses."""

    def __init__(self, version, chunks):
        self.version = version
        self.clauses = {c.locator: c for c in chunks}
        self.eff_from, self.eff_to = chunks[0].eff_from, chunks[0].eff_to
        a = self.clauses["Schedule A"]
        self.rates, self.metal = parse_rates(a.text)
        self.schedule_source = a.source
        b = flat(self.clauses["Schedule B"].text)
        self.deductible_steps = [(int(cc.replace(",", "")), "above" in kind.lower(), int(amt.replace(",", "")))
                                 for kind, cc, amt in re.findall(r"(Up to and including|Above) ([\d,]+) cc ₹([\d,]+)", b)]
        self.total_loss_pct = int(re.search(r"exceeds (\d+)% of the IDV", flat(self.clauses["clause C7"].text)).group(1))
        cap = rupees(self.clauses["clause C4A"].text) if "clause C4A" in self.clauses else []
        self.consumables_cap = cap[0] if cap else None
        m = re.search(r"within (\d+) (hours|days) of the loss", flat(self.clauses["clause F1"].text))
        self.intimation = (int(m.group(1)), m.group(2))

    def source(self, clause):
        return self.clauses[clause].source

    def compulsory(self, cc):
        for limit, above, amount in self.deductible_steps:
            if (cc > limit) if above else (cc <= limit):
                return amount
        raise ValueError("no compulsory deductible for this engine size")


def parse_rates(text):
    """({material: percent}, [(up to month, percent)]) from a Schedule A, in either layout the documents use."""
    rates, metal = {}, []
    for line in text.splitlines():
        m = re.search(r"(\d+)\s*%|\bNil\b", line)
        if not m:
            continue
        pct, low = int(m.group(1) or 0), line.lower()
        unit = lambda n, u: int(n) * (12 if u.startswith("year") else 1)
        if "rubber" in low or "plastic" in low:
            rates["plastic"] = rates["rubber"] = pct
        elif "tyre" in low:
            rates["tyre"] = rates["battery"] = pct
        elif "fibreglass" in low:
            rates["fibreglass"] = pct
        elif "glass" in low:
            rates["glass"] = pct
        elif x := re.search(r"not exceeding (\d+) (months?|years?)", low):
            metal.append((unit(*x.groups()), pct))
        elif x := re.search(r"(\d+) (?:months?|years?)? ?to (\d+) (years?)", low):
            metal.append((unit(x.group(2), x.group(3)), pct))
        elif re.search(r"(exceeding|above) \d+ years", low):
            metal.append((10 ** 6, pct))
    return rates, sorted(metal)


class Rules:
    def __init__(self, chunks, data_dir):
        self.chunks = chunks
        live = [c for c in chunks if c.status == "issued"]
        groups = {}
        for c in live:
            if c.doc_type == "wording":
                groups.setdefault(c.version, []).append(c)
        self.wordings = sorted((Wording(v, cs) for v, cs in groups.items()), key=lambda w: w.eff_from)
        self.addon = {c.locator: c for c in live if c.doc_type == "addon"}
        self.zd_claims = self._zd_limit()
        self.sop = {c.locator: c for c in live if c.doc_type == "sop"}
        self.manual = {c.locator: c for c in chunks if c.doc_type == "manual"}
        self.circulars = [c for c in live if c.doc_type == "circular"]
        self.addendum = self._addendum(live)
        self.garage_events, self.register, self.register_day, self.register_file = self._garages(live, data_dir)
        self.labour = self._labour(data_dir)

    # ---- policy wording ----
    def wording_for(self, start):
        for w in self.wordings:
            if w.eff_from <= start and (not w.eff_to or start <= w.eff_to):
                return w
        return None

    def rates_for(self, start):
        """(rates, metal steps, source) for a policy start date; an approved addendum can replace Schedule A."""
        if self.addendum and start >= self.addendum["from"]:
            return self.addendum["rates"], self.addendum["metal"], self.addendum["source"]
        w = self.wording_for(start)
        return (w.rates, w.metal, w.schedule_source) if w else (None, None, None)

    def _zd_limit(self):
        c = self.addon.get("clause N3")
        m = re.search(r"first (\w+) own-damage claims", flat(c.text)) if c else None
        return (WORDS.get(m.group(1)) or int(m.group(1))) if m else 0

    def _addendum(self, live):
        cs = [c for c in live if c.doc_type == "rate_addendum"]
        text = "\n".join(c.text for c in cs)
        m = re.search(r"start on or after " + DATE, flat(text))
        rates, metal = parse_rates(text)
        if not (m and rates):
            return None
        table = next((c for c in cs if "%" in c.text), cs[0])
        return {"from": iso(m.group(1)), "rates": rates, "metal": metal, "source": table.source}

    # ---- approval, survey and intimation: the SOP or wording, as varied by circulars in force ----
    def approval_limits(self, day, flood=False, city="", intimated=""):
        """({role: limit}, source) for an approval made on a day."""
        sop = self.sop["section 5"]
        money = rupees(sop.text)
        limits, source = {"Claims Executive": money[0], "Claims Manager": money[1]}, sop.source
        for number, parts in self._by_circular():
            text = flat(" ".join(p.text for p in parts))
            if "Claims Executive approves a payable amount up to" not in text or parts[0].eff_from > day:
                continue
            window = re.search(r"intimated on or after " + DATE + r" and before " + DATE, text)
            if not flood or city not in text or not window:
                continue
            if not iso(window.group(1)) <= intimated < iso(window.group(2)):
                continue
            deciding = next(p for p in parts if "Claims Executive approves" in flat(p.text))
            money = rupees(deciding.text)
            limits = {"Claims Executive": money[0], "Claims Manager": max(money)}
            source = deciding.source
        return limits, source

    def photo_limit(self, day):
        """(amount, source): the estimate up to which a collision claim may be assessed on photographs on a day."""
        sop = self.sop["section 4"]
        best = (rupees(sop.text)[0], sop.source)
        for c in sorted(self.circulars, key=lambda c: c.eff_from):
            t = flat(c.text)
            m = re.search(r"[Ww]ith effect from " + DATE + r".*collision claim may be assessed on photographs.* up to", t)
            if m and iso(m.group(1)) <= day and (not c.eff_to or day <= c.eff_to):
                best = (rupees(t)[0], c.source)
        return best

    def intimation_limit(self, start, loss_day, city, flood):
        """(number, unit, source): clause F1 of the governing wording, unless a relief circular names the city and dates."""
        for number, parts in self._by_circular():
            text = flat(" ".join(p.text for p in parts))
            period = re.search(r"between " + DATE + r" and " + DATE + r" in ([^.]*)", text)
            days = re.search(r"intimated within (\d+) days of the loss is treated as intimated on time", text)
            if flood and period and days and city in period.group(3) and iso(period.group(1)) <= loss_day <= iso(period.group(2)):
                deciding = next(p for p in parts if "intimated within" in flat(p.text))
                return int(days.group(1)), "days", deciding.source
        w = self.wording_for(start)
        return (*w.intimation, w.source("clause F1"))

    def _by_circular(self):
        groups = {}
        for c in self.circulars:
            groups.setdefault(c.version or c.file, []).append(c)
        return sorted(groups.items(), key=lambda g: g[1][0].eff_from)

    # ---- garages ----
    def _garages(self, live, data_dir):
        import glob
        import openpyxl
        register, day, file = {}, "", ""
        for path in glob.glob(os.path.join(data_dir, "documents", "*Network_Garages*.xlsx")):
            ws = openpyxl.load_workbook(path, read_only=True).worksheets[0]
            file = os.path.basename(path)
            for row in ws.iter_rows(values_only=True):
                if row[0] and re.fullmatch(r"G-\d+", str(row[0])):
                    register[row[0]] = {"name": row[1], "city": row[2], "cashless": str(row[3]).strip().lower() == "yes"}
                elif m := re.search(r"as of " + DATE, str(row[0])):
                    day = iso(m.group(1))
        events = []
        for c in sorted((c for c in live if c.doc_type == "bulletin"), key=lambda c: c.eff_from):
            t = c.text
            fix = re.search(r"Correction.*garage (G-\d+).* from " + DATE + r", not " + DATE, t)
            if fix:
                for e in events:
                    if e["garage"] == fix.group(1) and e["day"] == iso(fix.group(3)):
                        e.update(day=iso(fix.group(2)), source=c.source)
                continue
            m = re.search(r"From " + DATE + r", garage (G-\d+) .*?(suspended from|back in|joined|rejoined|removed from)", t)
            if m:
                events.append({"garage": m.group(2), "day": iso(m.group(1)), "cashless": m.group(3) in ("back in", "joined", "rejoined"),
                               "text": t, "source": c.source})
        return events, register, day, file

    def garage_cashless(self, garage, day):
        """(True/False/None, reason, [sources]) on a day: the register, as changed by the bulletins up to that day."""
        mine = sorted((e for e in self.garage_events if e["garage"] == garage), key=lambda e: e["day"])
        past = [e for e in mine if e["day"] <= day]
        listed = self.register.get(garage)
        register_source = f"{self.register_file}, sheet Network"
        if past and (day < self.register_day or past[-1]["day"] > self.register_day or not listed):
            return past[-1]["cashless"], past[-1]["text"], [past[-1]["source"]]
        if day < self.register_day and mine:  # before its first recorded change, the garage was in the opposite state
            return not mine[0]["cashless"], "No change is recorded up to that day. Next change: " + mine[0]["text"], [mine[0]["source"]]
        if listed:
            extra = [past[-1]["source"]] if past else []
            return listed["cashless"], f"{listed['name']} is listed as cashless: {'Yes' if listed['cashless'] else 'No'}.", [register_source] + extra
        return None, "This garage is not in the network register.", [register_source]

    # ---- labour rates ----
    def _labour(self, data_dir):
        """{operation: (base, unit)}, {tier: multiplier}: the spreadsheet's formulas are worked out from its own cells."""
        import glob
        import openpyxl
        ops, tiers, file = {}, {}, ""
        for path in sorted(glob.glob(os.path.join(data_dir, "documents", "*Labour_Rate_Card*.xlsx"))):
            file = os.path.basename(path)
            for ws in openpyxl.load_workbook(path).worksheets:
                rows = list(ws.iter_rows(values_only=True))
                if "supersed" in (ws.title + str(rows[-1][0])).lower():
                    continue
                for r in rows[1:]:
                    if m := re.fullmatch(r"Tier (\d)", str(r[0])):
                        tiers[int(m.group(1))] = float(r[1])
                    elif len(r) > 2 and isinstance(r[2], (int, float)):
                        ops[str(r[0])] = (r[2], r[1], ws.title)
        return {"ops": ops, "tiers": tiers, "file": file}


def completed_months(start, end):
    a, b = date.fromisoformat(start), date.fromisoformat(end)
    return (b.year - a.year) * 12 + b.month - a.month - (b.day < a.day)
