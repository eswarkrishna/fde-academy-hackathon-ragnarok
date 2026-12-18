"""Saves one reading per scan, photograph and recording into app/sidecars, named by the file's SHA-256.

The readings are in offline/readings.json, each with the method used. Run after changing that file:
    python offline/extract.py
"""
import glob
import json
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "app"))
from ingest import SIDECARS, sha  # noqa: E402

os.makedirs(SIDECARS, exist_ok=True)
with open(os.path.join(ROOT, "offline", "readings.json"), encoding="utf-8") as f:
    readings = json.load(f)
for path in glob.glob(os.path.join(ROOT, "data", "documents", "**", "*"), recursive=True):
    name = os.path.basename(path)
    if name in readings:
        digest = sha(path)
        with open(os.path.join(SIDECARS, digest[:16] + ".json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump({"file": name, "sha256": digest, **readings[name]}, f, ensure_ascii=False, indent=1)
        print("saved", name)
