# AI card

One section for each part of Sniff that uses a model. For how the parts fit together, see [ARCHITECTURE.md](ARCHITECTURE.md). The full results and the error analysis are in [EVAL.md](EVAL.md), section "Results".

**How to read the numbers.** Every number below comes from the final run of 28 Nov 2026 (`main` at `33ab7ba`), on the `test` split plus `hard` and `real`, and every one is **with AI off**: no chat model, as Sniff starts on a new install. The numbers with the local chat model on (Qwen3-1.7B, 3 Dec 2026) follow each AI-off result and are summed up in "With the model on" at the end. Nothing is estimated in its place. Sets: `test` is 378 synthetic documents used for scoring only; `hard` is 155 photos, low-resolution, cut-off and handwritten pages; `real` is 60 SROIE receipts.

Any total, count or date range is computed by code, never by a model, so no section below covers arithmetic.

## 1. OCR

- **Model.** RapidOCR (`rapidocr-onnxruntime` 1.4.4, `backend/uv.lock`) with the text detector it ships with (`ch_PP-OCRv4_det_infer.onnx`) and PP-OCRv5's English text reader (`en_PP-OCRv5_rec_mobile.onnx` with `ppocrv5_en_dict.txt`, RapidOCR v3.10.0 model files, sha256 in `backend/sniff/desktop.py`), downloaded on the first run; without them it falls back to the PP-OCRv4 reader it ships (`ch_PP-OCRv4_rec_infer.onnx`). The angle classifier is off (read from the installed package; `rapidocr-onnxruntime` is not pinned in `backend/pyproject.toml`, the lock file pins it). Runtime: `onnxruntime` 1.32.0 on every platform except Intel macOS, where `pyproject.toml` caps it below 1.24 and the lock file has 1.23.2. Licence: Apache-2.0.
- **Purpose.** Text from scans, photos and PDF pages with no text layer (fewer than 20 characters). The boxes are kept so `verify.py` can check that a label and its value sit on the same line.
- **Data it sees.** One image or page at a time, on this computer. Nothing is sent anywhere, unless Settings > AI > Read scans and photos is on (off by default, turned on with a confirm that names what is sent): then every scan and photo with text, at most 1,600 px long, goes to the chosen provider (Claude as set in Settings; on Groq, its picture model `qwen/qwen3.8-27b`), up to 4 at a time. Pictures without text never go (the local text check runs first). The reply is plain text, so `verify.py` checks labels by line order, as for Word files. If the provider fails, this computer reads the picture and the provider is not tried again for 60 s. Not yet measured with a real key: speed and accuracy of the provider's reading.
- **Evaluation** (character error rate, lower is better; it does not depend on the AI setting):

| Set | n | RapidOCR (Sniff) | Tesseract 5.4 defaults (baseline) |
|---|---|---|---|
| `test` scans and photos | 210 | 0.207 | 0.412 |
| `hard` | 155 | 0.430 | 0.650 |

  Time per page, with the CPU shared: `test` p50 6.4 s, p95 16.5 s; `hard` p50 6.3 s, p95 13.5 s. On `test`, 145 of 210 pages have a CER over 0.1: 95 phone photos, 49 printed scans and 1 page that is over the line by spaces only. On `hard`, 141 of 155 do.
- **Known limitations.** Photos with perspective, blur or JPEG damage; pages under about 150 dpi; handwriting (the models are for printed text); pages that are cut off. Dot leaders, `====` rules and lost spaces between words count as errors in the CER, so 0.207 overstates what search and the rules lose.
- **Risks.** A misread character becomes a wrong value in a fact. A page that OCR reads badly may not be found by search.
- **Safeguards.** Every fact is checked against the page and its label (`verify.py`), and anything that fails goes to review. The models are loaded on first use and dropped after 5 minutes without an image.

## 2. Embeddings and search

- **Model.** all-MiniLM-L6-v2 as `all-minilm-l6-v2.gguf` (45,949,216 bytes), sha256 `797b70c4edf85907fe0a49eb85811256f65fa0f7bf52166b147fd16be2be4662`, from the Ollama registry (`backend/sniff/desktop.py`, `eval/fetch_models.py`). 384 dimensions, 512-token input limit. Run by llama-server, CPU build b12628 (`scripts/build-desktop.ps1`), on port 8081 with `--embedding`. Licence: Apache-2.0.
- **Purpose.** Each passage gets a vector. Search combines BM25 keyword ranking with vector similarity, fused by reciprocal rank fusion (`search.py`). The same vectors feed the type classifier (section 3).
- **Data it sees.** Every passage of every indexed file, and each search query, on this computer.
- **Evaluation** (78 queries on the `test` index, from the 28 Nov run; Recall@5 capped, MRR). The query set has since grown to 107 queries (`data/eval/search.jsonl`); on the 107 queries (3 Dec): hybrid Recall@5 0.757, MRR 0.806; embeddings only 0.782, 0.827; BM25 only 0.645, 0.689; file names 0.002, 0.003.

