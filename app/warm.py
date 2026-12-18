"""Reads every document and embeds every clause once, while the container is built, so that the service starts quickly.

The cache is keyed by file content: change a file and it is read again at the next start."""
import json
import os

import ingest
from search import Index

if __name__ == "__main__":
    data = os.environ.get("DATA_DIR") or os.path.join(ingest.HERE, "..", "data")
    keep = {}
    chunks, failed = ingest.load(data, keep)
    os.makedirs(ingest.CACHE, exist_ok=True)
    with open(os.path.join(ingest.CACHE, "chunks.json"), "w", encoding="utf-8") as f:
        json.dump(keep, f, ensure_ascii=False)
    index = Index(chunks)
    if index.model:
        index.save()
    print(f"kept {len(keep)} files and {len(chunks)} chunks; not opened: {failed}")
