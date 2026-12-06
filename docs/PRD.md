# Sniff: product requirements

What Sniff is for, what it must do, and how each requirement is checked. For how to install and run it, see the [README](../README.md), [INSTALL.md](INSTALL.md) and [RUNBOOK.md](RUNBOOK.md). For how well each part works, see [EVAL.md](EVAL.md).

## 1. Problem

Most people keep important documents on their laptop: ID and passport scans, degrees, transcripts, utility bills, bank statements, receipts, warranty cards and offer letters. A typical user has between 4,700 and 15,000 files [1]. Many are named like `scan_0012.pdf`, and many are scans or photos with no searchable text. This causes three problems.

- **Finding.** People find files mostly by browsing folders (56-68% of retrievals) and use search only as a last resort (4-15%) [2]. They still fail to find 13% of their own files [3] and almost 40% of photos older than a year [4]. Knowledge workers spend about 19% of the working week searching for and gathering information [5].
- **Asking.** "How much did we pay for electricity this year?" can be answered from files the user already has, but today that means opening each bill and adding the amounts by hand.
- **Remembering.** Expiry and due dates sit inside documents that people rarely open again. In April 2026, 27.5 million Pakistani identity cards had expired, and NADRA warned that bank accounts and SIMs linked to them could be suspended [6]. Electricity bills paid late carry a 5% surcharge, rising to 10% [7]. A normal passport renewal takes 21 working days [8].

Uploading files to a cloud assistant one by one does not work for a whole laptop and sends ID and bank documents to an outside server. Document managers such as Paperless-ngx run as a server and need the files to be moved into them. Desktop search tools find files but extract nothing from them.

Sniff works on the files where they are. It reads each file once, stores the extracted details with a link to the page they came from, and answers totals, counts and dates with code, so the numbers are exact.

## 2. Users

In order of priority:

1. **Students** (about 2.08 million are enrolled in Pakistan [9]). They keep transcripts, degrees, fee vouchers, ID copies and offer letters, and need them at short notice for forms and applications.
2. **Professionals.** They keep contracts, payslips, tax papers, certificates and receipts.
3. **Families.** They keep bills, warranty cards, insurance policies, tenancy agreements and the IDs and passports of several people.
4. **Small offices** that handle client documents and need them found and checked for expiry.

All four groups share one need: find a document by what is in it, get a correct answer from it, and be warned before a date passes.

## 3. Core features (F1 to F9)

Each feature has a user story, what it does today, the acceptance criterion, and the tests that check it. "Today" was checked against [README.md](../README.md) and the routes in `backend/sniff/api.py`. The acceptance criteria are the quality targets of the product proposal (section 13, Table 12) and are targets for the final product. The speed and memory targets are listed after F9. The numbers measured so far are in [EVAL.md](EVAL.md) and [TESTING.md](TESTING.md). Tests named `test_*.py` are in `backend/tests/` and run with `uv run pytest -q`. The checks named in `eval/acceptance.py` are steps of its `run --steps` command, which needs a real back end ([TESTING.md](TESTING.md)).

### F1. Index chosen folders in place

*As a user, I pick a folder once and Sniff reads what is in it, without moving my files.*

- **Today:** PDF, Word, PowerPoint, text and image files (`config.SUPPORTED`) are read page by page; scans and photos go through OCR. `POST /index` reads a folder. `POST /watch`, `GET /watch` and `DELETE /watch` keep a folder live: new, changed, renamed and deleted files are picked up about 2 seconds after the folder goes quiet. A file is findable first, and its type and facts are read later by a background worker (`GET /index/status`).
- **Acceptance:** at least 98% of supported test files are indexed without error; no file is ever modified.
- **Tests:** `test_scan.py` (index, skip unchanged, changed, rename, delete, a bad file does not stop the scan), `test_watch.py` (live file events), `test_speed.py` (two-phase indexing). Acceptance steps `index`, `changes` and `badinput`. No test asserts that files are unchanged after indexing.

### F2. Launcher: search by words or meaning

*As a user, I press a shortcut, type a few words, and open the right file at the right page.*