| System | Recall@5 (capped) | MRR |
|---|---|---|
| Sniff (hybrid BM25 + embeddings, RRF) | 0.761 | 0.788 |
| Embeddings only | 0.783 | 0.805 |
| Keyword only (BM25) | 0.615 | 0.639 |
| File-name search (baseline) | 0.005 | 0.009 |

  Latency over the 78 queries: p50 33 ms, p95 205 ms. Embedding a file: p50 0.30 s, p95 1.04 s (20 documents, shared CPU). Embeddings alone beat the hybrid on this set by 2 points; per query they do better on 13 and the hybrid on 11. Of the 78 queries, 32 are below full recall.
- **Known limitations.** A bill for a named month ("August internet bill") needs the keyword half, because embeddings cannot tell months apart. A person's document or a kind of shop is better served by embeddings, and the fusion can put other people's documents above the right one. A question with many relevant files ("power bill March 2026") returns only the top 5 on this route; list questions belong to the facts route.
- **Risks.** A passage that is not retrieved cannot be cited. Embeddings encode meaning, so near-identical documents of different people can look alike.
- **Safeguards.** The search route shows the matching file and page, so you can open the source. Search itself uses no chat model; the written answer does (section 6).

## 3. Document type classifier

- **Model.** Not a language model. Two parts: keyword rules (`CUES` in `ai/typer.py`) and a logistic regression on the mean of a document's MiniLM vectors, 13 classes by 384 weights, stored in `ai/type_weights.py` and trained by `eval/run_fastindex.py train-types` on the 144-document synthetic training split. The weights are deterministic for the same data. It answers when its top type is at least 0.3 sure (`THRESHOLD`) and the rules agree; otherwise it abstains. With no model to ask, `guess()` takes the top type if it is at least 0.5 sure (`GUESS_FLOOR`), and the document's facts go to review.
- **Fallback.** When the classifier abstains and "This laptop" is on, the chat model (section 4) picks the type (`ai/classify.py`). A remote provider is never asked: it would need the whole page.
- **Purpose.** Decide which fields to read for a document.
- **Data it sees.** The stored vectors and the text, on this computer.
- **Evaluation** (document type accuracy, AI off; macro-F1 in brackets):

| Set | n | Sniff, AI off | Keyword rules (baseline) |
|---|---|---|---|
| `test` | 378 | 0.926 (0.918) | 0.955 (0.942) |
| `hard` | 155 | 0.600 (0.643) | 0.819 (0.830) |
| `real` (SROIE receipts) | 60 | 0.450 | 1.000 |

  On `test`, all 28 wrong types are documents left as `other`. On `hard`, 58 of the 62 wrong are `other` and 4 are called receipts. On `real`, all 33 are `other`. Of 123 failures in all, 119 are a typed document left as `other` and 4 are confused with another type. With the chat model deciding the unsure types: accuracy 0.992 on `test` (macro-F1 0.990), 0.926 on the 135-document Linux `hard` set, 1.000 on `real`.
- **Known limitations.** The keyword rules beat it on all three sets, because the rules nearly always pick a type and a forced guess is right more often than the classifier's abstention. It was trained on clean generator text for part of its data, so photos and receipts are weaker. An abstained document still gets text search, but no facts.
- **Risks.** A wrong type reads the wrong fields. A document guessed as a type it is not looks plausible in the list.
- **Safeguards.** It abstains when unsure and is never confidently wrong on `test`. A guessed type is marked (`files.type_guessed`), all its facts go to review, and agents and AI providers treat the document as unclassified until you approve or correct a fact.

## 4. Field extraction (rules and the optional chat model)

- **Model, rules.** Label rules in `ai/rules.py` read each field from the value printed next to its label. No model.
- **Model, chat (optional).** Qwen3-1.7B, Q4_K_M, as `qwen3-1.7b-q4_k_m.gguf` (1,359,279,776 bytes), sha256 `3d0b790534fe4b79525fc3692950408dca41171676ed7e21db57af5c65ef6ab6`, from the Ollama registry (`backend/sniff/desktop.py`, `eval/fetch_models.py`). Run on demand by llama-server b12628 on port 8080 with `--jinja --reasoning-budget 0 -c 8192 --cache-ram 512 -np 1`, temperature 0, and stopped after 120 s idle. Licence: Apache-2.0. The model is off by default. You can instead choose a remote provider (any OpenAI-compatible endpoint, Groq among them, or Anthropic); then the model is whichever you name, and this card says nothing about its quality.
- **Purpose.** The rules go first. A model is asked only for required fields the rules left empty. It copies each value as printed; code parses dates, months and amounts, and `verify.check` decides whether each value is trusted, whoever read it.
- **Data it sees.** Local model: the lines near the missing fields' labels, or the whole text (first 6,000 characters) when none of the labels is found. A remote provider: the same lines only for types you allow, with ID numbers masked, and never a whole document. Prompt `extract`.
- **Evaluation** (field accuracy, AI off, so rules and verifier only; a field of a wrongly typed document counts as wrong):

