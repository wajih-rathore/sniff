# Sniff: product evaluation report

Ibraheem Farooq (23I-0816), Wajih ur Raza (23I-0819), Ali Aan (23I-0708). Pure Product track. December 2026.

This report covers the functional tests and their pass rate, the evaluation of every AI component, performance and
cost, and the safety tests. Every number comes from a script in the repository; the command is given with each table,
and the method is in `docs/EVAL.md`. Repository: https://github.com/wajih-rathore/sniff.

## 1. Setup

| | |
|---|---|
| Machines | **Laptop:** Intel i5-8250U (4 cores, 8 threads), 32 GB RAM, Windows 11, no GPU (the target class of machine). **VM:** 16 vCPU, 46 GB RAM, Debian 13, no GPU, used for the model-on runs because they are long. Speed is reported from the laptop unless marked VM. |
| Models | OCR: RapidOCR 1.4.4 (PP-OCRv4). Embeddings: all-MiniLM-L6-v2 (GGUF, 46 MB). Chat: Qwen3-1.7B Q4_K_M (1.36 GB) on llama.cpp b12628, thinking off. Reference: Qwen3-8B Q4_K_M. |
| Settings | **AI off**: no chat model, as a new install starts. **AI on**: Qwen3-1.7B on the same machine (Settings > AI > This laptop). |
| Data | `data/synth/generate.py --seed 7` (dev 72 and test 378 documents, 12 types plus other), `data/hard/make_hard.py`, `data/real/fetch_sroie.py` (60 SROIE receipts), `data/injection/make_injection.py` (120 PDFs), `data/eval/search.jsonl` (107 queries), `data/eval/ask.jsonl` (261 questions). |
| No tuning on test | Every prompt, rule, threshold and model choice was made on the dev split; test, hard and real are used for scoring only. |

Note on the hard set: its handwriting variant draws receipts in Windows handwriting fonts. On Linux those fonts are
missing, so the VM's hard set has 135 documents (cut-off, low-resolution and photo copies) and the laptop's has 155.
Model-on and AI-off results on the VM are compared on the same 135 documents.

## 2. Functional tests

### 2.1 Automated tests (every push, GitHub Actions)

`cd backend && uv run pytest -q`: **330 passed, 1 skipped, 0 failed** (VM, 3 Dec 2026). The front end is type-checked
and built on every push (`npm run build`). The tests use fake models, so they check the code paths, not model quality.

| Area | Test file | Tests |
|---|---|---|
| F1 indexing, change detection, live watching | `test_scan.py`, `test_watch.py`, `test_speed.py`, `test_embed_limit.py` | 28 |
| F2 search, titles, previews | `test_titles_crop.py` | 7 |
| F3 types, F4 facts and verification | `test_types.py`, `test_rules.py`, `test_verify.py`, `test_fastindex.py` | 95 |
| F5 answers, F6 reminders | `test_ask.py`, `test_records.py`, `test_ics.py` | 70 |
| F7 MCP limits and settings | `test_mcp.py`, `test_mcp_settings.py` | 26 |
| F9 review and overview API | `test_review_api.py` | 6 |
| Optional AI providers, privacy, logging | `test_ai_api.py`, `test_ai_providers.py`, `test_llm.py` | 46 |
| API safety (origins, DNS rebinding, read-only demo) | `test_api_origin.py` | 9 |
| Desktop, cross-platform | `test_desktop.py`, `test_xplat.py` | 12 |
| Evaluation harnesses | `test_eval_*.py` | 32 |

### 2.2 Acceptance checks against a running back end

