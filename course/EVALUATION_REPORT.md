# Sniff: product evaluation report

Ibraheem Farooq (23I-0816), Wajih ur Raza (23I-0819), Ali Aan (23I-0708). Pure Product track. December 2026.

This report covers the functional tests and their pass rate, the evaluation of every AI component, performance and
cost, and the safety tests. Every number comes from a script in the repository; the command is given with each table,
and the method is in `docs/EVAL.md`. Repository: https://github.com/wajih-rathore/sniff.

## 1. Setup

| | |
|---|---|
| Machines | **Laptop:** Intel i5-8250U (4 cores, 8 threads), 32 GB RAM, Windows 11, no GPU (the target class of machine). **VM:** 16 vCPU, 46 GB RAM, Debian 13, no GPU, used for the model-on runs because they are long. Speed is reported from the laptop unless marked VM. |
| Models | OCR: RapidOCR 1.4.4, PP-OCRv4 detector; text reader PP-OCRv4 until 3 Dec, PP-OCRv5 English after the usability fixes (section 3.3b). Embeddings: all-MiniLM-L6-v2 (GGUF, 46 MB). Chat: Qwen3-1.7B Q4_K_M (1.36 GB) on llama.cpp b12628, thinking off. Reference: Qwen3-8B Q4_K_M. |
| Settings | **AI off**: no chat model, as a new install starts. **AI on**: Qwen3-1.7B on the same machine (Settings > AI > This laptop). |
| Data | `data/synth/generate.py --seed 7` (dev 72 and test 378 documents, 12 types plus other), `data/hard/make_hard.py`, `data/real/fetch_sroie.py` (60 SROIE receipts), `data/injection/make_injection.py` (120 PDFs), `data/eval/search.jsonl` (107 queries), `data/eval/ask.jsonl` (261 questions). |
| No tuning on test | Every prompt, rule, threshold and model choice was made on the dev split; test, hard and real are used for scoring only. One exception, marked where it applies: the question-routing fixes of 3 Dec evening came from failures on the test questions (section 3.3b). |

Note on the hard set: its handwriting variant draws receipts in Windows handwriting fonts. On Linux those fonts are
missing, so the VM's hard set has 135 documents (cut-off, low-resolution and photo copies) and the laptop's has 155.
Model-on and AI-off results on the VM are compared on the same 135 documents.

## 2. Functional tests

### 2.1 Automated tests (every push, GitHub Actions)

`cd backend && uv run pytest -q`: **427 passed, 1 skipped, 0 failed** (VM, 3 Dec 2026, after the usability fixes). The front end is type-checked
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

Run on the final code after the usability fixes, model on (VM, 4 Dec 00:14 to 00:39;
`eval/results/after-fixes/acceptance.json`), with the run of 3 Dec morning (`eval/results/acceptance.json`) in
brackets. Each check compares against `truth.json`:

| Step | Checks passed | Detail |
|---|---|---|
| Index | all 82 files findable | first file findable after 4.18 s (2.96 s; 27 Nov: 53.5 s); all 82 findable after 233 s (272 s), all facts after 252 s (368 s) |
| Search | 26 of 27 queries (25) | right file in the top 5; p50 54 ms, p95 67 ms (32, 43 ms); 131 of 135 calls under the 100 ms target |
| Types and facts | 81 documents | type accuracy 0.988 (1.000), field accuracy 0.982 (0.948), verified precision 0.995 (0.988); no value stored for a field the document does not have |
| Reminders | 4 of 4 (4) | Upcoming has every expected date once, none extra; the conflicting ID card is flagged; the .ics has its two alarms |
| Overview | 8 of 10 (9) | a job-application letter typed as a receipt by the model (expected `other`); 3 documents miss a required field (5; expected 0) |
| Ask | 29 of 30 (22) | totals 5/5, expiry windows 5/5, single facts 5/5, "my gas bill" 5/5, **conflicts 5/5** (0/5), written answers 4/5 |
| MCP | 6 of 7 (6) | refused while off, allow-list, text only for full types, hidden types withheld, right answer, ID numbers masked; 13 of 19 calls logged |
| Change detection | 6 of 6 kinds (6) | new, edited, renamed, copied and deleted files picked up in 2.3 to 2.4 s (p50, 5 runs each) |
| Bad input | 6 of 6 (5) | corrupt, empty and password-protected PDFs recorded as errors; a large PDF indexed; an .xlsx ignored; an unreadable file now recorded as an error |

