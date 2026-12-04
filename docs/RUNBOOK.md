# Sniff: user guide and runbook

Part 1 is for people using the app. Part 2 is for whoever runs Sniff from source, in Docker, or builds a release. To install the app, see the [README](../README.md) and [INSTALL.md](INSTALL.md). What Sniff must do is in [PRD.md](PRD.md).

## Part 1. Everyday tasks

Menu names are the ones in the README and in the launcher. Press **Alt+Shift+Space** (Option+Shift+Space on a Mac) to open Sniff from any app.

### Add a folder

1. Open Sniff, type `/settings` and press Enter. Choose **Add folder…**, then enter the folder with your documents.
2. Wait while Sniff reads it. A file can be found about a second after it is read; its type and details follow in the background, and the launcher shows "Reading N" while files are waiting (a result still being read shows "Reading…").
3. Sniff keeps the folder up to date as files are added, changed, renamed or deleted.

### Search

1. Open the launcher and type a word or a few words from the document, or what it is about.
2. Select a result to see the page it matched.
3. Press **Enter** to open the file. On Windows a PDF opens at the matching page; elsewhere it opens on page 1 ([INSTALL.md](INSTALL.md), "Known limitations").

### Ask a question

1. Type your question, for example "How much did I pay for electricity this year?", then press **Tab** to ask instead of search.
2. Read the answer and the documents it came from. Totals, counts and dates are worked out by code.
3. If two copies of a document disagree, Sniff shows both totals. Pick the right copy.

### Review a value

1. Open **Review facts** (or type `/review`). It lists the values Sniff is unsure of, each next to the part of the page it was read from.
2. Accept the value, correct it, or skip it for later.

### Approve a reminder

1. Find the date: open the upcoming dates, or select a passport, ID card, warranty, insurance policy or bill.
2. Click **Add to Google Calendar** on the date. Nothing is added until you click. Google sign-in needs `google_client.json` in the `secrets` folder ([INSTALL.md](INSTALL.md)).
3. Without Google, save the reminder as a calendar file and open it in any calendar app.

### Connect Claude Code over MCP

MCP is off until you turn it on. Agents only see the document types you allow.

1. In Sniff, open **Settings**, then **Agent access**, and turn on **Let AI agents read Sniff**. Choose the document types the agent may read. Every request is logged.
2. Add Sniff to Claude Code. From a source checkout, the command in [DEVELOPMENT.md](DEVELOPMENT.md) is:

   ```bash
   claude mcp add sniff -- uv --directory /path/to/sniff/backend run python -m sniff.mcp_server
   ```

3. Ask Claude Code about your documents. The tools are `search_documents`, `ask` and `list_documents`.

MCP needs a source checkout. The installed app does not start the MCP server: it starts only the API (`backend/sniff/desktop.py`).

## Part 2. Operator guide

### Run from source (Linux and macOS)