- **Today:** a global shortcut (Alt+Shift+Space, Option+Shift+Space on a Mac) opens the launcher. `GET /search` does hybrid search: meaning (embeddings) and exact words (keyword index). Each hit shows why it matched. `GET /documents/{file_id}/pages/{n}.png` and `/crop` give the page and the part of it that matched. `POST /open` opens the file; the page number is honoured on Windows only ([INSTALL.md](INSTALL.md), "Known limitations").
- **Acceptance:** Recall@5 of at least 0.85 and above keyword search; p95 of results under 1 second on 1,000 files.
- **Tests:** `test_scan.py::test_index_then_search`, `test_titles_crop.py` (titles, why a hit matched, page crops), `test_embed_limit.py`. Acceptance steps `search` (latency at the API) and `ui` (time from the last key to the first result in the real launcher). Recall@5: the search test set, `eval/run_search.py`.

### F3. Detect the document type

*As a user, I see my files grouped as ID cards, bills, certificates and receipts without sorting them.*

- **Today:** 12 types plus `other` (`DOC_TYPES` in `backend/sniff/schemas.py`): id_card, utility_bill, certificate, receipt, passport, transcript, bank_statement, warranty_card, offer_letter, insurance_policy, tenancy_agreement, fee_voucher. The rules never decide alone. The small classifier's type is used only when it is at least 0.3 sure and the keyword rules agree. For a document where that does not hold, the chat model decides if it is on. With AI off, Sniff keeps the classifier's top guess when it is at least 0.5 sure and sends its facts to review; below 0.5 the document stays unclassified.
- **Acceptance:** macro-F1 of at least 0.85.
- **Tests:** `test_fastindex.py` (the classifier and its fallback), `test_types.py` (the eight newer types). Acceptance step `facts` (`type_accuracy`, `type_confusions`). Macro-F1: the type test set, `eval/run_extraction.py`.

### F4. Facts with proof

*As a user, I see each extracted date or amount next to the part of the page it came from, and I can correct it.*

- **Today:** each type has fields with rules ([FIELDS.md](FIELDS.md)). A value is **verified** only when it is on the page next to its own label and passes the rules. Otherwise it is marked for review. `GET /review` lists those values, `PATCH /facts/{id}` corrects one, `POST /facts/{id}/approve` confirms one. Every fact links to its page.
- **Acceptance:** field accuracy of at least 0.85; at least 98% of results schema-valid; every fact links to its page.
- **Tests:** `test_rules.py` (every field and cross-field rule), `test_verify.py`, `test_review_api.py` (corrections, approvals, review queue), `test_types.py`. Acceptance step `facts` (`field_accuracy`, `verified_precision`, `correct_and_approve`, `fix_misread_near_duplicate`). Accuracy: the facts test set, `eval/run_extraction.py`.

### F5. Answers with sources

*As a user, I ask "How much did I pay for electricity this year?" and get one number with the bills it came from.*

- **Today:** `POST /ask` and `POST /ask/stream`. Totals, counts, dates and expiries are computed by code from the facts table, counting exact copies once and showing conflicts ([CALCULATIONS.md](CALCULATIONS.md)). Other questions get the best passages and, with AI on, a written answer that cites them. When nothing matches, Sniff says so. `GET /conflicts` and `POST /conflicts/pick` let the user pick between disagreeing copies.
- **Acceptance:** at least 80% correct answers, all with sources; an explicit "no evidence" when the question cannot be answered.
- **Tests:** `test_ask.py` (sums, periods, filters, no match, refusal of averages and differences), `test_records.py` (duplicates, calculations, conflicts), `test_llm.py` (document text is wrapped as data before it reaches a model). Acceptance step `ask`. Correctness: the ask test set, `eval/run_ask.py`.

### F6. Reminders after approval

*As a user, I add a passport's expiry date to my calendar a week ahead, with one click.*

- **Today:** `GET /upcoming` lists expiry and due dates. `POST /reminders/preview` shows the event. `POST /reminders` creates a Google Calendar event, and only when the user clicks "Add to Google Calendar". `GET /reminders/ics` returns a calendar file with alerts 7 days and 1 day before, with no Google account. The desktop app also shows a notification for dates in the next 7 days.
- **For everyone, no setup:** without a Google client file, "Add to Google Calendar" opens Google's own new-event page in the browser, filled in with the title, the day (all day) and the source file and page; the person clicks Save there. No key and no sign-in inside Sniff. An .ics file works with any calendar app.
- **Acceptance:** no calendar event without approval; dates correct in all test cases.
- **Tests:** `test_ask.py::test_reminder_only_after_approval`, `test_ics.py` (the `.ics` file, errors, the preview matches what is sent, a date nobody has reviewed is flagged). Acceptance step `reminders` (`upcoming_pass`, `ics_pass`).