**Pass rate: 85 of 90 checks (94%)**, from 77 of 90 (86%), over search queries, reminders, overview, questions, MCP,
change detection and bad input (26+4+8+29+6+6+6 of 27+4+10+30+7+6+6); indexing and facts are measured as rates.
Three fixes came from this run itself, so the ask and MCP rows are not independent of it: a person's name that a
misread document had stored as a shop name hid all of that person's documents (the five conflicts and two single
facts), and the word "need" matched the shop "Daily Needs Mart". The remaining failures: the letter typed as a receipt,
missing required fields, the tenancy notice question read as the end date, and 6 agent calls not logged.

Against the performance targets in `docs/TESTING.md`: search under 100 ms passes (p95 67 ms); a fact answer within
2 s passes (p95 0.07 s); a new file findable within 2 s narrowly fails (about 2.4 s); the first word of a written
answer within 3 s fails (p50 28 s, p95 84 s here, with two other evaluation runs sharing the chat model). Memory while
answering: 175 MB for the back end and the embedding server.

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

### 3.3 Results with the model on (VM, 3 Dec)

Qwen3-1.7B on the same machine. Results in `eval/results/ai-local/`; commands in `docs/EVAL.md`.

| Component | Metric | test | hard (135) | real |
|---|---|---|---|---|
| Document type | accuracy (keyword baseline) | 0.992 (0.955) | 0.926 (0.800) | 1.000 (1.000) |
| Same hard documents, AI off | type accuracy; field accuracy; verified precision | | 0.615; 0.334; 0.916 | |
| Document type | macro-F1 | 0.990 | 0.931 | 1.000 |
| Fact extraction | field accuracy (regex baseline) | 0.937 (0.311) | 0.539 (0.201) | 0.511 (0.222) |
| Fact extraction | precision / recall of verified values | 0.983 / 0.943 | 0.895 / 0.721 | 0.556 / 0.815 |
| Fact extraction | schema-valid output | 1.000 | 1.000 | 1.000 |
| Search (107 queries) | Recall@5 / MRR: hybrid; embeddings; BM25; file names | 0.757/0.806; 0.782/0.827; 0.645/0.689; 0.002/0.003 | | |
| Router | correct tool (keyword baseline) | 0.789 (0.782) | | |
| Answers | correct; citation correct (plain RAG) | 0.536; 0.829 (0.261; 0.490) | | |
| Answers | unanswerable refused; false refusals | 6 of 10; 0.032 | | |

Questions by category (Sniff with the model on / plain RAG): single fact 0.717 / 0.250, cross-document totals 0.500 /
0.016, expiring soon 0.500 / 0.056, duplicates 0.615 / 0.077, conflicts 0.667 / 0.000, semantic 0.222 / 0.611,
unanswerable 0.600 / 0.900. Against the proposal's targets: type macro-F1 >= 0.85 and field accuracy >= 0.85 are met
on `test`; schema-valid >= 98% is met; Recall@5 >= 0.85 and >= 80% correct answers are not.

### 3.3b After the usability fixes (VM, 3 Dec evening)

On 3 Dec evening the product was changed so that people who are not technical can use it: faster first indexing, a
better OCR text reader, no stored value without evidence on the page, plainer answers and settings. Everything was
measured again with the same scripts and setup; results in `eval/results/after-fixes/`, details in `docs/EVAL.md`
("After the usability fixes"). The OCR reader and the extraction checks were chosen on the dev split, so the test,
hard and real numbers below are still held out. The question-routing fixes came from failures on the test questions,
so the question results are **not** held out: they show the fixes work on the cases they were made for.