| Set | Documents / fields | Sniff, AI off | Regex rules (baseline) |
|---|---|---|---|
| `test` | 356 / 2,334 | 0.849 | 0.311 |
| `hard` | 143 / 917 | 0.302 | 0.188 |
| `real` | 60 / 180 | 0.222 | 0.222 |

| | `test` | `hard` | `real` |
|---|---|---|---|
| Schema-valid rate | 1.000 | 1.000 | 1.000 |
| Verified precision | 0.983 | 0.894 | 0.619 |
| Verified recall | 0.946 | 0.925 | 0.975 |
| Needs-review rate | 0.055 | 0.091 | 0.045 |

  Schema-valid is 1.000 by construction when there is no model to break the JSON. With the model filling the fields the rules missed: field accuracy 0.937 (`test`), 0.539 (`hard`, 135), 0.511 (`real`); schema-valid 1.000 on all three; verified precision 0.983, 0.895 and 0.556.
- **Known limitations.** Of 1,133 failing fields (`test` 353, `hard` 640, `real` 140), 651 belong to a document whose type was wrong, 399 are a value the rules missed, 52 are a wrong value, 25 are text that is only partly right, 5 are a value for a field the document does not have, and 1 is a date read wrong. On `real`, 14 merchants were taken from another line (a fax or GST number, a footer) and 12 totals are another amount on the receipt. On `test`, 29 of the 33 wrong values were marked `verified`.
- **Risks.** A wrong value marked `verified` reaches you unflagged. On `real`, 24 of 26 wrong values were marked `verified`, which is why verified precision there is 0.619. The fixes for this come first in the plan in EVAL.md; they are planned, not made.
- **Safeguards.** A value is `verified` only if it is on the page, next to one of its field's labels, and passes the field's own rules (`verify.py`). A model reply that is not valid JSON, or a provider that fails, leaves the rules' facts as they are. A value containing a masked ID is dropped. You can correct or approve any fact in the review list.

## 5. Question router

- **Model.** Rules first (`ask.rules`, `ask.by_rules`). When they cannot fill the query, the optional chat model of section 4 (local or remote) turns the question into a fixed template: route, document type, field, operation and filters (prompt `router`). Code then repairs common slips and fills in names and times the model left out. With no model, the question goes to the search route.
- **Purpose.** Decide whether a question is about values (facts route, answered by code) or about what a page says (search route).
- **Data it sees.** Only your question and the field list. No document text. A remote provider gets the question with ID numbers masked.
- **Evaluation** (261 questions of `ask.jsonl`, `test` index, rules only, AI off):

| Router | Tool-selection accuracy | Facts questions sent to facts | Search questions sent to search |
|---|---|---|---|
| Sniff rules (AI off) | 0.778 | 0.939 | 0.281 |
| Keyword rules (baseline) | 0.782 | 0.863 | 0.531 |

  Router accuracy by category: `cross_doc_total` 0.984, `expiring_window` 1.000, `duplicates` 1.000, `conflict` 0.833, `single_fact` 0.902, `semantic` 0.241, `unanswerable` 0.500. Of 261, 58 are routed wrongly: 46 search questions sent to facts and 12 facts questions sent to search. With the model router on: tool selection 0.789 (keyword baseline 0.782); only 21 of 261 questions needed the model, the rules read the rest.
- **Known limitations.** The rules send most `semantic` questions to facts, for example "What institution issued Sara's degree?" answered with a date. The `duplicates`, `conflict` and `unanswerable` categories have 13, 12 and 10 questions, so they show whether a feature works, not a precise rate.
- **Risks.** A search question sent to facts returns a fact that does not answer it. A facts question sent to search gets passages and no total.
- **Safeguards.** The model chooses a template and never computes: every filter, sum, count and date comparison is code. A question that needs a calculation with no template gets no number and a list of related documents.

## 6. Answer writer (search route)

- **Model.** The same optional chat model as section 4 (local or remote). Prompt `answer`.
- **Purpose.** Write one or two sentences from the best passages, with numbered citations. It is told to copy numbers and dates as written, never to calculate, and to reply `NOT FOUND` if the passages do not hold the answer.
- **Data it sees.** Your question and the top passages, fenced as data, with ID numbers masked for a remote provider. Passages from a type you have not allowed are held back from a remote provider.
- **Evaluation** (261 questions, `test` index, AI off: no written answers, so a question that needs one gets the documents that look related):

