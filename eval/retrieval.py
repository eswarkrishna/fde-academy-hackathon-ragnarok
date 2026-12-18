"""Measures search on its own, before any model: is the deciding clause in the top 1, the top 5, and in what the model is shown?
Run: python eval/retrieval.py"""
import json
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "app"))
from ingest import load  # noqa: E402
from search import Index  # noqa: E402

chunks, _ = load(os.path.join(ROOT, "data"))
tests = [json.loads(line) for line in open(os.path.join(ROOT, "eval", "retrieval.jsonl"), encoding="utf-8")]
index = Index(chunks)


def run(label, verbose=False):
    one = five = shown = 0
    kinds = {}
    for t in tests:
        found = index.search(t["question"], t["policy_start"], "2026-12-18", addendum_from="2027-01-01")
        hits = [i for i, c in enumerate(found, 1) if t["file"] in c.file and c.locator.endswith(t["clause"])]
        rank = hits[0] if hits else None
        one, five, shown = one + (rank == 1), five + bool(rank and rank <= 5), shown + bool(rank)
        kind = next(c.kind for c in chunks if t["file"] in c.file)
        k = kinds.setdefault(kind, [0, 0, 0])
        k[0], k[1], k[2] = k[0] + (rank == 1), k[1] + bool(rank and rank <= 5), k[2] + 1
        if verbose and not (rank and rank <= 5):
            print(f"   rank {rank}: {t['question']} -> {t['file']} {t['clause']}; first was {found[0].source}")
    n = len(tests)
    print(f"{label:<44} recall@1 {one}/{n}  recall@5 {five}/{n}  shown to the model {shown}/{n}")
    if verbose:
        for kind, (a, b, total) in kinds.items():
            print(f"   {kind:<12} recall@1 {a}/{total}  recall@5 {b}/{total}")


model, filtered = index.model, index.allowed
index.model, index.allowed = None, lambda *a: True
run("keywords only, no metadata filter")
index.allowed = filtered
run("keywords with the metadata filter")
index.model = model
if model:
    index.allowed = lambda *a: True
    run("keywords and meaning, no metadata filter")
    index.allowed = filtered
    run("keywords and meaning with the metadata filter", verbose=True)

# Papers on one claim's file are found by claim number, not by ranking, so they are checked as a lookup.
from more import FullDesk  # noqa: E402
from rules import Rules  # noqa: E402

rules = Rules(chunks, os.path.join(ROOT, "data"))
desk = FullDesk(os.path.join(ROOT, "data"), rules, chunks, "2026-12-18")
papers = [("CL-26-0003158", "recording", "audio"), ("CL-26-0002811", "field_note", "handwritten photo"), ("CL-26-0001886", "chat", "screenshot"),
          ("CL-26-0002846", "letter", "scanned letter"), ("CL-26-0001255", "fax", "fax, correctly marked unreadable")]
for claim, kind, label in papers:
    print(f"   claim file: {label:<34} {'found' if desk.claim_file(claim, (kind,)) else 'MISSING'}")