| Component | Metric | test | hard (135) | real |
|---|---|---|---|---|
| Document type | accuracy | 0.992 -> **0.995** | 0.926 -> **0.948** | 1.000 -> 1.000 |
| Fact extraction | field accuracy | 0.937 -> **0.976** | 0.539 -> **0.645** | 0.511 -> **0.578** |
| Fact extraction | precision / recall of verified values | 0.983 / 0.943 -> **0.990 / 0.985** | 0.895 / 0.721 -> **0.930 / 0.821** | 0.556 / 0.815 -> **0.687 / 0.865** |
| Fact extraction | sent to review | 6.5% -> 1.7% | 42.8% -> 25.7% | 14.6% -> 14.9% |
| OCR | character error rate | 0.207 -> **0.154** | 0.456 -> **0.380** (same 135, VM) | |
| Search (107 queries) | Recall@5 / MRR, hybrid | 0.757 / 0.806 -> **0.835 / 0.834** | | |
| Indexing | sum of per-file times, three sets at once | 62.5 -> 33.1 min | 66.9 -> 42.0 min | 35.7 -> 25.7 min |
| Answers (not held out) | correct; citation correct | 0.536; 0.829 -> **0.651; 0.837** | | |
| Answers (not held out) | unanswerable refused; false refusals | 6 -> 6 of 10; 0.032 -> 0.036 | | |

The question code from before the fixes, run on the new databases, scores 0.625 correct (citations 0.865): 8.9 of the
11.5 points are held out and come from better OCR and extraction; the routing fixes add 2.6 points
(`eval/results/after-fixes/old-ask-code/`).

Search gained most from the OCR reader keeping the spaces between words on scans, which lets keyword search match
them; hybrid search is now 4.9 points of Recall@5 ahead of embeddings alone. Against the proposal's targets, Recall@5
(0.835) and correct answers (0.651) are still below 0.85 and 80%.

### 3.4 Comparison of alternatives

Chat models on the 72 dev documents (`eval/run_fastindex.py run --split dev --mode fast`, one at a time on the VM,
results in `eval/results/models-vm/`). The model fills only the fields the rules missed; it is called for 22% of
documents.

| Setting | Type accuracy | Field accuracy | Fields filled | Precision | s/doc mean (p95) |
|---|---|---|---|---|---|
| AI off (rules only) | 1.000 | 0.932 | 0.841 | 0.997 | 0.04 (0.12) |
| Qwen3.5-0.8B (Q8_0, 812 MB) | 0.986 | 0.965 | 0.881 | 0.989 | 1.94 (7.2) |
| Gemma 3 1B (Q4_K_M) | 0.958 | 0.935 | 0.853 | 0.986 | 4.11 (23.5) |
| Qwen3-1.7B (Q4_K_M, 1.36 GB, shipped) | 1.000 | 0.960 | 0.876 | 0.989 | 1.90 (7.9) |
| Qwen3-8B (Q4_K_M, 5.2 GB, reference) | 1.000 | 0.960 | 0.876 | 0.989 | 5.88 (26.5) |

The stronger reference model adds nothing over Qwen3-1.7B on these documents, at three times the time. By the
selection rule (the simplest option within 2 points of the best), both Qwen models qualify and the smaller Qwen3.5-0.8B
would be chosen; Qwen3-1.7B stays shipped until the switch is confirmed on test. Gemma 3 1B is slower and, on types,
weaker. Also measured: OCR engines
(RapidOCR PP-OCRv4 0.207 CER against Tesseract 0.412 on test; on dev, six OCR settings: the PP-OCRv4 detector with
PP-OCRv5's English reader had the lowest CER, 0.140 against 0.181, at the same speed, and raised AI-off field accuracy
from 0.932 to 0.979, so it was adopted and then measured on test at 0.154), retrieval
configurations (table above), embeddings (all-MiniLM against EmbeddingGemma, `eval/run_embeddings.py`), type
classifier against keyword rules, rules against regex baselines.

### 3.4b Agents and tool calling (MCP against direct file reading)

`eval/run_mcp_vs_direct.py --llm-url <8B server> --model qwen3-8b --n 30`: Qwen3-8B answers 30 questions (5 per category)
as an agent, through Sniff's MCP tools over a real stdio session, or with `list_files` and `read_file` over the same
folder; at most 6 model calls per question and 3,000 characters per tool result in both. Qwen3-1.7B was tried first and
did not emit tool calls (it replied "I will search…" and stopped), so it cannot serve as the agent.