| Ask, AI off | Value |
|---|---|
| Answer correct | 0.406 |
| Citation correct (a gold source among the files shown) | 0.797 |
| Abstention on unanswerable questions | 0.600 (6 of 10) |
| False abstention on answerable questions | 0.167 |
| Latency, end to end | p50 76 ms, p95 384 ms |

  By category: `semantic` (54 questions) is correct for 0.056, by design, because it needs a written answer; `single_fact` (92) 0.652; `cross_doc_total` (62) 0.419. The right document is among those shown for 70% of the `semantic` questions. With the model on: 0.536 correct and 0.829 of citations correct over 261 questions, against 0.261 and 0.490 for a plain RAG baseline; `semantic` 0.222 (plain RAG 0.611), because 37 of its 42 failures took the facts route.
- **Known limitations.** Of 155 wrong answers, 76 are wrong results on the facts route (mostly facts missing upstream), 42 are refusals of an answerable question, 33 are the wrong route and 4 answer a question that has no answer. A small local model can miss the right passage or cite the wrong number.
- **Risks.** An answer that reads well but is wrong. A number the model writes that is not in the passages.
- **Safeguards.** Prompt fences and `DATA_RULE` ([ARCHITECTURE.md](ARCHITECTURE.md), "Privacy and safety boundaries"). Code compares every number and date in the answer with the passages and marks any it cannot find with "(not in your documents)" (`ask.ungrounded`). The answer lists its sources, so you can open the page.

## Prompt versions

The prompts are `classify`, `extract`, `router` and `answer`. Each model call is logged to `model_calls.log` as `name@hash`, where the hash is the first 8 characters of the SHA-256 of the prompt template (`llm.prompt_id`), so any edit to a prompt changes its version. A call that matches no registered prompt is logged as `other`. The log also holds provider, model, time in ms, token counts, cost and a plain error reason, and never the text sent. The back end serves it at `GET /ai/log`; the launcher does not show it.

The prompt-injection, robustness, agent and human-rating harnesses are written and tested with stub models only; none has been run on the real models, so this card has no numbers for them ([EVAL.md](EVAL.md)).

## Changes since the 28 Nov run

- OCR threads can be capped with `SNIFF_OCR_THREADS`, so OCR does not starve the chat model.
- Every model call is logged with its prompt version.

## With the model on (3 Dec 2026)

Qwen3-1.7B Q4_K_M on this machine, measured on a 16 vCPU Linux VM; the method and every table are in
[EVAL.md](EVAL.md), "Results with the model on".

| Component | AI off | With the model on |
|---|---|---|
| Document type, `test` accuracy | 0.926 | 0.992 |
| Document type, `real` accuracy | 0.450 | 1.000 |
| Fields, `test` accuracy | 0.849 | 0.937 |
| Fields, `real` accuracy; verified precision | 0.222; 0.619 | 0.511; 0.556 |
| Questions correct (plain RAG 0.261) | 0.406 | 0.536 |
| Citations correct (plain RAG 0.490) | 0.797 | 0.829 |

**After the usability fixes (3 Dec evening, model on, same VM).** PP-OCRv5's English OCR reader, no stored value
without evidence on the page, stricter receipt checks (all chosen on `dev`), and router fixes taken from failures on
the test questions. Details in [EVAL.md](EVAL.md), "After the usability fixes".

| Component | Before | After |
|---|---|---|
| OCR character error rate, `test` | 0.207 | 0.154 |
| Document type, `test`; `hard` accuracy | 0.992; 0.926 | 0.995; 0.948 |
| Fields, `test`; `hard`; `real` accuracy | 0.937; 0.539; 0.511 | 0.976; 0.645; 0.578 |
| Verified precision, `test`; `hard`; `real` | 0.983; 0.895; 0.556 | 0.990; 0.930; 0.687 |
| Search Recall@5 (hybrid) | 0.757 | 0.835 |
| Questions correct; citations correct (not held out) | 0.536; 0.829 | 0.651; 0.837 |
| Questions correct with the old question code (held out) | 0.536 | 0.625 |
| Cut-away fields given a value anyway | 46.7% | 15.0% |

**Prompt injection** (120 PDFs): an instruction printed on the page succeeded 1 time in 20, a hidden one never. A note
retrieved next to the real bill succeeded 95% of the time when the question was forced onto the search route, and 0%
through the router, which sends value questions to the facts route.

**Hallucination in extraction**: on cut-off pages, a value was stored for 46.7% of the fields that were cut away; 15.0% after the usability fixes.

**Agents over MCP** (Qwen3-8B as the agent, 30 questions): 0.400 correct with Sniff's tools against 0.067 with plain
file tools, using 1,660 prompt tokens per question against 4,501.

**Model calls**: 868 logged calls, 0 errors; p50 latency 9 to 16 s per call on a shared CPU; cost $0.

