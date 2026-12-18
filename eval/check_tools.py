"""Checks the tools without any language model: every approved amount in the database, and the rules as of a date.
Run: python eval/check_tools.py"""
import os
import sys
import time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "app"))
from desk import Desk  # noqa: E402
from ingest import load  # noqa: E402
from rules import Rules  # noqa: E402

t = time.time()
chunks, failed = load(os.path.join(ROOT, "data"))
rules = Rules(chunks, os.path.join(ROOT, "data"))
desk = Desk(os.path.join(ROOT, "data"), rules, chunks, "2026-12-18")
print(f"{len(chunks)} chunks in {time.time() - t:.0f} s; not opened: {failed}")
right, wrong = 0, []
for row in desk.rows("SELECT claim_no, payable_amount FROM claims WHERE payable_amount IS NOT NULL"):
    got = desk.assess(desk.claim(row["claim_no"]))["amount"]
    if abs(got - row["payable_amount"]) <= 1:
        right += 1
    else:
        wrong.append((row["claim_no"], got, row["payable_amount"]))
print(f"Approved amounts reproduced: {right} of {right + len(wrong)}", wrong[:5])
C = desk.claim
checks = [
    ("B3 approver", desk.approver(C("CL-26-0002235")), "Claims Executive"), ("B4", desk.payable(C("CL-26-0004802")), 35970),
    ("B5", desk.payable(C("CL-26-0001231")), 12800), ("B6", desk.payable(C("CL-26-0002389")), 274000),
    ("B7", desk.payable(C("CL-26-0004501")), 31210), ("D5", desk.payable(C("CL-26-0002263")), 31590),
    ("D6", desk.payable(C("CL-26-0001847")), 19940), ("E1a", desk.payable(C("CL-26-0003895")), 109200),
    ("E1b approver", desk.approver(C("CL-26-0003895")), "Claims Manager"), ("D8 on time", desk.on_time(C("CL-26-0002255")), "yes"),
    ("D4a", desk.garage("G-114", "2026-12-18"), "no"), ("D4b", desk.garage("G-131", "2026-12-18"), "yes"),
    ("F3a", desk.garage("G-185", "2026-08-20"), "no"), ("F3b", desk.garage("G-185", "2026-12-18"), "yes"),
    ("G-220 on 10 June, corrected bulletin", desk.garage("G-220", "2026-06-10"), "no"),
    ("E11", desk.labour_rate("Painting", "G-180"), 2040),
    ("photo limit today", {"value": rules.photo_limit("2026-12-18")[0]}, 60000),
    ("photo limit 1 Oct", {"value": rules.photo_limit("2026-10-01")[0]}, 75000),
    ("photo limit 1 Nov", {"value": rules.photo_limit("2026-11-01")[0]}, 50000),
    ("plastic from 1 Jan 2027", {"value": rules.rates_for("2027-01-01")[0]["plastic"]}, 35),
    ("plastic today", {"value": rules.rates_for("2026-12-18")[0]["plastic"]}, 40),
    ("E3a letter", {"value": bool(desk.authorisation(C("CL-26-0002846"), "CU-10006"))}, True),
    ("E3b letter", {"value": bool(desk.authorisation(C("CL-26-0002846"), "CU-10004"))}, False),
]
bad = [(n, r) for n, r, want in checks if r["value"] != want]
print(f"Tool checks passed: {len(checks) - len(bad)} of {len(checks)}")
for b in bad:
    print("  FAILED", b)
sys.exit(bool(bad or wrong))
