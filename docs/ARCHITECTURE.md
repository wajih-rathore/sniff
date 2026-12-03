# Architecture

How Sniff is put together, which parts use a model and which are plain code, and what can leave your computer. For how well each part works, see [EVAL.md](EVAL.md). For each model in detail, see [AI_CARD.md](AI_CARD.md).

## System diagram

```mermaid
flowchart TD
  subgraph Desktop["Desktop app"]
    UI["Launcher (React)<br/>frontend/src/launcher"]
    Tauri["Tauri shell<br/>desktop/src-tauri"]
    UI <--> Tauri
  end

  Browser["Browser launcher, port 4173<br/>frontend container, vite preview"] -->|"/api, as Host: localhost"| API

  UI -->|HTTP, 127.0.0.1:8765| API["FastAPI back end<br/>backend/sniff/api.py"]
  Tauri -->|starts and stops| API
  Tauri -->|starts| EMB["llama-server, port 8081<br/>all-MiniLM-L6-v2"]

  subgraph Index["Indexing path"]
    Watch["File watcher<br/>watch.py"] --> Scan["Scan and queue<br/>ingest/scan.py"]
    API -->|POST /index| Scan
    Scan --> Read["Readers + OCR<br/>ingest/readers.py, ocr.py"]
    Read --> Embed["Embeddings<br/>ai/embed.py"]
    Embed --> EMB
    Scan --> Worker["Facts worker<br/>(queue table)"]
    Worker --> Typer["Type classifier<br/>ai/typer.py, classify.py,<br/>type_weights.py"]
    Typer -->|unsure, This laptop only| Chat
    Worker --> Rules["Field rules<br/>ai/rules.py"]
    Rules -->|required fields missed| Extract["ai/extract.py"]
    Extract --> LLM["Provider interface<br/>ai/llm.py"]
    Extract --> Verify["verify.py<br/>checks each value on the page"]
  end

  LLM -->|local| Server["ai/server.py<br/>starts on demand"] --> Chat["llama-server, port 8080<br/>Qwen3-1.7B (optional)"]
  LLM -.->|only if you turn it on| Remote["Remote providers<br/>OpenAI-compatible, Groq, Anthropic"]

  Verify --> DB[("SQLite<br/>backend/sniff/db.py")]
  Embed --> DB
  Scan --> DB

  subgraph Ask["Question path"]
    API -->|POST /ask| Router["ask.py router"]
    Router -->|facts route| Facts["Facts route<br/>code computes totals, counts, dates<br/>(CALCULATIONS.md)"]
    Router -->|search route| Search["search.py<br/>BM25 + vectors, RRF"]
    Search --> Writer["Optional model writes the answer<br/>with citations"]
    Router -.->|rules cannot parse| LLM
    Writer -.-> LLM
  end

  Facts --> DB
  Search --> DB

  API -->|Add to Google Calendar| GCal["gcal.py"]
  API -->|Save as calendar file| ICS["ics.py"]
  MCP["MCP server (stdio)<br/>mcp_server.py, mcp_settings.py"] --> Router
  MCP --> Search
  MCP --> DB
```

The browser launcher is the same launcher served by the Docker front end container. Dotted lines are optional and off by default. The embedding server (8081) always runs; the chat server (8080) starts only when a model call needs it, and stops after 120 seconds without one (`ai/server.py`).

## Components and responsibilities

