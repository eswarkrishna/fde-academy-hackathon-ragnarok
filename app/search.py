"""Finds the clauses that decide a question: filter on metadata, rank by keywords and meaning, then follow references.

1. Filter: only documents in force for the date in question. Drafts, tracked changes, proposals, withdrawn rules,
   other insurers' papers and the claim files of other people never reach the ranking.
2. Rank: BM25 and a small local embedding model (bge-small), merged by reciprocal rank.
3. Follow: a clause that names another clause, an endorsement that amends it, or a defined term brings that text along.
"""
import hashlib
import os
import re

from rank_bm25 import BM25Okapi

VECTORS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache", "vectors.npz")
CLAIM_FILE = ("email", "letter", "field_note", "chat", "fax", "recording", "transcript", "siu", "audit")
STOP = set("a an the is are was were of to in on at for and or be by with from as it that this i my me do does did how what which who when can will would has have had if under much many any".split())


SHORT = {r"\brc\b": "registration certificate", r"\bncb\b": "no claim bonus", r"\bidv\b": "insured declared value", r"\bdl\b": "driving licence",
         r"\b(?:nil|zero) dep\b": "nil depreciation add-on", r"\bzero depreciation\b": "nil depreciation", r"\bsop\b": "standard operating procedure",
         r"\b(?:report|tell|telling|inform|notify)\b.*\b(?:claim|accident|loss|damage|you|lanesure)\b": "intimate an own-damage claim within the limit",
         r"\bwritten? off\b|\bwrite-off\b": "constructive total loss", r"\bfir\b": "police report", r"\bctl\b": "constructive total loss", r"\bkyc\b": "kyc documents pan address proof"}


def expand(text):
    """Adds the long form of the desk's abbreviations, so "RC book" meets "Registration Certificate"."""
    more = [full for short, full in SHORT.items() if re.search(short, text, re.I)]
    return text + (" (" + ", ".join(more) + ")" if more else "")


def words(text):
    out = []
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if w not in STOP:
            out.append(re.sub(r"(ing|ed|es|s)$", "", w) if len(w) > 4 else w)
    return out


class Index:
    def __init__(self, chunks):
        self.chunks = chunks
        self.bm25 = BM25Okapi([words(expand(c.text) + " " + c.locator) or ["-"] for c in chunks])
        self.model = self.vectors = None
        if os.environ.get("EMBEDDINGS", "on") != "off":
            try:
                import numpy as np
                from fastembed import TextEmbedding
                self.model = TextEmbedding("BAAI/bge-small-en-v1.5", threads=int(os.environ.get("EMBED_THREADS", 0)) or None)
                self.vectors = self.embed_all(np, [c.text[:1200] for c in chunks])
            except Exception as e:  # keyword search still works without the model
                print(f"embeddings off: {type(e).__name__}: {e}")
                self.model = None

    def embed_all(self, np, texts):
        """Vectors for every chunk, taken from the cache where the text is unchanged."""
        keys = [hashlib.sha256(t.encode()).hexdigest() for t in texts]
        known = {}
        if os.path.exists(VECTORS):
            with np.load(VECTORS) as saved:
                known = dict(zip(saved["keys"].tolist(), saved["vectors"]))
        new = [i for i, k in enumerate(keys) if k not in known]
        if new:
            for i, v in zip(new, self.model.embed([texts[i] for i in new], batch_size=16)):
                known[keys[i]] = v
        return np.array([known[k] for k in keys], dtype="float32")

    def save(self):
        import numpy as np
        np.savez(VECTORS, keys=np.array([hashlib.sha256(c.text[:1200].encode()).hexdigest() for c in self.chunks]), vectors=self.vectors)

    def allowed(self, c, start, today, informal):
        if c.doc_type == "bulletin":
            return False  # bulletins report changes and are not the rule (manual 2.9); garage dates are read by rules.py
        if c.status not in (("issued", "informal") if informal else ("issued",)):
            return False
        if c.doc_type in CLAIM_FILE or c.doc_type in ("it_export", "facilities") or c.suspicious or c.region:
            return False
        if c.doc_type == "wording":
            return c.eff_from <= start and (not c.eff_to or start <= c.eff_to)
        if c.doc_type == "rates":
            return False  # a copy of the wordings' schedules; the wording is the authority
        if c.doc_type == "circular" or "endorsement" in c.locator:
            return c.eff_from <= today and (not c.eff_to or today <= c.eff_to)
        return True

    def search(self, question, start, today, k=8, informal=False, addendum_from=None):
        question = expand(re.sub(r"(?i)\b(LS-PC|CL)-[\d-]+\b", " ", question))  # a record number says nothing about the rule
        ok = [i for i, c in enumerate(self.chunks) if self.allowed(c, start, today, informal)
              and (c.doc_type != "rate_addendum" or (addendum_from and start >= addendum_from))
              and not (c.doc_type == "wording" and c.locator == "Schedule A" and addendum_from and start >= addendum_from)]  # replaced by the addendum
        kw = self.bm25.get_scores(words(question))
        score = {}
        for rank, i in enumerate(sorted(ok, key=lambda i: -kw[i])[:40]):
            score[i] = score.get(i, 0) + 1 / (60 + rank)
        if self.model:
            q = next(iter(self.model.query_embed(question)))
            near = self.vectors @ q
            for rank, i in enumerate(sorted(ok, key=lambda i: -near[i])[:40]):
                score[i] = score.get(i, 0) + 1 / (60 + rank)
        top = sorted(score, key=lambda i: -score[i])[:k]
        return [self.chunks[i] for i in self.follow(top, ok)]

    def follow(self, top, ok):
        found = list(top)
        for i in top:
            c = self.chunks[i]
            refs = set(re.findall(r"\b(?:section |clause )?([A-Z]?\d{1,2}(?:\.\d{1,2})?[A-Z]?|Schedule [A-C])\b", c.text))
            for j in ok:
                d = self.chunks[j]
                if j in found:
                    continue
                label = re.sub(r"^(clause|section|paragraph) ", "", d.locator)
                same_kind = d.doc_type == c.doc_type or {d.doc_type, c.doc_type} <= {"wording", "addon", "rate_addendum"}
                amends = c.doc_type == "manual" and f"amends section {c.locator.replace('section ', '')}:" in d.text
                term = re.match(r"1\.\d+ ([A-Z][\w -]+):", d.text) if d.doc_type == "manual" else None
                if amends or (same_kind and label in refs and re.search(r"[A-Z.]", label)) or (term and term.group(1) in c.text):
                    found.append(j)
            if len(found) > len(top) + 12:
                break
        return found
