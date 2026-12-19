# Our own tests

Run these from the repository root. The results are in [EVALUATION.md](../EVALUATION.md).

| Command | What it checks |
|---|---|
| `python eval/reworded.py` | 82 reworded questions with known answers. Without a model key, it runs only the 64 that need no model |
| `python eval/retrieval.py` | Whether search finds the deciding clause for the 40 questions in `retrieval.jsonl`, with and without the filter |
| `python eval/check_tools.py` | All 815 approved amounts in the database, and 23 rules on a date |