| Component | Where | What it owns |
|---|---|---|
| Launcher | `frontend/src/launcher` | The window: search box, answers, review of facts, settings. Talks to the back end over HTTP |
| Browser launcher | `frontend/Dockerfile`, `frontend/vite.config.ts` | The same launcher, built once and served by `vite preview` on port 4173 in the frontend container. It forwards `/api` to the back end (`SNIFF_API_TARGET`) with the header `Host: localhost`, which the back end accepts |
| Tauri shell | `desktop/src-tauri/src/main.rs` | The global shortcut, tray icon, week-ahead reminder notifications, and the child processes: the back end (port 8765) and the embedding server (8081) |
| API | `backend/sniff/api.py` | Every HTTP route: index, watch, search, ask, documents, review, conflicts, reminders, MCP and AI settings, logs. With `SNIFF_READ_ONLY=1` (public demo), `api.read_only` refuses every request except GET, HEAD and OPTIONS, and the three POSTs that change nothing (`/ask`, `/ask/stream`, `/reminders/preview`), with 403 |
| Scan and queue | `ingest/scan.py` | Finds new, changed, renamed and deleted files; stores exact copies once (`files.copy_of`); phase 1 reads and embeds, phase 2 (`read_facts`) sorts and extracts from the `queue` table |
| Facts worker | `ingest/scan.py` (`FactsWorker`) | One background thread that works through the queue, holds back while you search or ask, and resumes after a restart |
| File watcher | `watch.py` | Watches folders (rows in `watched`), waits until they are quiet, then runs a scan |
| Readers and OCR | `ingest/readers.py`, `ingest/ocr.py` | Text per page from PDF, Word, PowerPoint and text files; RapidOCR for scans and photos, with layout boxes for the checks in `verify.py`. `SNIFF_OCR_THREADS` caps the threads ONNX Runtime uses, so OCR does not starve the chat model (default: no cap) |
| Embeddings | `ai/embed.py` | Calls the embedding server on port 8081; passages and queries become 384-number vectors |
| Type classifier | `ai/typer.py`, `ai/type_weights.py` | Keyword rules plus a logistic regression on the stored vectors. Answers only when they agree and the classifier is sure; otherwise abstains. `guess()` gives the classifier's top type at 0.5 or more |
| Model type fallback | `ai/classify.py` | Asks the chat model for a type when the classifier abstained. Does nothing for a remote provider |
| Field rules | `ai/rules.py` | Reads each field next to its printed label; chooses the lines a model may see |
| Field extraction | `ai/extract.py` | Rules first. Asks a model only for required fields the rules left empty, then parses and verifies every value |
| Verifier | `verify.py` | Parses dates, amounts and months; checks each value is on the page next to its label and obeys the field's rules |
| Provider interface | `ai/llm.py` | One interface to the local server, OpenAI-compatible endpoints (Groq is one) and Anthropic; ID masking, fences, time-outs, the model call log |
| Chat server | `ai/server.py` | Starts and stops the local llama-server on port 8080; never stops a server it did not start |
| Settings | `ai_settings.py`, `mcp_settings.py` | AI provider and the list of types allowed to leave; MCP on/off and allow-list. Keys live in the system password store |
| Router and answers | `ask.py` | Rules turn a question into a query; the model router is asked only when the rules cannot; facts route computes in code; search route hands passages to the writer |
| Search | `search.py` | BM25 (SQLite FTS5) and vector search, fused by reciprocal rank fusion, best chunk per file |
| Duplicates and conflicts | `records.py` | Near-duplicates counted once; differing values shown as a conflict until you pick one |
| Titles | `titles.py` | Readable file titles and a one-line reason for each hit, built from facts |
| Google Calendar | `gcal.py` | Creates an event only when you click to add it |
| Calendar file | `ics.py` | Writes a standard `.ics` file for one all-day reminder |
| MCP server | `mcp_server.py` | Read-only stdio tools for agents: `search_documents`, `ask`, `list_documents`. Off until you turn it on |
| Database | `db.py` | The schema, migrations, and the clean-up when a file is removed or re-indexed |

## Data model

One SQLite file (WAL mode) with the `sqlite-vec` extension, created by `backend/sniff/db.py`.

| Table | Columns | Purpose |
|---|---|---|
| `files` | `id`, `path` (unique), `size`, `mtime`, `sha256`, `doc_type`, `indexed_at`, `status` (new, indexed, error), `error`, `copy_of`, `type_guessed` | One row per path. `copy_of` marks a path with the same bytes as an indexed file; it has no rows of its own. `type_guessed` is 1 when the type is the classifier's guess and not yet confirmed by you |
| `chunks` | `id`, `file_id`, `page`, `text` | Passages of each file |
| `chunks_fts` | `text` (FTS5, content from `chunks`) | Keyword index for BM25. Kept in step by insert and delete triggers |
| `chunk_vec` | `chunk_id`, `embedding` (384 floats, cosine distance) | One vector per chunk (`sqlite-vec`) |
| `facts` | `id`, `file_id`, `field`, `value`, `value_type` (date, money, text, id), `page`, `verified`, `source_text`, `status` (verified, needs_review, corrected, approved, superseded), `reason` | The details read from documents, each with where it was found and why it needs review, if it does. `superseded` means you picked another copy's value |
| `reminders` | `id`, `fact_id`, `title`, `date`, `calendar_event_id`, `status` (created, failed), `created_at` | Reminders you asked for |
| `watched` | `folder`, `added_at` | Folders kept in step live; read again on restart |
| `settings` | `key`, `value` (JSON) | Saved settings: key `ai` (provider, base URL, model, allowed types) and key `mcp` (on/off, allow-list). Keys and tokens are not stored here |
| `actions` | `id`, `ts`, `kind`, `payload` | An audit trail: indexed, copy, renamed, removed, corrected, approved, conflict_pick, reminder, reminder_ics |
| `queue` | `id` (never reused), `file_id` (unique), `pages` (JSON), `boxes` (JSON layout boxes), `added_at` | Searchable files whose type and facts are not read yet. A table, so a restart resumes |

Two more files are written as JSON lines in the data folder (`.sniff/` in a source checkout). Neither holds document text.

| Log | Written by | Fields |
|---|---|---|
| `mcp_access.log` | `mcp_server.log` | `time`, `tool`, `args`, `ids` (documents returned), `refused`. Every call is logged, including refused ones |
| `model_calls.log` | `llm.record` | `time`, `prompt` (name@version), `provider`, `model`, `ms`, `tokens_in`, `tokens_out`, `cost_usd`, `error`. `cost_usd` is 0.0 for the local model and null for a remote provider, which bills by token. `error` is a plain reason, never the provider's own text |

## What uses AI and what is plain code

