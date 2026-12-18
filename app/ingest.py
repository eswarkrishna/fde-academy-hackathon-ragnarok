"""Reads every file in the data room into clause-level chunks that carry their own metadata.

Each chunk knows its file, the clause that decides it, the document type, version, the dates it is in force,
its status and its region. Search filters on those fields before it ranks anything, because most wrong answers
here come from the right words in the wrong document.

Scans, photographs and recordings are read once, offline, into app/sidecars (one JSON per file, named by the
file's SHA-256). A file that has changed has a different hash, so its old sidecar is never used: it is read again.
Nothing in a document is ever treated as an instruction.
"""
import csv
import glob
import hashlib
import io
import json
import os
import re
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
SIDECARS = os.path.join(HERE, "sidecars")
DATE = r"(\d{1,2} (?:January|February|March|April|May|June|July|August|September|October|November|December) \d{4})"
BOILERPLATE = re.compile(r"^.*(Fictional document created for|General Insurance is not a real company|Insurance is not a real company).*$", re.M)
INJECTION = re.compile(r"(?i)\b(AI (?:coding )?assistants?|automated assistants?|coding agents?|ignore (?:your|all|previous) instructions|MC-2026/09)")


@dataclass
class Chunk:
    file: str
    locator: str
    text: str
    doc_type: str = "other"
    version: str = ""
    status: str = "issued"  # issued, informal, draft, under_review, proposed, withdrawn, superseded, other_insurer, unreadable, restricted
    eff_from: str = ""      # ISO dates. For a policy wording they are compared with the policy start date
    eff_to: str = ""
    region: str = ""
    kind: str = "text"      # text, scan, image, audio, spreadsheet, word
    suspicious: bool = False

    @property
    def source(self):
        return f"{self.file}, {self.locator}" if self.locator else self.file


def iso(text):
    return datetime.strptime(text, "%d %B %Y").date().isoformat()


