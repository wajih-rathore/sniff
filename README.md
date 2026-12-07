# Sniff

**Find any document by what is in it, not its name.** Type "passport" and your passport comes up, even when the file is a phone photo called `IMG_2231.jpg` in a backup folder. No digging through folders, no remembering file names.

Sniff reads the documents already on your computer (bills, receipts, ID cards, certificates, letters, reports, scans and phone photos), works out what each one is, pulls out the details that matter (dates, amounts, expiry dates) and answers questions about them, with the page each answer came from. Everything runs on your computer, and it works with AI switched off.

**[Website](https://wajih-rathore.github.io/sniff/)** · **[Download](https://github.com/wajih-rathore/sniff/releases/latest)** for Windows, macOS or Linux · **[Try the live demo](https://permits-modular-chancellor-charity.trycloudflare.com)** (made-up documents) · Free and open source (MIT)

![Typing "passport" finds a phone photo of the passport and shows its page](docs/media/hero.png)

## What you can do with it

**Find a file by what is inside it**, scans and photos included. Type a word, see the page, press Enter to open it:

![Typing "passport", previewing the passport photo's page, opening it](docs/media/search-open.gif)

**Find work files the way you would say it.** "find the Q2 report from last year" brings up the 2025 report, not this year's: Sniff reads "last year" as the year.

![Typing "find the Q2 report from last year": the Q2 2025 sales report comes first and opens at page 1](docs/media/find.gif)

**Ask a question across your documents.** "How much did I spend on electricity this year?" is added up by code from every bill, never guessed by a model. When two copies of a bill disagree, Sniff shows both and lets you pick:

![Asking how much electricity cost this year, seeing two possible totals, picking the right copy](docs/media/ask-conflict.gif)

**Check what it read.** Each value sits next to the part of the page it came from, so you can accept or correct it:

![Reviewing values: correcting an amount on a bill, then accepting a receipt's total](docs/media/review.gif)

**Get reminded** before a passport, ID card, warranty or insurance policy expires, or before a bill is due. Press Ctrl+K on the date and choose **Add to Google Calendar**: Google Calendar opens in your browser with the event filled in, and you click Save. No account to connect, no key. Or choose **Add to calendar (.ics)** for Outlook or Apple Calendar, with alerts a week and a day before.

**Let your AI assistant use it (optional).** Tools such as Claude Code can search your documents through MCP, limited to the document types you allow. Settings > Agent access copies the setup for Claude Code, Claude Desktop or Cursor ([how](docs/INSTALL.md#ai-assistants-claude-code-claude-desktop-cursor-optional)).

**How is this different from Windows search?** Windows search finds files by name and, for some file types, by the words inside. Sniff also reads scans and photos, knows what each document is, finds details such as expiry dates and amounts, and answers questions with the page the answer came from.

All recordings use made-up documents.

## Download and install

1. **Download.** Open the [latest release](https://github.com/wajih-rathore/sniff/releases/latest) (Releases > Latest) and download the file for your computer:

   | Your computer | File | Size |
   |---|---|---|
   | Windows 10 or 11 (64-bit) | the file ending in `x64-setup.exe` | about 170 MB |
   | Mac with Apple silicon (M1 or later), macOS 15 or later | the file ending in `aarch64.dmg` | about 230 MB |
   | Mac with Intel, macOS 15 or later | the file ending in `x64.dmg` | about 190 MB |
   | Linux, any distribution (64-bit) | the `.AppImage` file | about 375 MB |
   | Debian or Ubuntu 22.04 and later | the `.deb` file | about 320 MB |

2. **Get past the warnings.** The installers are not code-signed yet, so your system warns you the first time.
   - **Windows:** the browser may first say the file "isn't commonly downloaded". Choose **Keep** (in Edge: the **...** menu > **Keep** > **Show more** > **Keep anyway**). Then SmartScreen says "Windows protected your PC": click **More info**, then **Run anyway**. Sniff installs for your user only and needs no administrator rights.
   - **macOS:** open the `.dmg` and drag Sniff into Applications. Open Sniff once and close the warning, then go to **System Settings > Privacy & Security** and click **Open Anyway**. If macOS says Sniff is damaged, run `xattr -dr com.apple.quarantine /Applications/Sniff.app`. If you are not comfortable with Terminal, wait for a signed build.
   - **Linux:** `sudo apt install ./Sniff_<version>_amd64.deb`, or make the AppImage executable (`chmod +x`) and run it.
3. **Open Sniff** from the Start menu (Windows) or Applications (Mac). After that, **Alt+Shift+Space** (Option+Shift+Space on a Mac) opens Sniff from anywhere. You can change the shortcut in Settings.
4. **First start.** Sniff downloads what it needs by itself: its search model (46 MB) and the reader for scans and photos (8 MB), 54 MB in total. It needs the internet once and usually takes a minute or a few. If the connection drops, it continues later where it stopped.
5. **Add a folder.** Choose one of the suggested folders, or type the folder's full path, such as `C:\Users\Sam\Documents`. Sniff reads it and keeps it up to date as files are added, changed, renamed or deleted.
6. **Search.** Type to search, or press **Tab** to ask a question instead. **Review** lists the values Sniff is unsure of.

Sniff lives in the tray (Windows: bottom right; Windows 11 hides new icons behind the **^** arrow) or the menu bar (Mac). The tray menu has Open, Settings and Quit. Closing the window only hides it; **Quit** stops Sniff.

The Windows build is the one we use every day. The macOS and Linux builds are new: the Apple Silicon one has been installed and tested on a GitHub-hosted Mac ([results](docs/PLATFORM_TESTS.md)), but few people have run them yet, so please [tell us](https://github.com/wajih-rathore/sniff/issues) if something breaks. The full guide for each system, including where files go and how to uninstall, is in [docs/INSTALL.md](docs/INSTALL.md).

## AI is optional

Without AI, Sniff still reads your files (including OCR for scans and photos), sorts most of them into types, finds most details with rules, searches by meaning, and answers questions about totals, dates, counts and expiries with code. Turn AI on in **Settings > AI** to fill details the rules missed, understand unusual questions, and write answers from your documents:

| Setting | What you need | Where your text goes |
|---|---|---|
| **Off** (default) | Nothing | Nowhere |
| **Groq (free tier)** | A free key from [console.groq.com/keys](https://console.groq.com/keys) | Groq |
| **Anthropic** | Your Anthropic API key | Anthropic |
| **OpenAI-compatible** | A base URL, a model and a key: OpenAI, OpenRouter, a local Ollama or LM Studio, and others | That server |
| **This laptop** | A one-time download of a small model (about 1.4 GB) from Settings > AI | Nowhere: the model runs on your computer |

When a cloud provider is on, it gets only small pieces: the lines around a detail the rules could not read, your question, or the few passages an answer is written from. Never a whole document. ID numbers are masked, and ID cards, passports, bank statements and a few other private types are never sent unless you allow them. Settings > AI shows exactly what would be sent before you turn it on. Your key is kept in your system's password store.

No model ever does the arithmetic: every total, count and date comparison is computed by code.

## What leaves your computer

Nothing, unless you turn one of these on:

| Feature | What is sent, and to whom |
|---|---|
| A cloud AI provider (Settings > AI) | The small pieces described above, to the provider you chose |
| Read scans and photos (Settings > AI, off unless you turn it on and confirm) | Every scan and photo that has text, ID cards included (Sniff cannot tell what a picture shows before it is read), to the provider you chose, which reads several at once. Pictures without text stay on your computer. If the provider cannot be reached, your computer reads them |
| Google Calendar reminders | Only when you click "Add to Google Calendar" on a date: the event title, the date and the file name, to Google. Not the document text. Without Google, Sniff can save a reminder as a calendar file instead |
| First start | Sniff downloads two model files: the search model from the Ollama registry (registry.ollama.ai) and the reader for scans and photos from ModelScope (www.modelscope.cn), 54 MB in total. No documents are sent |
| Agent access (MCP) | Only if you add Sniff to an agent such as Claude Code: the snippets and facts it asks for, for the types you allow, to that agent and its model. Every call is logged |

Your index, the extracted details and the models stay in Sniff's own folder on your computer ([where](docs/INSTALL.md)).

## System requirements

- Windows 10 or 11, macOS 15 or later, or 64-bit Linux with glibc 2.35 or later (Ubuntu 22.04, Debian 12, Fedora 36 and later).
- No GPU needed. Measured on a 4-core laptop CPU: with AI off, Sniff uses about 0.2 GB of memory when idle and about 1.2 GB at most while reading a large folder. The optional "This laptop" model adds up to about 2 GB while it runs, and it stops itself after two minutes without use.
- About 550 MB of disk for the app and its search model, plus about 1.4 GB if you download the local AI model.

## How it works

| Step | What happens |
|---|---|
| Read | PDFs, Word, PowerPoint and text files are read page by page. Scans and photos go through OCR (RapidOCR, PP-OCR models) |
| Index | Text is split into passages, embedded (all-MiniLM-L6-v2) and stored with a keyword index in SQLite, so search works by meaning and by exact words |
| Sort | Keyword rules, then a small classifier, decide each document's type. When both are unsure, the local model decides if "This laptop" is on; otherwise Sniff guesses and sends the details to review |
| Extract | Rules read each type's fields next to their printed labels. With AI on, a model fills only the required fields the rules missed. Every value is checked against the page and the field's rules ([docs/FIELDS.md](docs/FIELDS.md)) |
| Answer | Questions about totals, dates and counts run as database queries in code, counting exact copies once and showing conflicts ([docs/CALCULATIONS.md](docs/CALCULATIONS.md)). Other questions get the best matching passages, and with AI on, a written answer that cites them |
| Stay fresh | Sniff watches your folders and re-reads only what changed. Renamed files keep their details; deleted files are removed |

How well each part works, measured on test documents, is in [docs/EVAL.md](docs/EVAL.md). The design is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), each AI part's models, results and limits in [docs/AI_CARD.md](docs/AI_CARD.md), and the API in [docs/openapi.json](docs/openapi.json) (or at `/docs` on a running back end).

Everything below is for developers. You do not need it to use Sniff.

## Run it with Docker

For a server or a quick look without installing anything. Put the two model files in `./models` first (`python eval/fetch_models.py all-minilm ocr-en ocr-en-dict qwen3-1.7b`), then:

```
docker compose up --build
```

Open http://localhost:4173. The compose file starts the launcher, the back end and the two model servers; the folder in `SNIFF_DOCS` (default `./data/own`) is mounted read-only at `/docs`. `SNIFF_READ_ONLY=1` makes it a public demo that can search and answer but not change anything. Details and every setting: [docs/RUNBOOK.md](docs/RUNBOOK.md).

## Run the tests

```
cd backend && uv sync --python-preference only-managed && uv run pytest -q
cd frontend && npm ci && npm run build
```

The tests use fake models, so no model server is needed. GitHub Actions runs both on every push and pull request. The evaluation (accuracy, speed, safety) has its own scripts: [docs/EVAL.md](docs/EVAL.md).

## Status

Version 0.3.2 ([release notes](https://github.com/wajih-rathore/sniff/releases/latest)). Indexing, search, types and facts with review, answers, reminders, the overview and MCP all work end to end; the Windows build is the one used most. Not built yet: gathering the documents a form asks for, plain-English watch rules, fine-tuned models, a reranker and Google Drive as a source.

- Website: https://wajih-rathore.github.io/sniff/
- Live demo (made-up documents, read-only): https://permits-modular-chancellor-charity.trycloudflare.com
- Evaluation: [course/EVALUATION_REPORT.md](course/EVALUATION_REPORT.md) and [docs/EVAL.md](docs/EVAL.md)

## Help and feedback

- Something not working? Sniff keeps logs in the `logs` folder of its data folder ([where](docs/INSTALL.md)). On Windows, press Win+R, type `%LOCALAPPDATA%\Sniff\logs` and press Enter. The back end writes `backend.log` there, and the shell writes `desktop.log`. Please [open an issue](https://github.com/wajih-rathore/sniff/issues) and attach them.
- Ideas and questions are welcome as issues too.

## Contributing

Contributions are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) explains how to send a change, and [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) how to run Sniff from source and run the tests.

## License

[MIT](LICENSE). The models Sniff downloads have their own licences: all-MiniLM-L6-v2 and the PP-OCR models are Apache-2.0, and so is the optional local chat model.

Made by Ibraheem Farooq, Wajih ur Raza and Ali Aan.