Needs Python 3.11 or 3.12 (not 3.13) with [uv](https://docs.astral.sh/uv/), and Node 22. These are the commands of `scripts/dev.ps1` and `docs/DEVELOPMENT.md`, written for a shell. `llama-server` (llama.cpp build b12628) goes in `models/llama/`; [INSTALL.md](INSTALL.md), "Run from source (Linux and macOS)", has the download and checksum steps.

```bash
# 1. back end, the embedding model (46 MB) and the OCR text reader (8 MB). Add qwen3-1.7b (1.4 GB) only for AI on this laptop
(cd backend && uv sync --python-preference only-managed)
python3 eval/fetch_models.py all-minilm ocr-en ocr-en-dict

# 2. embedding server on 8081 (leave it running)
models/llama/llama-server -m models/all-minilm-l6-v2.gguf --embedding --port 8081 -c 2048 -b 2048 -ub 2048

# 3. optional chat server on 8080. The API starts it by itself when it needs it
models/llama/llama-server -m models/qwen3-1.7b-q4_k_m.gguf --port 8080 --jinja --reasoning-budget 0 -c 8192 --cache-ram 512 -np 1

# 4. API on 8000
cd backend && uv run uvicorn sniff.api:app --port 8000

# 5. UI on http://localhost:5173
cd frontend && npm ci && npm run dev
```

`--python-preference only-managed` makes uv use its own Python, because the back end stops on a Python that cannot load SQLite extensions (`backend/sniff/db.py`; see [INSTALL.md](INSTALL.md)). To try the UI without a back end: `VITE_MOCK=1 npm run dev` in `frontend/`. For the desktop window, see "Run from source" in [INSTALL.md](INSTALL.md).

Open http://localhost:5173, type `/settings`, press Enter, then choose **Add folder…** and enter a folder path.

### Run with Docker

`docker-compose.yml` runs four services. `backend` is built from `Dockerfile` (the API on 8000). `frontend` is built from `frontend/Dockerfile`, runs `vite preview`, serves the launcher on port 4173 and forwards `/api` to the back end (`SNIFF_API_TARGET=http://backend:8000`, sent with `Host: localhost`, see `frontend/vite.config.ts`). `chat` (8080) and `embed` (8081) are `ghcr.io/ggml-org/llama.cpp:server` containers with `./models` mounted read-only. [DEVELOPMENT.md](DEVELOPMENT.md) says the Docker setup is not built or run on the team's machines; only `docker compose config` was checked. Treat it as untested.

Put both files in `./models` first, from the repo root:

```bash
python3 eval/fetch_models.py all-minilm ocr-en ocr-en-dict qwen3-1.7b
```

This gives `models/all-minilm-l6-v2.gguf` (46 MB), the OCR text reader `models/en_PP-OCRv5_rec_mobile.onnx` with `models/ppocrv5_en_dict.txt` (8 MB), and `models/qwen3-1.7b-q4_k_m.gguf` (1.4 GB), the names the compose file expects. Then:

```bash
docker compose up --build        # launcher on http://localhost:4173, API on http://127.0.0.1:8000
SNIFF_DOCS=/path/to/docs docker compose up --build   # mount your own folder
```

Open http://localhost:4173. The folder is mounted read-only at `/docs`. Index it with `POST /index` and `{"folder": "/docs"}`. Index data lives in the `sniff-data` volume (`SNIFF_DATA=/data`). Changes in a Windows folder mounted into a container may not reach the watcher; use `POST /index` there.

### Public demo

Public URL: https://permits-modular-chancellor-charity.trycloudflare.com (since 4 Dec 2026). It serves the 378
synthetic `test` documents (seed 7) with Qwen3-1.7B on, from the team's Linux server (16 cores, no GPU), through a
Cloudflare quick tunnel. A quick tunnel gets a new address each time it restarts:

```bash
sudo docker run -d --name sniff-demo-tunnel --restart unless-stopped --network host cloudflare/cloudflared:latest \
  tunnel --no-autoupdate --http-host-header localhost --url http://localhost:4173
sudo docker logs sniff-demo-tunnel 2>&1 | grep -o "https://[a-z0-9-]*\.trycloudflare\.com" | tail -1   # the address
```

`--http-host-header localhost` is needed because the launcher server accepts only `localhost` as its host.

```bash
SNIFF_READ_ONLY=1 docker compose up --build   # launcher on port 4173
```

In read-only mode every write is refused with 403, except `/ask`, `/ask/stream` and `/reminders/preview` (`DEMO_WRITES` in `backend/sniff/api.py`). Every GET stays open: page images, facts, `/mcp/log` and `/ai/log`. Index only documents that are meant to be public. If a remote AI provider is on, visitors' questions spend the operator's key.

### Configuration

The back end reads these environment variables (`backend/sniff/config.py`, `ai_settings.py`, `ai/server.py`, `__init__.py`).

| Variable | Default | Meaning |
|---|---|---|
| `SNIFF_HOME` | not set (the frozen back end uses the app folder for your system) | App folder. When set, data, models and secrets go under it. The desktop app sets it |
| `SNIFF_DATA` | `<SNIFF_HOME>/data`, or `.sniff/` in the repo | Folder for the database and the access logs |
| `SNIFF_DB` | `<data folder>/sniff.db` | The index file |
| `SNIFF_MODELS` | `<SNIFF_HOME>/models`, or `models/` in the repo | Where model files and `models/llama/llama-server` are looked up |
| `SNIFF_LLM_URL` | `http://127.0.0.1:8080/v1` | Chat server (any OpenAI-compatible server) |
| `SNIFF_LLM_MODEL` | `qwen3-1.7b` | Chat model name sent to that server |
| `SNIFF_LLM_FILE` | `qwen3-1.7b-q4_k_m.gguf` | Chat model file the back end starts `llama-server` with |
| `SNIFF_LLM_IDLE` | `120` | Seconds without a model call before the back end stops the chat server |
| `SNIFF_LLAMA_SERVER` | not set | Full path to `llama-server`; otherwise `models/llama/`, then the PATH |
| `SNIFF_EMBED_URL` | `http://127.0.0.1:8081/v1` | Embedding server |
| `SNIFF_EMBED_MODEL` | `all-minilm` | Embedding model name |
| `SNIFF_EMBED_DIM` | `384` | Embedding size; must match the model |
| `SNIFF_AI` | not set | Overrides the saved AI provider (`off`, `anthropic`, `openai`, `local`). The evaluation scripts set `local` |
| `SNIFF_MCP_ALLOW` | not set | JSON of `{document type: fields}`. Overrides the saved MCP settings and turns MCP on. For development |
| `SNIFF_READ_ONLY` | not set | `1` makes a public demo: only reads, search, ask and reminder previews work; other writes return 403 |
| `SNIFF_OCR_THREADS` | `-1` | Threads OCR may use. `-1` uses all cores. Lower it so a chat model beside it is not starved |
| `SNIFF_API_TARGET` | `http://127.0.0.1:8000` | Front end only (`frontend/vite.config.ts`): where `vite preview` forwards `/api`. Compose sets `http://backend:8000` |
| `VITE_API` | `http://127.0.0.1:8000`, or `:8765` in the desktop app | Front end only (`frontend/src/api.ts`): the back end address the launcher calls |
| `SNIFF_DOCS` | `./data/own` | Docker compose only: the host folder mounted at `/docs` |
| `OPENBLAS_NUM_THREADS` | `1` (set by the back end if unset) | Thread count for the maths library |

The front end also reads `VITE_MOCK=1` (run on fixture data). `docker-compose.yml` sets `SNIFF_LLM_URL` and `SNIFF_EMBED_URL` to the two containers, and the Dockerfile sets `SNIFF_DATA=/data`.

### Where data and logs live

| What | Source checkout | Installed app |
|---|---|---|
| Index, facts, reminders | `.sniff/sniff.db` | `data/sniff.db` in the app folder |
| Model call log | `.sniff/model_calls.log` | `data/model_calls.log` |
| MCP access log | `.sniff/mcp_access.log` | `data/mcp_access.log` |
| Models | `models/` | `models/` in the app folder |
| Process logs | `.sniff/chat-server.log` | `logs/` in the app folder: `desktop.log`, `backend.log`, `chat-server.log`, `embed-server.log` |

The paths come from `DATA_DIR`, `DB_PATH` and `MODELS_DIR` in `backend/sniff/config.py`. The app folder is `%LOCALAPPDATA%\Sniff` on Windows, `~/Library/Application Support/Sniff` on macOS and `~/.local/share/sniff` on Linux ([INSTALL.md](INSTALL.md)).

The model call log has one line per call (prompt and version, model, latency, tokens, errors) and holds no message text. Read the recent lines with `GET /ai/log`. The MCP log is read with `GET /mcp/log?limit=50`.

**Back up:** quit Sniff, then copy the database file and any `-wal` and `-shm` files beside it (`sniff.db*`). Copy `data/` to also keep the logs. Models can be downloaded again.

**Reset the index:** quit Sniff and delete `sniff.db`, `sniff.db-wal` and `sniff.db-shm`. Your documents are not touched. Add the folders again; Sniff re-reads them. To remove everything including models, delete the app folder ([INSTALL.md](INSTALL.md), "Uninstalling").

### Running the tests

```bash
cd backend && uv run pytest -q     # fake models, no servers needed (the command in .github/workflows/ci.yml)
cd frontend && npm run build       # type check and build
```

CI runs both on every push and pull request, on Ubuntu, macOS and Windows for the back end. The evaluation (test sets, metrics, the run order) is in [EVAL.md](EVAL.md); the timed acceptance test is in [TESTING.md](TESTING.md).

### Releases

`.github/workflows/release.yml` runs on a tag `v*` and on a manual run (Actions > Release > Run workflow).

1. Four builds run in parallel: `windows-latest` (NSIS `.exe`), `macos-15` (Apple Silicon `.dmg`), `macos-15-intel` (Intel `.dmg`) and `ubuntu-22.04` (AppImage and `.deb`).
2. Each runs `scripts/build-desktop.ps1`: it downloads llama.cpp b12628 and checks its sha256, freezes the back end with PyInstaller, builds the front end and runs `tauri build`.
3. A smoke test starts the packaged back end with `--check`: OCR, a database and sqlite-vec must work. On macOS and Linux it tests the copy inside the `.dmg`, AppImage and `.deb`.
4. Installers are kept as workflow artifacts.
5. For a tag only, the `release` job creates a **draft** GitHub release with every installer and generated notes. Check the draft, then publish it.

To tag a release: `git tag v0.1.0 && git push origin v0.1.0` (the tag form is from [INSTALL.md](INSTALL.md)). Installers are not code-signed.

### Troubleshooting

| Problem | What to do |
|---|---|
| Windows SmartScreen blocks the installer | Click **More info**, then **Run anyway** |
| macOS blocks the first start | Close the warning, then System Settings > Privacy & Security > **Open Anyway** |
| macOS says Sniff "is damaged" | `xattr -dr com.apple.quarantine /Applications/Sniff.app` |
| Linux: no global shortcut on Wayland | Bind a system shortcut to `sniff --toggle` (full path for the AppImage) |
| Linux: no tray icon | Install the "AppIndicator and KStatusNotifierItem Support" extension on plain GNOME. The shortcut still works |
| First-run download stops | Start Sniff again; the download resumes. A file only gets its final name when its sha256 matches |
| Back end stops with "cannot load SQLite extensions" (source, macOS) | Delete `backend/.venv`, then `uv sync --python-preference only-managed` |
| A model server is left running after a crash on macOS or Linux | The next start reuses it on port 8081. Stop it with `ps aux \| grep -E 'sniff\|llama-server'` and kill the process |
| A PDF opens on page 1 | Opening at the matching page works on Windows only |
| AI answers are missing | Settings > AI: run the test (`POST /ai/test`). Sniff keeps the facts the rules found and says why an answer is missing |
| Something else | Attach the `logs` folder to a [GitHub issue](https://github.com/wajih-rathore/sniff/issues) |