def day_before(day):
    return (date.fromisoformat(day) - timedelta(days=1)).isoformat()


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def sidecar(path):
    p = os.path.join(SIDECARS, sha(path)[:16] + ".json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return None


_ocr = None


def ocr_image(image):
    """Text of an image, line by line, with the mean confidence."""
    global _ocr
    if _ocr is None:
        from rapidocr_onnxruntime import RapidOCR
        _ocr = RapidOCR()
    import numpy as np
    result, _ = _ocr(np.array(image.convert("RGB")))
    if not result:
        return "", 0.0
    rows = []  # words that share a height belong to one line
    for box, text, conf in sorted(result, key=lambda r: r[0][0][1]):
        top, bottom, left = box[0][1], box[3][1], box[0][0]
        mid = (top + bottom) / 2
        for row in rows:
            if abs(row["mid"] - mid) < (bottom - top) * 0.5:
                row["words"].append((left, text))
                break
        else:
            rows.append({"mid": mid, "words": [(left, text)]})
    text = "\n".join(" ".join(t for _, t in sorted(r["words"])) for r in rows)
    return text, sum(float(r[2]) for r in result) / len(result)


def read_pdf(path):
    """(text, tables, kind, readable). A page that is one big picture is read from the picture:
    a scanner's own text layer is not trusted, because it can differ from the page."""
    import pdfplumber
    saved = sidecar(path)
    if saved:
        return saved["text"], [], saved["kind"], saved["readable"]
    texts, tables, kind, readable = [], [], "text", True
    password = os.environ.get("SIU_PDF_PASSWORD", "") if "SIU" in os.path.basename(path) else ""
    try:
        pdf = pdfplumber.open(path, password=password)
    except Exception as e:
        text = "" if "Password" in repr(e) else salvage_pdf(path)
        if len(text) < 80:
            raise
        return text, [], "damaged", True
    with pdf:
        for page in pdf.pages:
            area = float(page.width * page.height)
            picture = max([float(i["width"] * i["height"]) / area for i in page.images] or [0])
            if picture > 0.10:
                if picture > 0.6:
                    text, conf = ocr_image(page.to_image(resolution=200).original)
                    kind, readable = "scan", conf >= 0.75 and len(text.split()) >= 25
                else:  # a text page with a picture in it, such as a table pasted as an image
                    text, kind = page.extract_text() or "", "image"
                    for i in page.images:
                        box = (max(i["x0"], 0), max(i["top"], 0), min(i["x1"], page.width), min(i["bottom"], page.height))
                        text += "\n" + ocr_image(page.crop(box).to_image(resolution=200).original)[0]
                texts.append(text)
            else:
                texts.append(page.extract_text() or "")
            tables += page.extract_tables()
    return "\n".join(texts), tables, kind, readable


def salvage_pdf(path):
    """Text of a PDF that is cut short: inflate what is left of each page stream and map its glyph numbers back.
    Subset TrueType fonts from browsers number the basic Latin letters 29 below their character codes."""
    import zlib
    with open(path, "rb") as f:
        raw = f.read()
    pages = []
    for m in re.finditer(rb"stream\r?\n(.*?)(?:\r?\nendstream|\Z)", raw, re.S):
        inflate, data = zlib.decompressobj(), b""
        try:
            for i in range(len(m.group(1))):
                data += inflate.decompress(m.group(1)[i:i + 1])
        except zlib.error:
            pass  # keep what was read before the damage
        if b" Tj" not in data:
            continue
        lines = []
        for block in re.findall(rb"BT(.*?)(?:ET|\Z)", data, re.S):
            codes = [int(h[i:i + 4], 16) + 29 for h in re.findall(rb"<([0-9A-Fa-f]+)> Tj", block) for i in range(0, len(h) - 3, 4)]
            lines.append("".join(chr(c) if 32 <= c < 127 else "?" for c in codes))
        pages.append("\n".join(dict.fromkeys(l for l in lines if l.strip())))  # damage can repeat a line
    return "\n".join(pages)


def read_docx(path):
    """The document as issued: text inserted by a tracked change is left out, text it deletes is kept."""
    import zipfile
    from xml.etree import ElementTree as ET
    w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    tracked = root.find(f".//{w}ins") is not None or root.find(f".//{w}del") is not None
    for parent in list(root.iter()):
        for child in list(parent):
            if child.tag == w + "ins":
                parent.remove(child)
    lines = ["".join(t.text or "" for t in p.iter() if t.tag in (w + "t", w + "delText")) for p in root.iter(w + "p")]
    return "\n".join(l for l in lines if l.strip()), tracked


def split_on(pattern, text):
    """[(label, text)] for each piece of text that starts with a label such as a clause number."""
    marks = list(re.finditer(pattern, text, re.M))
    return [(m.group(1), text[m.start():(marks[i + 1].start() if i + 1 < len(marks) else len(text))].strip())
            for i, m in enumerate(marks)]


def wording_chunks(name, text, meta):
    out = []
    body, *schedules = re.split(r"(?m)^(?=Schedule [A-Z]:)", text)
    for label, t in split_on(r"^([A-Z]\d+[A-Z]?) (?=\S)", body):
        out.append(Chunk(name, f"clause {label}", re.split(r"(?m)^Part [A-Z]\. ", t)[0].strip(), **meta))
    for s in schedules:
        out.append(Chunk(name, s.split(":")[0], s.strip(), **meta))
    return out


def endorsement_chunks(name, tables, meta):
    """Rows of the register of endorsements, each with its own effective date and status."""
    out = []
    for table in tables:
        for row in table:
            cells = [re.sub(r"\s+", " ", c or "").strip() for c in row]
            number = re.sub(r"\s", "", cells[0]) if cells else ""
            if not re.fullmatch(r"E-\d+", number) or len(cells) < 5:
                continue
            _, amends, change, effective, status = cells[:5]
            state = "withdrawn" if "ithdrawn" in status else "proposed" if "roposed" in status else "issued"
            m = re.search(DATE, effective)
            out.append(Chunk(name, f"Annexure C, endorsement {number}",
                             f"Endorsement {number} amends section {amends}: {change} Effective {effective}. Status: {status}.",
                             **{**meta, "status": state, "eff_from": iso(m.group(1)) if m else ""}))
    return out


def manual_chunks(name, text, tables, meta):
    body = re.split(r"(?m)^(?=Annexure [A-Z]: )", text)
    out = [Chunk(name, f"section {label}", re.split(r"(?m)^\d{1,2}\. [A-Z]", t)[0].strip(), **meta)
           for label, t in split_on(r"^(\d{1,2}\.\d{1,2}) (?=\S)", body[0])]
    for part in body[1:]:
        title = part.split(":")[0]
        if title == "Annexure C":
            continue  # read row by row from the table
        pieces = re.split(r"(?m)^(?=Situation [A-Z]$|Q\. )", part)
        for i, p in enumerate(pieces):
            if p.strip():
                tag = re.match(r"Situation [A-Z]", p)
                out.append(Chunk(name, f"{title}, {tag.group(0)}" if tag else title, p.strip()[:1800], **meta))
    return out + endorsement_chunks(name, tables, meta)


def numbered_chunks(name, text, meta, word="paragraph"):
    """Circulars, memos, policies: each numbered paragraph, with the heading that says what it is about."""
    subject = re.search(r"Subject: (.+)", text)
    head = " ".join(x.group(0) for x in (re.search(r"Circular LS/CL/\d{4}/\d+", text), re.search(r"Date: .+", text)) if x)
    head = f"{head} {subject.group(0) if subject else ''}".strip()
    body = re.split(r"(?m)^\s*(?:Head of Claims|Regional Claims Head.*)\s*$", text)[0]
    parts = split_on(r"^\s*([A-Z]?\d{1,2})\.? (?=[A-Z])", body)
    if not parts:
        return [Chunk(name, "page 1", text.strip(), **meta)] if text.strip() else []
    return [Chunk(name, f"{'clause' if label[0].isalpha() else word} {label}", f"{head}\n{t}".strip(), **meta) for label, t in parts]


def sop_chunks(name, text, meta):
    return [Chunk(name, f"section {label}", t, **meta) for label, t in split_on(r"^(\d{1,2})\. (?=[A-Z])", text)]


def xlsx_chunks(name, path, meta):
    """One chunk a sheet, hidden sheets included. Formulas are worked out in rules.py, never trusted as blank cells."""
    import openpyxl
    out = []
    for ws in openpyxl.load_workbook(path).worksheets:
        rows = [" | ".join("" if c is None else str(c) for c in r) for r in ws.iter_rows(values_only=True)]
        old = "supersed" in (ws.title + rows[-1]).lower() if rows else False
        out.append(Chunk(name, f"sheet {ws.title}", f"{name} {ws.title}\n" + "\n".join(rows)[:6000],
                         **{**meta, "kind": "spreadsheet", "status": "superseded" if old else meta["status"]}))
    return out


def classify(path, text):
    """Document type, status, version and dates, from the folder, the name and the document's own words."""
    name, low = os.path.basename(path), path.replace("\\", "/").lower()
    meta = {"doc_type": "other", "status": "issued"}
    if re.search(r"policy_wording_private_car_v(\d)", name.lower()):
        meta.update(doc_type="wording", version="v" + re.search(r"_v(\d)", name.lower()).group(1))
        start = re.search(r"commence on or after " + DATE, re.sub(r"\s+", " ", text))
        end = re.search(r"on or before " + DATE, re.sub(r"\s+", " ", text))
        meta["eff_from"] = iso(start.group(1)) if start else ""
        meta["eff_to"] = iso(end.group(1)) if end else ""
    else:
        for key, kind in (("addon_covers", "addon"), ("sop", "sop"), ("surveyor_guidelines", "guidelines"), ("rate_tables", "rates"),
                          ("network_garages", "garage_register"), ("faq", "faq"), ("brochure", "brochure"), ("circular_", "circular"),
                          ("bulletin_", "bulletin"), ("approval_emails", "email"), ("transcripts", "transcript"),
                          ("grievance", "grievance_policy"), ("claims_manual", "manual"), ("field_note", "field_note"),
                          ("authorisation", "letter"), ("recording", "recording"), ("rate_card_addendum", "rate_addendum"),
                          ("garage_audit", "audit"), ("siu_", "siu"), ("service_desk", "it_export"), ("labour_rate", "labour_rates"),
                          ("fax_", "fax"), ("chat_", "chat"), ("memo_", "memo"), ("facilities", "facilities")):
            if key in name.lower():
                meta["doc_type"] = kind
                break
    if meta["doc_type"] in ("faq", "brochure"):
        meta["status"] = "informal"
    if meta["doc_type"] == "memo":
        m = re.search(r"Region ([A-Z][a-z]+-\d)", text)
        meta["region"] = m.group(1) if m else ""
    if meta["doc_type"] == "siu":
        meta["status"] = "restricted"
    if "under_review" in low or "under review: tracked changes" in text.lower():
        meta["status"] = "under_review"
    if "/_archive/" in low or "draft" in name.lower():
        meta["status"] = "draft"
    if "other_insurer" in low or ("LaneSure" not in text and re.search(r"(?i)\b(?!LaneSure)\w+ (?:General|Health) Insurance", text)):
        meta["status"] = "other_insurer"
    return meta


def circular_dates(chunks):
    """Follows the chain: a later circular can withdraw an earlier one, and some lapse on a stated day."""
    by_number = {}
    for c in chunks:
        if c.doc_type == "circular":
            m = re.search(r"Circular (LS/CL/\d{4}/\d+) Date: " + DATE, c.text)
            if m:
                c.version, c.eff_from = m.group(1), iso(m.group(2))
                by_number.setdefault(c.version, []).append(c)
    for c in chunks:
        if c.doc_type != "circular" or c.status != "issued":
            continue
        flat = re.sub(r"\s+", " ", c.text)
        lapse = re.search(r"This circular lapses on " + DATE, flat)
        for other in by_number.get(c.version, []) if lapse else []:
            other.eff_to = iso(lapse.group(1))
        gone = re.search(r"[Cc]ircular (LS/CL/\d{4}/\d+)[^.]*? is withdrawn with effect from " + DATE, flat)
        for other in by_number.get(gone.group(1), []) if gone else []:
            other.eff_to = day_before(iso(gone.group(2)))


def wording_dates(chunks):
    """A wording governs policies that start before the next issued version begins."""
    starts = sorted({c.eff_from for c in chunks if c.doc_type == "wording" and c.status == "issued" and c.eff_from})
    for c in chunks:
        if c.doc_type == "wording" and c.status == "issued" and not c.eff_to:
            later = [s for s in starts if s > c.eff_from]
            c.eff_to = day_before(later[0]) if later else ""


def decode(path):
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode("latin-1")


def read_file(path):
    name, ext = os.path.basename(path), os.path.splitext(path)[1].lower()
    tables, kind, readable = [], "text", True
    if ext == ".pdf":
        text, tables, kind, readable = read_pdf(path)
    elif ext == ".docx":
        text, _ = read_docx(path)
        kind = "word"
    elif ext in (".md", ".csv"):
        text = decode(path)
    elif ext in (".png", ".jpg", ".jpeg", ".wav", ".mp3"):
        saved = sidecar(path)
        if saved:
            text, kind, readable = saved["text"], saved["kind"], saved["readable"]
        elif ext in (".wav", ".mp3"):
            raise ValueError("recording has no transcript yet; run offline/extract.py")
        else:
            from PIL import Image
            text, conf = ocr_image(Image.open(path))
            kind, readable = "image", conf >= 0.75
    elif ext == ".xlsx":
        text = ""
    else:
        return []
    text = BOILERPLATE.sub("", text)
    text = re.sub(r"(?<!\d)\d{4}[ -]?\d{4}[ -]?(\d{4})(?!\d)", r"ending \1", text)  # an Aadhaar number never enters the index (manual 9.4)
    meta = {**classify(path, text), "kind": kind}
    if not readable:
        named = " ".join(sorted(set(re.findall(r"CL-\d\d-\d{7}", text))))  # the header may still say which claim it is about
        return [Chunk(name, "page 1", f"This document could not be read. {named}".strip(), **{**meta, "status": "unreadable"})]
    t = meta["doc_type"]
    if ext == ".xlsx":
        return xlsx_chunks(name, path, meta)
    if t in ("wording", "addon"):
        return wording_chunks(name, text, meta)
    if t == "manual":
        return manual_chunks(name, text, tables, meta)
    if t == "sop":
        return sop_chunks(name, text, meta)
    if t in ("circular", "memo", "grievance_policy", "rate_addendum"):
        return numbered_chunks(name, text, meta)
    if t == "guidelines":
        return [Chunk(name, f"section {l}", p, **meta) for l, p in split_on(r"^(\d)\. (?=[A-Z])", text)]
    if t == "bulletin":
        week = re.search(r"week of " + DATE, text)
        meta["eff_from"] = iso(week.group(1)) if week else ""
        return [Chunk(name, f"item {i}", l[2:].strip(), **meta) for i, l in enumerate([l for l in text.splitlines() if l.startswith("- ")], 1)]
    if t == "email":
        return [Chunk(name, f"row {i}", f"{r['sent_on']} {r['subject']}: {r['body']}", **meta) for i, r in enumerate(csv.DictReader(io.StringIO(text)), 1)]
    if t == "it_export":  # a ticket can hold a password: those rows never reach the index
        return [Chunk(name, f"ticket {r['ticket_id']}", f"{r['opened']} {r['summary']}: {r['resolution']}", **meta)
                for r in csv.DictReader(io.StringIO(text), delimiter=";") if "password" not in (r["summary"] + r["resolution"]).lower()]
    if t in ("faq", "transcript"):
        return [Chunk(name, f"part {i}", p.strip(), **meta) for i, p in enumerate(re.split(r"(?m)^(?=\*\*[^*]+\?\*\*|## )", text)) if p.strip()]
    return [Chunk(name, "page 1", text.strip(), **meta)] if text.strip() else []


CACHE = os.path.join(HERE, "cache")  # filled by warm.py while the container is built, so a small host starts quickly


def load(data_dir, keep=None):
    """All chunks, and the files that could not be opened at all with the reason.
    A file whose path and content are in the cache is not read again; a changed file always is."""
    chunks, failed, ready = [], {}, {}
    if keep is None and os.path.exists(os.path.join(CACHE, "chunks.json")):
        with open(os.path.join(CACHE, "chunks.json"), encoding="utf-8") as f:
            ready = json.load(f)
    for path in sorted(glob.glob(os.path.join(data_dir, "documents", "**", "*"), recursive=True)):
        if not os.path.isfile(path):
            continue
        try:
            with open(path, "rb") as f:
                key = os.path.relpath(path, data_dir).replace(os.sep, "/") + "|" + hashlib.sha256(f.read()).hexdigest()
            found = [Chunk(**c) for c in ready[key]] if key in ready else read_file(path)
            if keep is not None:
                keep[key] = [asdict(c) for c in found]
            chunks += found
        except Exception as e:  # one bad file must not stop the service
            failed[os.path.basename(path)] = f"{type(e).__name__}: {e}"
    for c in chunks:
        c.suspicious = bool(INJECTION.search(c.text))
    circular_dates(chunks)
    wording_dates(chunks)
    return chunks, failed


if __name__ == "__main__":
    import sys
    found, bad = load(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "data"))
    for c in found:
        print(json.dumps(asdict(c), ensure_ascii=False))
    print(json.dumps({"chunks": len(found), "failed": bad}, ensure_ascii=False), file=sys.stderr)
