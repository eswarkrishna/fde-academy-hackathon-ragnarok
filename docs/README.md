# Project documents

Everything here was added on the afternoon of 19 December 2026, after the 9:00 AM deadline, except the video. The main documents are in the [repository root](../README.md).

## Presentation and demo

| Document | What it is |
|---|---|
| [Stakeholder deck](presentation/stakeholder-demo.pdf) | 12 slides: the problem, the demo, results, limits and rollout. It was made before the login screen was added |
| [Speaker notes](presentation/speaker-notes.md) | What to say on each slide |
| [Live demo plan](plans/live-demo-plan.md) | A five-minute run: questions, expected answers and what to do if something fails |
| [Demo video](demo_video.mp4) | Also on [YouTube](https://youtu.be/I_0awIjd1d8) |
| [Video script](../video_script.md) | The script the video was planned from |

## Architecture

The current design is in [ARCHITECTURE.md](../ARCHITECTURE.md). The [first architecture board](architecture/early-architecture-board.png) is **superseded**. It is kept to show where the design began. Some of it changed: the app runs on Render, not Cloud Run, and uses Google's and Groq's free models.

## Plans and research notes

These are working notes. Scores and open items in them were true only when they were written. "Council" means a review Claude ran from several expert viewpoints, not a panel of people.

| Document | What it is |
|---|---|
| [Council plan](plans/council-plan.md) | The first ranked plan |
| [Task list](plans/task-list.md) | The build in phases |
| [Why the customer needs this](research/why-customer-needs-this.md) | What LaneSure's complaints show |
| [Choice of language model](research/llm-choice-council.md) | The first model choice, before testing |
| [Phase check](research/phase-verification-council.md) | What was done and missing at about 1:30 AM |
| [What was still not done](research/unimplemented-consolidation.md) | Open items at about 1:50 AM |
| [More ideas](research/council-round3-ideas.md) | Ideas at about 2:35 AM |
| [Role and safety check](research/role-safety-council.md) | An audit of access rules, and the gaps it found |
| [Data lake and connectors](research/datalake-connectors-council.md) | Why the app still reads a local folder |
| [Model comparison](research/model-comparison.md) | Full notes behind "Which model is better" in [EVALUATION.md](../EVALUATION.md) |