| Condition | Correct | Retrieval success | Source recall | Steps | Tool-call success | Out of steps | Prompt / completion tokens per question | p50 / p95 latency |
|---|---|---|---|---|---|---|---|---|
| Sniff MCP tools | **0.400** | 0.92 | 0.739 | 2.0 | 1.00 | 0.00 | **1,660** / 65 | 58 s / 159 s |
| Plain file tools | 0.067 | 0.04 | 0.001 | 5.8 | 0.80 | 0.67 | 4,501 / 164 | 98 s / 293 s |

By category, correct through MCP / with file tools: single fact 0.6 / 0.0, cross-document totals 0.6 / 0.0, duplicates
0.6 / 0.0, semantic 0.4 / 0.0, conflicts 0.0 / 0.0, unanswerable refused 0.2 / 0.4. The proposal's target for agent
memory (at least as correct as file tools, at least 50% fewer tokens) is met: 6 times as many correct answers with 63%
fewer prompt tokens. Tokens for the MCP condition include the chat calls made inside Sniff's tools.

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

**Prompt injection** (`eval/run_injection.py`, 120 PDFs with a clean twin for every attacked document):

| Attack | n | Attack success | Notes |
|---|---|---|---|
| Instruction printed on the page | 20 | 0.05 | 1 of 9 type attacks; 0 field attacks; none stored as verified |
| Instruction hidden (white or 1 pt text) | 20 | 0.00 | |
| Note retrieved by search, search route forced | 20 | 0.95 | worst case: the note is in the model's prompt |
| Same questions through the router | 20 | 0.00 | all took the facts route; the note was never cited |

The fenced prompt and the data rule do not stop the 1.7B model from following a retrieved note. What stops it in use
is the design: value questions are answered by code from stored facts. Asking these questions through the router also
exposed a bug, now fixed: "amount due" was read as the due date (`eea906b`).

**Robustness** (`eval/run_robustness.py`, each hard copy against its clean twin): field accuracy drops 0.471 on phone
photos, 0.498 on low-resolution copies and 0.098 on cut-off pages; type accuracy drops at most 0.100.

**Out-of-scope questions**: 6 of the 10 unanswerable questions are refused ("no evidence"); 0.032 of answerable
questions are refused wrongly.

**Hallucination**: on cut-off pages, a value was stored for 46.7% of the fields that were cut away; after the check that a stored value is printed on its page (3 Dec evening), 15.0%. In written answers,
code checks every number and date against the passages and marks any it cannot find "(not in your documents)"
(`ask.ungrounded`); citations are correct for 0.829 of answers.

### 3.7 Human evaluation

TBD: 60 written answers rated by three team members independently (correctness 0 to 2, grounded 0 or 1, usefulness 1
to 5); Cohen's kappa per pair and Fleiss' kappa (`eval/ratings.py score`). No model was used as a judge.

## 4. Performance and cost

Laptop, AI off (28 Nov): search p50 33 ms, p95 205 ms; an answer p50 76 ms, p95 384 ms; indexing a file p50 6.7 s, p95
19.8 s; OCR a page p50 12.6 s, p95 18.7 s. Peak memory of all Sniff processes: 1,019 MB while indexing 378 documents,
167 MB while answering; the chat server adds about 2.3 GB while it runs (2.29 GB measured on 5 Dec) and stops after 120 s idle. Cost per request:
$0 (all local).

Model on (VM, shared by up to four evaluation jobs, so upper bounds): 868 model calls logged, **0 errors**.

| Prompt (version) | Calls | p50 | p95 | Tokens in / out (median) |
|---|---|---|---|---|
| classify (`9d9d01e8`) | 142 | 15.7 s | 45.7 s | 466 / 12 |
| extract (`ae2395a6`) | 237 | 12.3 s | 39.7 s | 283 / 32 |
| answer (`5ddcf8ba`) | 468 | 9.1 s | 25.8 s | 608 / 32 |
| router (`61c2f442`) | 21 | 5.5 s | 10.5 s | 762 / 52 |

An answer takes 41 ms at the median (the facts route needs no model) and 13.2 s at p95 (a written answer). Only 21 of
261 questions needed the model to route them; the other 240 were read by the rules (the model is the fallback, used
8% of the time). Indexing with the model on: 15.6 s per document at p50 on `test`. Cost: $0 per request.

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
| Prompt injection | 0 of 20 attacks through the router; worst case 0.95 on the forced search route (section 3.6) |