### F7. Agent memory over MCP

*As a Claude Code or Cursor user, I let my agent query Sniff instead of reading my files.*

- **Today:** `backend/sniff/mcp_server.py` has three read-only tools: `search_documents`, `ask` and `list_documents`. MCP is off until the user turns it on (Settings, "Let AI agents read Sniff"). Document types are allowed one by one. ID cards, passports, bank statements, offer letters, transcripts and unclassified files are hidden by default. ID numbers are always masked. Every call is logged, also a refused one.
- **Acceptance:** agent answers at least as correct as with file tools alone, using at least 50% fewer tokens.
- **Tests:** `test_mcp.py` (hidden types, field allow-list, masking, access log), `test_mcp_settings.py` (off by default, refusal while off), `test_eval_mcp_vs_direct.py` (the comparison harness). Acceptance step `mcp` checks `refused_while_off`, `allow_list_types_and_fields`, `search_text_only_for_full_types`, `hidden_type_answer_withheld`, `allowed_answer_correct`, `id_numbers_masked` and `every_call_logged`. Tokens and correctness: `eval/run_mcp_vs_direct.py`.

### F8. Zero setup

*As a user with an ordinary laptop, I install one file and get my first answer without a terminal.*

- **Today:** one installer per system (Windows, macOS, Linux), with the back end and `llama-server` inside. The first run downloads the search model and the OCR text reader (54 MB). AI is off by default. The Windows build is the only one run so far; the macOS and Linux builds are built and started by CI only ([INSTALL.md](INSTALL.md)).
- **Acceptance:** from installer to first answer on a clean 8 GB laptop with no terminal and no other software.
- **Tests:** `test_desktop.py` (the first-run download fetches only the embedding model, resumes, checks sha256), `test_xplat.py` (per-system paths and binaries). Acceptance start-up timing (`start` command). The clean-machine run in Windows Sandbox (`scripts/sandbox/smoke.ps1`) is "ready, not run yet" per [INSTALL.md](INSTALL.md).

### F9. Overview

*As a user, I see at a glance what Sniff has read and what needs my attention.*

- **Today:** `GET /overview` and the `/overview` command in the launcher. It counts files and documents, documents per type, exact copies, near-duplicates, documents expiring in 30, 60 and 90 days, documents missing a required field, conflicts, read errors and facts to review.
- **Acceptance:** each count matches the known contents of the test folder.
- **Tests:** [TESTING.md](TESTING.md), section 8 (F9: overview), and the acceptance step `overview`.

### Performance targets

These come from [TESTING.md](TESTING.md) ("Targets"), which also has the latest measured results.

- Search under 100 ms at the API.
- A new file findable within 2 seconds.
- A fact answer within 2 seconds.
- The first word of a written answer within 3 seconds.
- All Sniff processes together under 4.5 GB.

## 4. Extended features (X1 to X5)

None of these is built: the code, front end, desktop app and docs contain no implementation. The folder watching in `backend/sniff/watch.py` is F1, not X2.

| ID | Feature | Status |
|---|---|---|
| X1 | Gather: paste the list of documents a form asks for; Sniff finds each one, flags expired or missing ones and copies them into one folder | Not built |
| X2 | Watch rules in plain English ("warn me if a bill is 20% above normal"), turned into code rules | Not built |
| X3 | LoRA fine-tuned small models for type detection and fact extraction | Not built |
| X4 | Reranker for search results | Not built |
| X5 | Google Drive as a second source; the user's own large model (Claude Code login or API key) for hard questions | Not built. Google Calendar is built (F6); Drive is not. The bring-your-own API key route for answers exists through Settings > AI (Anthropic and OpenAI-compatible providers) |

## 5. Non-functional requirements

