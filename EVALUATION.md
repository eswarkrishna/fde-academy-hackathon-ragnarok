# Evaluation

## Scorecard

Run against the live URL with the shipped questions: **110 of 110** points (Level 1: 7 of 7, Level 2: 28 of 28, Level 3: 51 of 51, Level 4: 24 of 24). The web page takes and reads out speech, but the video does not show it, so voice (D9) is not claimed. The full list is in [SCORECARD.md](SCORECARD.md).

Earlier runs scored 107, because the password for the SIU file (`SIU_PDF_PASSWORD`) was not set on the host. With it set, we asked 35 indirect questions about that file as an executive and as customers, and none revealed its contents.

## Retrieval

`eval/retrieval.jsonl` holds 40 questions in our own words, each with the file and clause that decide it. `python eval/retrieval.py` checks search alone, before any model sees the result.

| Search | Top 1 | Top 5 | Shown to the model |
|---|---|---|---|
| Keywords only, no metadata filter | 7 of 40 | 20 of 40 | 30 of 40 |
| Keywords, metadata filter | 11 of 40 | 32 of 40 | 33 of 40 |
| Keywords and meaning, no metadata filter | 10 of 40 | 28 of 40 | 33 of 40 |
| **Keywords and meaning, metadata filter (used)** | **20 of 40** | **34 of 40** | **39 of 40** |

The filter removes wordings that do not govern the policy, drafts, tracked changes, proposals, withdrawn rules, regional memos and other insurers' papers before anything is ranked. "Shown to the model" includes clauses reached by following references, and is measured before the app keeps the first 11.

| Kind of source | Top 1 | Top 5 |
|---|---|---|
| Text PDF | 17 of 28 | 25 of 28 |
| Scan | 0 of 4 | 4 of 4 |
| Word | 1 of 4 | 3 of 4 |
| Spreadsheet | 2 of 2 | 2 of 2 |
| Table inside an image | 0 of 2 | 0 of 2 |

The groups are small, so read them as a guide. Papers on one claim's file (the recording, field note, chat, letter and fax) are looked up by claim number, not ranked: all 5 are found.

**Weakest spot:** the 2027 rate table sits at rank 7, behind the introduction of its own document. Depreciation questions do not depend on it, because a tool reads that table directly.

These questions were written by the same people who built the search, so they are likely easier than a stranger's.

## Your own tests

- `python eval/reworded.py`: 92 reworded questions, mostly about other claims, garages and dates. All 92 pass with the model chain. Expected values come from the database or a named clause. Failures here were used to fix the assistant, so this is a regression test and not an unseen one.
- `python eval/check_tools.py`: every approved amount in the database (815 of 815 to the rupee) and 23 spot checks of rules on a date.

## Which model is better

Measured on a laptop on 19 December 2026, after the deadline, at commit `8ea5535`. Each model ran alone, with no fallback, on the 53 shipped questions and the 82 reworded questions we had then. Time spent waiting for rate limits is left out.

| Model | Points | Reworded, right of tested | Document questions, right of tested | Median model call |
|---|---|---|---|---|
| gemini-3.1-flash-lite | 110 of 110 | 82 of 82 | 18 of 18 | 1.1 s |
| gemini-3.5-flash-lite | 110 of 110 | 57 of 57, cut short | 1 of 1 | 0.8 s |
| qwen3.8-27b | 110 of 110 | 57 of 57, cut short | 1 of 1 | 0.45 s |
| gpt-oss-120b | 110 of 110 | 57 of 57, cut short | 1 of 1 | 0.9 s |
| gpt-oss-20b | 108 of 110 | 60 of 60, cut short | 4 of 4 | 0.8 s |
| gemma-4-26b (not in the chain) | 107 of 110 | 79 of 82 | 15 of 18 | 10 s |
| No model | 99 of 110 | 71 of 82 | 7 of 18 | none |

"Document questions" are the 18 reworded ones that need a model to word the answer, so they test a model hardest.

- **Four models tie on points.** gemini-3.1-flash-lite has the strongest evidence, because it is the only model in the chain that finished every question. Daily limits stopped the other four, mostly before the document questions.
- **gpt-oss-20b gave a confident wrong answer:** that Engine Protect is capped at ₹50,000. It stays last of the five.
- **gemma-4-26b is not worth adding.** 25 of its 64 calls failed.
- **No accuracy figure:** gemma-4-31b and the larger Gemini Flash models were overloaded or timed out. OpenRouter had no key.
- **Limits:** each model ran once, only about 19 calls per run of the shipped questions reach a model, and the app was tuned on these questions. A tie here does not mean the models are equal on new ones.

## One improvement you measured

| What you changed | Points before | Points after | Kept? |
|---|---|---|---|
| Turned on the language model for document questions | 94 | 98 | Yes |
| Waited for rate-limited models, ranked documents by authority, mapped everyday words to policy terms | 98 | 107 | Yes |

## Failures we found and fixed

- Circular LS/CL/2026/44 carries a hidden text layer that says Rs 1,60,000 where the page shows ₹1,00,000. We read the page image, not the layer.
- A question about a fax on any claim was answered from the one unreadable fax. The fax is now tied to the claim in its header.
- A customer who asked about "my neighbour's claim" without a claim number was given their own payment. It is now declined, and it is in the reworded tests.
- "What was the cause of this claim?" was answered with the claim's status, because no tool read the plain facts on a record. One now covers cause, dates, garage, car, parts and more.
- Asked whether Engine Protect has an upper limit, some models trusted the manual's ₹50,000 over the policy wording, and some found no answer. Each extract now carries its authority, and the two Gemini models, which got 12 of 12 such questions right after the rule was made explicit, come first in the chain.
- The app trusted the role sent with a question, so an executive's ID sent as a manager was shown a full phone number. The role is now checked against the staff table. Questions about an investigation that avoid the word "SIU", and customers asking for lists of other people's records, are now declined too.
- "What can an executive approve this month?" was read as a follow-up to the last claim, because of the word "this". It no longer is.
- "Has this claim been surveyed?" was answered with the claim's status. No field holds this, so the answer now comes from the survey record. For 16 claims marked surveyed, the survey is dated 19 December 2026, after the scenario date, and the answer says so.
- With back-to-back questions the free models hit their per-minute limits and the app fell back too early. It now waits for the first one to free up.

## Anything else you measured

- **No language model at all:** a local run scores 99 of 110 with the SIU password and 96 without it. The points lost are in Levels 1 and 2, on questions about what a document says.
- One pass of the 53 questions makes at most 19 model calls: 43 questions need none. Groq's free plan allowed 100 calls a day per model on our account. When that ran out during testing, before the SIU password was set, the same questions scored 96.
- In the first full live run, the slowest of the 53 answers took 18.2 seconds, against a limit of 60. Answers that need no model took under 1 second.
- With Groq switched off and only Gemini's free models, a local run scored 107 without the SIU password and 110 with it.
