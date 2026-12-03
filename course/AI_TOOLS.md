# AI tool declaration

Team: Ibraheem Farooq (23I-0816), Wajih ur Raza (23I-0819), Ali Aan (23I-0708). Sniff, Pure Product track.

## Tools used and what for

| Tool | Used for |
|---|---|
| Claude Code (Anthropic Claude models) | Writing most of the code: back end, indexing, extraction rules, search, question routing, MCP server, launcher UI, desktop shell, CI, the model-call log, the read-only demo mode and the launcher container. The synthetic document generator, the evaluation scripts and their tests. Running the evaluations and summarising the results. Drafting and revising the proposal, this paper, the evaluation report, the product documents and the pitch. Researching models, tools, the market and funding sources. |
| Kimi (Moonshot AI, through the team's model gateway) | First drafts of `docs/ARCHITECTURE.md`, `docs/AI_CARD.md`, `docs/PRD.md` and `docs/RUNBOOK.md` from written briefs. Each draft was checked statement by statement against the code by a separate Claude review pass, then corrected and read by the team. |
| Cursor | Coding assistant in the editor. |

## What was not done by AI

- No language model does arithmetic or date maths in the product. Totals, counts, date ranges, duplicates, conflicts and
  reminders are computed by code (`docs/CALCULATIONS.md`).
- The test documents are not written by a language model. A seeded Python script draws them (`data/synth/generate.py`),
  so every label is exact; the script itself was written with Claude Code. 60 real receipts with human labels (SROIE)
  are the real-world check.
- The human ratings in the evaluation were given by team members, each without seeing the others' ratings. No rating was
  produced by a model, and no model was used as a judge.
- The local models inside the product (Qwen3, all-MiniLM, RapidOCR) are product components, not authoring tools. They
  are listed with their versions in `docs/AI_CARD.md`.

Every result in the paper and the report can be re-run from a script in the repository (`docs/EVAL.md`). The team
reviewed, and is responsible for, all content and code. Each member has read and can explain the architecture, the AI
components and the evaluation.