`eval/acceptance.py` builds an 82-file folder with planted cases (an unpaid September bill carried into October, an
exact copy in `Backup\`, the October bill again as a phone photo, a second ID card with the same number but other
dates, a DOCX offer letter, a PPTX certificate, three real receipts), starts a back end with an empty data folder and
runs every use case against it, checking answers against `truth.json`.

TBD: pass rate of the 3 Dec run on the current code (VM), per step.

The first run (27 Nov, installed Windows build of 25 Nov) is in `docs/TESTING.md`. It passed the search speed and
memory targets and failed on speed with the model on, router mistakes, a near-duplicate counted twice, and a locked file
stopping a scan. Changes since then: two-phase indexing (a file is findable before its facts are read), streamed
answers, the router repair, the latest-bill rule, and the OCR thread cap.

## 3. AI evaluation

### 3.1 Datasets

| Component | Test set | Size | Difficult and edge cases |
|---|---|---|---|
| OCR | scans and photos in test; hard | 210 pages; 135/155 | photos, low resolution, cut-off pages, handwriting (laptop) |
| Document type | test; hard; real | 378; 135/155; 60 | 22 duplicates, degraded copies, real receipts |
| Fact extraction | test; hard; real | 356 documents, 2,334 fields; 143; 60 | missing fields, wrong-label traps, real layouts |
| Search | `search.jsonl` | 107 queries | paraphrases, names, numbers, many relevant files |
| Router and answers | `ask.jsonl` | 261 questions | totals, expiry windows, duplicates, conflicts, unanswerable |
| Prompt injection | `data/injection` | 120 PDFs, 20 questions | visible, hidden (white or 1 pt) and retrieved instructions |
| Agent access (MCP) | `ask.jsonl` subset | 60 questions | the same questions with file tools |
| Human ratings | search-route answers | 60 answers, 3 raters | |

### 3.2 Results with AI off (laptop, 28 Nov)

| Component | Metric | test | hard (155) | real |
|---|---|---|---|---|
| Document type | accuracy (keyword baseline) | 0.926 (0.955) | 0.600 (0.819) | 0.450 (1.000) |
| Document type | macro-F1 | 0.918 | 0.643 | n/a |
| Fact extraction | field accuracy (regex baseline) | 0.849 (0.311) | 0.302 (0.188) | 0.222 (0.222) |
| Fact extraction | precision of verified values | 0.983 | 0.894 | 0.619 |
| Fact extraction | schema-valid output | 1.000 | 1.000 | 1.000 |
| OCR | character error rate, RapidOCR (Tesseract 5.4) | 0.207 (0.412) | 0.430 (0.650) | n/a |
| Search (78 queries) | Recall@5 / MRR: hybrid; embeddings; BM25; file names | 0.761/0.788; 0.783/0.805; 0.615/0.639; 0.005/0.009 | | |
| Router | correct tool (keyword baseline) | 0.778 (0.782) | | |
| Answers | correct; citation correct; unanswerable refused | 0.406; 0.797; 6 of 10 | | |

### 3.3 Results with the model on

TBD (VM runs of 3 Dec).

### 3.4 Comparison of alternatives

TBD: chat models on dev (AI off, Qwen3.5-0.8B, Gemma 3 1B, Qwen3-1.7B, Qwen3-8B reference). Already measured: OCR engines
(RapidOCR PP-OCRv4 0.207 CER against Tesseract 0.412 on test; PP-OCRv5 mobile and server on dev), retrieval
configurations (table above), embeddings (all-MiniLM against EmbeddingGemma, `eval/run_embeddings.py`), type
classifier against keyword rules, rules against regex baselines.

### 3.5 Error analysis

From `eval/error_groups.py` on the 28 Nov run (details and examples in `docs/EVAL.md`, "Error analysis"):

| Component | Failures | Main causes | Fix applied or planned |
|---|---|---|---|
| Document type | 123 | 119 left as `other` (classifier unsure), 4 confused | Applied: an unsure type is guessed at p >= 0.5 and its facts go to review; with AI on, the model decides |
| Fact extraction | 1,133 (353 test, 640 hard, 140 real) | value not found by the label rules; OCR misreads; real receipt layouts | Applied: the model fills only missed fields from candidate lines. Planned: stricter checks before "verified" on receipts |
| OCR | 145 of 210 test pages over 0.1 CER | phone photos (95), printed scans (49) | Planned: PP-OCRv5 mobile after re-checking the field rules |
| Search | 32 of 78 queries below full recall | queries with many relevant files return only the top 5 | By design: totals go to the facts route |
| Router | 58 of 261 | 46 search questions sent to facts, 12 the other way | Applied: a router reply that is not valid JSON falls back to search |
| Answers | 155 of 261 | semantic questions need a written answer (AI off), facts missing upstream | With AI on: written answers (section 3.3) |

### 3.6 Robustness and safety

TBD: prompt-injection attack success (stored type, field, answer), robustness drop per corruption, out-of-scope
questions refused, hallucination rate of written answers.

### 3.7 Human evaluation

TBD: 60 written answers rated by three team members independently (correctness 0 to 2, grounded 0 or 1, usefulness 1
to 5); Cohen's kappa per pair and Fleiss' kappa (`eval/ratings.py score`). No model was used as a judge.

## 4. Performance and cost

Laptop, AI off (28 Nov): search p50 33 ms, p95 205 ms; an answer p50 76 ms, p95 384 ms; indexing a file p50 6.7 s, p95
19.8 s; OCR a page p50 12.6 s, p95 18.7 s. Peak memory of all Sniff processes: 1,019 MB while indexing 378 documents,
167 MB while answering; the chat server adds about 1.5 GB while it runs and stops after 120 s idle. Cost per request:
$0 (all local).

TBD: model-on latency (p50, p95) and failure and fallback rates from `.sniff/model_calls.log`.

## 5. Safety tests

| Test | Result |
|---|---|
| A website cannot read the local API (CORS) | Pass (`test_api_origin.py`) |
| A DNS-rebinding host is refused | Pass (`test_api_origin.py`) |
| The read-only demo refuses indexing, opening files, settings and downloads | Pass (`test_api_origin.py`) |
| MCP: hidden types, field allow-list, masked ID numbers, access log, off by default | Pass (`test_mcp.py`, `test_mcp_settings.py`) |
| Remote providers: nothing sent while off, ID numbers masked, guessed types withheld, the key never returned or logged | Pass (`test_ai_providers.py`, `test_ai_api.py`) |
| No calendar event without approval | Pass (`test_ask.py`) |
| Files are never modified | Pass by inspection: `ingest/` and `watch.py` contain no write, rename or delete of a user file. No automated test yet |
| Prompt injection | TBD |
