# ple-axiom

An agent harness for [Physical-Engineering's Last Exam (PLE)](https://www.kaggle.com/competitions/physical-engineerings-last-exam)
that works like an engineering reviewer: map the project, compute with code, check the deliverables, and only then close.

Built on the official `custom-openai` sample (streaming tool loop, MCP discovery, context compaction, deadline-aware
retries). Each addition is behind an environment flag so it can be ablated:

| Flag (default on) | File | What it does |
|---|---|---|
| — | `serve.py` | Reviewer workflow prompt: requirements checklist, inventory, governing basis with clause, all numbers in Python with units, deliverables early, self-review; discipline checklists |
| `PLE_MANIFEST` | `manifest.py` | Deterministic project map before the first turn: pages, sheets, likely superseded vs issued-for-construction revisions |
| `PLE_ZOOM` | `images.py` | `view_image` for PNG/PDF pages with named zoom regions; PDF regions are rasterised alone (fits 4 GB) |
| `PLE_CHECKER` | `verify.py` | Opens every file the agent wrote with real parsers: spreadsheet errors, empty memos, placeholders, IFC schema/geometry |
| `REVIEW_CONDITIONAL` | `serve.py` | A second review round only when a check still fails or files changed |

Results on the 29 dev tasks (one trial, judge `DeepSeek-V4.1-Flash`): 0.088 with `gpt-oss-120b` (official `custom-openai`: 0.064),
0.064 with `gemma-4-26b`. `artifacts/` holds the dev-set outputs written by `eval/run.py`.

Licensed under Apache-2.0 (the base sample is Copyright 2026 Google LLC, Apache-2.0).