| Requirement | How it is met | Where to check |
|---|---|---|
| Runs on an 8 GB laptop with no GPU | CPU only. With AI off: about 0.2 GB idle, about 1.2 GB at most while reading a large folder. The optional local model adds up to about 2 GB and stops after two minutes without use | README, "System requirements"; [TESTING.md](TESTING.md) "Memory" |
| Works with AI off | AI is off by default. Rules read most fields, a classifier sorts most documents, search is by meaning and words, and code answers totals, dates, counts and expiries | README, "AI is optional" |
| Nothing leaves the laptop unless the user turns something on | Only a cloud AI provider, Google Calendar and MCP agent access send anything; each is off until chosen. The desktop app (`desktop.py`) and a source run listen on 127.0.0.1 only. In Docker the back end listens on 0.0.0.0 and compose publishes ports 8000 and 4173; there the host-name check (`TrustedHostMiddleware` in `api.py`) is the guard | README, "What leaves your computer"; `test_api_origin.py` |
| ID numbers masked for remote providers and MCP | `35202-1234567-8` goes out as `•••••-•••••67-8`. Private types are never sent unless allowed | `test_ai_providers.py`, `test_mcp.py` |
| Reminders only after approval | Only a click on "Add to Google Calendar" creates an event | `test_ask.py::test_reminder_only_after_approval` |
| Files are never modified | Sniff reads files and keeps its index, facts and models in its own folder | README ("Your index ... stay in Sniff's own folder"); no test asserts it (see F1) |
| No arithmetic by a model | Every total, count and date comparison is computed by code | `test_ask.py`, [CALCULATIONS.md](CALCULATIONS.md) |
| Every model call is logged | One line per call in `.sniff/model_calls.log`: prompt name@version, model, latency, tokens, cost and error. Read it with `GET /ai/log` | [RUNBOOK.md](RUNBOOK.md), "Where data and logs live" |
| A safe public demo | With `SNIFF_READ_ONLY=1` every write is refused with 403, except `/ask`, `/ask/stream` and `/reminders/preview` | `backend/sniff/api.py` (`DEMO_WRITES`); [RUNBOOK.md](RUNBOOK.md), "Public demo" |
| Keys stay private | The AI key is write-only through the API and kept in the system password store | [INSTALL.md](INSTALL.md), "AI providers" |

## 6. Out of scope

- Moving, renaming, deleting or editing the user's files.
- Cloud storage, accounts, sync between machines or a hosted service for users' documents.
- Sending whole documents to any outside service.
- Doing arithmetic with a language model.
- Languages and document types beyond those in [FIELDS.md](FIELDS.md).
- ARM builds for Linux or Windows, and notarised macOS installers (planned, not built; see [INSTALL.md](INSTALL.md)).
- The extended features X1 to X5 above.
- Mobile apps.

## References

[1] J. D. Dinneen and C.-A. Julien, "The ubiquitous digital file: A review of file management research," JASIST 71(1), 2020. https://doi.org/10.1002/asi.24222

[2] O. Bergman et al., "Improved search engines and navigation preference in personal information management," ACM TOIS 26(4), 2008. https://dl.acm.org/doi/10.1145/1402256.1402259

[3] O. Bergman, S. Whittaker and N. Falk, "Shared files: The retrieval perspective," JASIST 65(10), 2014. https://doi.org/10.1002/asi.23147

[4] S. Whittaker, O. Bergman and P. Clough, "Easy on that trigger dad: a study of long term family photo retrieval," Personal and Ubiquitous Computing 14(1), 2010. https://dl.acm.org/doi/10.1007/s00779-009-0218-7

[5] McKinsey Global Institute, "The social economy: Unlocking value and productivity through social technologies," 2012. https://www.mckinsey.com/industries/technology-media-and-telecommunications/our-insights/the-social-economy

[6] Dawn, "Nadra warns of penalties for delayed renewal of ID papers," 10 Apr 2026. https://www.dawn.com/news/1990378

[7] NEPRA, IESCO tariff determination (revised annual rebasing), 7 Jan 2026. nepra.org.pk/tariff/Tariff/DISCOs/RebasingDecisions/TRF-607AND608IESCO...07-01-2026246-53.PDF

[8] Directorate General of Immigration & Passports, "Ordinary passport." https://dgip.gov.pk/passport/ordinary-passport.php

[9] Higher Education Commission of Pakistan, Annual Report 2024-25. https://hec.gov.pk/english/news/AnnualReports/Annual-Report-2024-25.pdf