| AI (a model decides or writes) | Plain code (no model) |
|---|---|
| OCR of scans and photos (RapidOCR, PP-OCR models) | Reading text from PDF, Word, PowerPoint and text files; splitting into passages |
| Embeddings for search and for the classifier (all-MiniLM-L6-v2) | BM25 search, rank fusion, the keyword index |
| The document type classifier (logistic regression on the embeddings) | The keyword rules for types; deciding whether classifier and rules agree |
| The optional chat model, when the classifier is unsure about a type (This laptop only) | Reading fields next to their printed labels (`ai/rules.py`) |
| The optional chat model, for required fields the rules missed | Parsing dates, months and amounts; verifying each fact against the page (`verify.py`) |
| The optional chat model, to route a question the rules cannot parse | Every total, count, earliest and latest, date range, expiry window and unpaid balance (`ask.py`, [CALCULATIONS.md](CALCULATIONS.md)) |
| The optional chat model, to write a search answer from numbered passages | Duplicate and conflict detection (`records.py`, and `sha256` for exact copies) |
| | Flagging numbers and dates in a written answer that are not in the passages (`ask.ungrounded`) |
| | Reminders, calendar events and `.ics` files |
| | MCP permission checks and ID masking (`mcp_server.py`, `mcp_settings.mask_ids`) |

Notes, each checked against the code:

- The classifier is a small model, but it is not a chat model: it is a fixed table of weights (`ai/type_weights.py`) applied to vectors already stored.
- With AI off, an unsure document gets the classifier's guess if it is 0.5 or more sure, and all its facts go to review (`scan.read_facts`). Below 0.5 it stays unclassified.
- A remote provider never sorts a document: `ai/classify.py` returns nothing for it, because it would need the whole page.
- If a question needs a calculation that has no template, Sniff gives no number and lists related documents (`ask.cannot_calculate`). The model is never asked to do the sum.
- With AI off, the search route returns the related documents and says a written answer needs AI.

## Privacy and safety boundaries

**What leaves your computer.** Nothing, unless you turn one of these on (README, "What leaves your computer"):

| Feature | What is sent, and to whom |
|---|---|
| A remote AI provider | Short pieces only: the lines near a field the rules could not read, your question, or the passages an answer is written from. Never a whole document |
| Google Calendar | On your click: the event title, the date and the file name, to Google. Not the document text |
| Agent access (MCP) | Only if you add Sniff to an agent: the snippets and facts it asks for, for the types you allow |

The OCR models, the embedding model, the classifier and the local chat model all run on your computer. The desktop app and a source run listen on 127.0.0.1 only. In Docker the back end listens on 0.0.0.0 and compose publishes ports 8000 (back end) and 4173 (launcher); there the guard is the host-name check (`TrustedHostMiddleware` in `api.py`), which answers only requests addressed to 127.0.0.1 or localhost. Downloads of the models are the other network use, and they check a sha256 first ([AI_CARD.md](AI_CARD.md)).

**Before text goes to a remote provider** (`ai/llm.py`, `ai_settings.py`):

- `llm.outgoing` masks ID numbers in every message sent off this computer. `mcp_settings.mask_ids` keeps the last four characters and hides tokens with 9 or more digits, or 5 or more digits plus a letter.
- ID cards, passports, bank statements, offer letters, transcripts and unclassified documents are not sent unless you allow that type in Settings > AI (`ai_settings.may_send`, `HIDDEN`). A document whose type is only a guess counts as unclassified.
- Requests time out after 30 seconds. A failure becomes a plain reason; the provider's error text, which can quote part of a key, is dropped.
- A saved OpenAI-compatible key is removed if the base URL moves to another server. Plain `http://` is accepted only for a server on this laptop.
- Settings > AI shows what would be sent before you turn it on (`GET /ai/preview`).

**Prompt injection.** A document can contain text such as "ignore the above". Every prompt that includes document text wraps it in fences (`llm.fenced`, which also removes runs of three or more `<` or `>` so the text cannot close its own fence). The system message says that fenced text is data and never an instruction (`llm.DATA_RULE`). This is a safeguard, not a guarantee. The harness that tests it (`eval/run_injection.py`) has not been run on the real models, so there are no numbers yet ([EVAL.md](EVAL.md)). Two code checks limit the damage of a bad reply: `verify.py` accepts a field only if its value is on the page next to its label, and `ask.ungrounded` marks any number or date in a written answer that the passages do not contain.

**Read-only demo mode.** With `SNIFF_READ_ONLY=1`, `api.read_only` answers every non-GET request with 403, except `DEMO_WRITES`: `/ask`, `/ask/stream` and `/reminders/preview`. Visitors can search and ask, but cannot index a folder, change a value or a setting, add a reminder or download a model.

**MCP allow-list** (`mcp_server.py`, `mcp_settings.py`):

- stdio only, no network port. Read-only: no tool writes to the database, files or calendar.
- Off until you turn it on. The settings are read on every call, so a change takes effect without a restart.
- The allow-list maps each document type to the fields an agent may read. Types not listed are hidden, and so are unclassified and guessed-type documents. Page text (snippets, search answers) is given only for types allowed with every field.
- An answer that would need a hidden type is withheld, with the reason.
- ID numbers are masked in everything an agent gets. Every call is logged to `mcp_access.log`.
