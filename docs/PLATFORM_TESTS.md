# Platform tests: Windows and macOS installers

Sniff installed from its real installers on clean GitHub-hosted Windows and macOS machines, run the way a user would run it, timed, and compared with each system's own OCR.

**Every number here was measured on a GitHub runner, not on the target laptop (an i5-8250U).** The runners are virtual machines with different CPUs, no real GPU, and noisy neighbours. Use the numbers to compare steps and versions, not to promise a time to a user.

## What was tested

| | Windows | macOS |
|---|---|---|
| Runner image | `windows-latest`: Windows Server 2025 (10.0.26100), `win25-vs2026 20261129.326.1` | `macos-15`: macOS 15.8.2, `macos15 20261130.0572.1` |
| CPU | AMD EPYC 7763 or 9V74 (it varied between runs), 4 vCPU | Apple M1 (virtual), 3 cores |
| RAM | 16 GB | 7 GB |
| Screen | 1024x768 | 1024x768 |
| v0.2.0 installer | `Sniff_0.2.0_x64-setup.exe` (NSIS), 163.5 MB | `Sniff_0.2.0_aarch64.dmg`, 218.4 MB |
| Current build | the same installers built by Release run 47565652392 from branch `course/a4` at commit `5cf0bc1`; Tauri still names them `0.1.0` (see Problems) | same |

Test documents: the 72 dev documents of `data/synth/generate.py --splits dev`, copied to `Documents\SniffTest` (Windows) and `~/Documents/SniffTest` (macOS). AI is off, so facts come from rules.

The workflow is `.github/workflows/platform-test.yml`, the measuring script `.github/platform-test/run.py`. Each installer job installs, launches, runs first-run setup, indexes, searches, asks, starts the MCP server, starts the app a second time, uninstalls, and writes `result.json`, screenshots and the app's logs as an artifact. Every phase is wrapped, so one failure still leaves the other results. A separate job runs the OCR comparison from source.

Inputs: `tag` (default `v0.2.0`) downloads the release installers; `run_id` downloads the artifacts `sniff-windows-latest` / `sniff-macos-15` of a Release run.

GitHub starts a manual run only for a workflow that is on the default branch. Until this file is merged to `main`, a push to `test/platforms` that changes `.github/platform-test/inputs.env` (it holds `TAG=` and `RUN_ID=`) starts the run instead. Delete the `push:` trigger when the workflow is on `main`.

Runs used for the tables: 47570912129, 47571804827 and 47572855925 (three runs of the same test, so a spread is shown). Earlier runs (47566439633, 47567776924) found the problems below with the test itself.

## Timings

Each cell is the median of three runs, with the lowest and highest in brackets when they differ. "Launch" is the wall-clock time from starting the app to the back end answering `GET http://127.0.0.1:8765/setup`. `servers` is the `servers` field of `GET /setup`: the embedding llama-server on port 8081 answers.

The 3 s screenshot wait is inside "Launch to `servers` true, first run". The second launch is not: it starts after the first-run steps, with models on disk.

### Windows (windows-latest)

| Step | v0.2.0 | Current build |
|---|---|---|
| Installer size (MB) | 163.5 | 163.5 |
| Silent install, `/S` (s) | 21.3 (19.3 to 22.2) | 18.1 (14.3 to 18.9) |
| Installed size on disk (MB) | 499.6 | 499.6 |
| Launch to back end answering (s) | 7.5 (7.2 to 7.5) | 7.7 (6.6 to 7.9) |
| First-run download, 54 MB (s) | 3.0 (3.0 to 5.6) | 5.1 (4.1 to 5.1) |
| Download done to embedding server up (s) | 0.0 | 0.0 |
| Launch to `servers` true, first run (s) | 14.9 (14.7 to 17.6) | 16.4 (16.1 to 17.2) |
| Folder added to first file searchable (s) | 3.1 | 2.6 (2.5 to 2.6) |
| Folder added to all 72 files searchable (s) | 80.4 (76.7 to 89.7) | 64.7 (56.9 to 75.3) |
| Folder added to all facts read, queue empty (s) | 80.4 (76.7 to 89.7) | 65.2 (56.9 to 75.3) |
| Search p50 over 30 requests (ms) | 15 (11 to 16) | 16 (10 to 16) |
| Search p95 (ms) | 32 (31 to 35) | 32 (24 to 32) |
| MCP: spawn to `initialize` reply (s) | 2.5 (2.2 to 3.1) | 1.9 (1.7 to 2.2) |
| MCP: spawn to `tools/list` reply (s) | 2.5 (2.2 to 3.1) | 1.9 (1.7 to 2.2) |
| Second launch to back end answering (s) | 3.2 (3.0 to 3.5) | 3.0 (2.9 to 3.0) |
| Second launch to `servers` true (s) | 3.3 (3.0 to 3.5) | 3.0 |
| Uninstall, `/S` (s) | 0.7 (0.6 to 0.7) | 0.6 (0.6 to 0.9) |

Installed to `%LOCALAPPDATA%\Sniff` (a per-user install; `Sniff.exe`, `backend\sniff-backend.exe`, `llama\llama-server.exe`). The app's data, models and logs live in the same folder.

The current build indexed the 72 documents faster than v0.2.0 on Windows in all three runs (about 20 percent). On macOS the two are the same. This test did not find the cause.

### macOS (macos-15, Apple Silicon)

| Step | v0.2.0 | Current build |
|---|---|---|
| Installer size (MB) | 218.4 | 218.4 |
| Install: attach, copy to /Applications, `xattr -cr`, detach (s) | 6.7 (4.3 to 10.0) | 4.1 (3.8 to 6.1) |
| Installed size on disk (MB) | 464.3 | 464.3 |
| Launch to back end answering (s) | 4.1 (3.4 to 4.6) | 3.5 (3.1 to 4.9) |
| First-run download, 54 MB (s) | 4.3 (4.2 to 7.2) | 4.3 |
| Download done to embedding server up (s) | 23.1 (19.8 to 27.1) | 20.0 (17.2 to 22.4) |
| Launch to `servers` true, first run (s) | 34.7 (30.8 to 42.4) | 31.1 (27.8 to 35.0) |
| Folder added to first file searchable (s) | 2.9 (2.8 to 3.1) | 2.9 (2.8 to 3.1) |
| Folder added to all 72 files searchable (s) | 144.9 (129.2 to 148.1) | 142.2 (141.5 to 162.8) |
| Folder added to all facts read, queue empty (s) | 144.9 (129.2 to 148.1) | 142.2 (141.5 to 162.8) |
| Search p50 over 30 requests (ms) | 63 (56 to 76) | 86 (68 to 115) |
| Search p95 (ms) | 131 (103 to 167) | 183 (107 to 306) |
| MCP: spawn to `initialize` reply (s) | 1.7 (1.5 to 1.7) | 3.0 (2.1 to 3.2) |
| MCP: spawn to `tools/list` reply (s) | 1.7 (1.5 to 1.7) | 3.0 (2.1 to 3.2) |
| Second launch to back end answering (s) | 3.5 (3.4 to 3.6) | 3.7 (3.5 to 3.9) |
| Second launch to `servers` true (s) | 3.5 (3.4 to 3.6) | 3.7 (3.5 to 3.9) |
| Uninstall: quit, delete the .app (s) | 0.1 | 0.1 |

Installed to `/Applications/Sniff.app`; data in `~/Library/Application Support/Sniff`.

### What worked, on both systems and both builds

- The first-run screen appeared, the 54 MB download finished (embedding model, OCR reader, OCR dictionary) with no errors, and `servers` turned true.
- All 72 files became searchable with 0 errors. For this set (rules only) `searchable` and `read` reach 72 at the same moment.
- All 10 queries returned 10 hits each ("electricity bill", "passport", "fee voucher", "receipt", "insurance", "warranty", "tenancy agreement", "certificate", "due date", "bank statement"). Windows' top hit for "electricity bill" was "Northern Electric, utility bill, Jun 2025".
- `POST /ask` with AI off, "How much was my electricity bill?", answered in 10 to 30 ms with route `facts`: `14,473 (9f5d83e4.pdf), from the newest document (2025-07).`
- `sniff-backend --mcp` answered `initialize` and `tools/list` over stdio with 3 tools: `search_documents`, `ask`, `list_documents`.
- Stopping the app (Windows: ending `Sniff.exe` alone; macOS: Quit) left no `sniff-backend` or `llama-server` running.
- Screenshots could be captured on both runners (PowerShell on Windows, `screencapture -x` on macOS). The Windows desktop also shows an unrelated runner dialog about a paging file.

Screenshots (v0.2.0, first run of the last run set):

| | Windows | macOS |
|---|---|---|
| Right after launch | ![](img/platform/windows-01-launch.png) | ![](img/platform/macos-01-launch.png) |
| Setup finished | ![](img/platform/windows-02-setup-done.png) | ![](img/platform/macos-02-setup-done.png) |
| After indexing | ![](img/platform/windows-03-indexed.png) | ![](img/platform/macos-03-indexed.png) |

### What an uninstall leaves behind

| | Left behind |
|---|---|
| Windows (`uninstall.exe /S`) | `%LOCALAPPDATA%\Sniff` 53 MB (`models` 51 MB, `data` 1.8 MB, `logs`) and `%LOCALAPPDATA%\pk.edu.nu.sniff` 8.7 MB (the WebView2 cache `EBWebView`). The program folder was removed, and no Start menu, user Desktop or `HKCU` Run/Uninstall entry was left (the all-users Desktop was not scanned). |
| macOS (delete the .app) | `~/Library/Application Support/Sniff` 53 MB (`models` 51 MB, `data` 1.8 MB), `~/Library/WebKit/pk.edu.nu.sniff` 0.3 MB, `~/Library/Caches/pk.edu.nu.sniff` 0.1 MB. No login item or LaunchAgent. |

The Windows installer hook keeps user data on a silent uninstall unless `/DELETEAPPDATA` is given; that is by design (`desktop/src-tauri/installer-hooks.nsh`). I did not test `/DELETEAPPDATA`.

## Built-in OS OCR against Sniff's OCR

`eval/run_ocr.py --limit 40` on the synthetic test split (scans and phone photos with known text), from source on each runner. n = 40 pages (12 photos, 28 scanned PDFs), the same 40 on both systems. RapidOCR is Sniff's reader (`sniff.ingest.ocr`, PP-OCRv5 English). CER is the character error rate after lower-casing and normalising spaces; lower is better. ms is per page.

| Runner | Engine | CER | Median CER | Word recall | ms p50 | ms p95 |
|---|---|---|---|---|---|---|
| Windows | RapidOCR (Sniff) | 0.139 | 0.094 | 0.958 | 1588 (1588 to 1794) | 2248 (2248 to 2851) |
| Windows | Windows OCR (`winocr`, en) | 0.441 | 0.442 | 0.841 | 209 (209 to 235) | 363 (363 to 377) |
| macOS | RapidOCR (Sniff) | 0.139 | 0.094 | 0.958 | 2887 (2887 to 3933) | 5057 (5057 to 5980) |
| macOS | Apple Vision (accurate, `ocrmac`) | 0.367 | 0.344 | 0.917 | 1949 (1949 to 2651) | 2658 (2658 to 3997) |

Median CER, word recall and the per-format split come from `.github/platform-test/ocr_pages.py`, which runs the same 40 pages page by page. CER, recall and medians are identical in every run (the pages and engines are deterministic); latency shows the last run with the range over the three runs. Per page, the OS engine was worse than RapidOCR by more than 0.2 CER on 27 of 40 pages on Windows and 19 of 40 on macOS, and better on none.

By format (CER, word recall):

| Runner | Engine | Photos (12) | Scanned PDFs (28) |
|---|---|---|---|
| Windows | RapidOCR | 0.163, 0.897 | 0.129, 0.985 |
| Windows | Windows OCR | 0.546, 0.613 | 0.396, 0.939 |
| macOS | RapidOCR | 0.162, 0.898 | 0.130, 0.984 |
| macOS | Apple Vision | 0.424, 0.819 | 0.343, 0.958 |

How to read this:

- CER depends on reading order, not only on wrong characters. RapidOCR's own worst pages are of this kind: a passport scan with CER 0.419 has every word, but labels first and values after, where the ground truth has "label value" per line (`ocr_failures.json`). I did not inspect the OS engines' texts page by page. The word recall column ignores order: Windows OCR finds 84 percent of the true words against RapidOCR's 96 percent, and only 61 percent on the phone photos; Apple Vision finds 92 percent.
- Windows OCR is about 8 times faster than RapidOCR here (209 against 1588 ms per page). Apple Vision is about 1.5 times faster. Both are on virtual machines with no GPU.
- Windows needed no extra step: the English OCR language (`Language.OCR~~~en-US~0.0.1.0`) is already installed on `windows-latest`.
- The data is synthetic documents with rendered noise, 40 pages. It says nothing yet about real scans.

Product path, `SNIFF_OCR=system` (`sniff.ingest.ocr.read()` on one phone photo of a letter, warm): works on both systems.

| | Sniff's OCR | `SNIFF_OCR=system` |
|---|---|---|
| Windows | 886 ms, 7 lines, text correct | 145 ms, 8 lines, "all" read as "an", "during" as "dunng", a stray `'i` before "With love." |
| macOS | 1978 ms, 7 lines, text correct | 1714 ms, 7 lines, "I hope" read as "Thope", "well." as "well:", two lines merged |

(`product-system.json` in the OCR artifacts.) The default of keeping Sniff's own OCR on is supported by these numbers.

## Problems found

Severity: High blocks a normal user, Medium hurts a normal user, Low is a nuisance or only affects developers.

1. **macOS first launch will probably be blocked by Gatekeeper (High, not reproduced with a real download).** `spctl -a -vv /Applications/Sniff.app` says `rejected`. `codesign -dvv` shows `Signature=adhoc`, `TeamIdentifier=not set`: the app is ad-hoc signed, not signed with a Developer ID and not notarized. This test removed the quarantine flag with `xattr -cr`, as the brief said, so it hides this. A user who downloads the .dmg in a browser gets the quarantine flag and, on current macOS, a "cannot be opened" dialog until they use the Privacy and Security settings. Evidence: `installer.gatekeeper` and `installer.signature` in `platform-macos-15-*/result.json`; `mac-diagnostics.txt` of run 47567776924.
2. **Windows installer is not Authenticode-signed (Medium).** `Get-AuthenticodeSignature` on `Sniff_0.2.0_x64-setup.exe` returns `NotSigned` (`installer.signature` in `platform-windows-latest-*/result.json`). A downloaded installer will show a SmartScreen warning ("Windows protected your PC"). Not tested with a browser-downloaded file.
3. **`eval/fetch_models.py` loops for ever on a fresh clone (Low, developer tooling).** It opens `models/<name>.part` without creating `models/`, so the `FileNotFoundError` is caught as a network error and retried every 10 s. Steps: fresh checkout, `cd backend && uv sync && uv run python ../eval/fetch_models.py ocr-en ocr-en-dict`. Evidence: log of run 47566439633, job `ocr (macos-15)`, step "Back end, OCR models and the test split": `en_PP-OCRv5_rec_mobile.onnx: FileNotFoundError: [Errno 2] No such file or directory: '.../models/en_PP-OCRv5_rec_mobile.onnx.part'; retrying in 10 s` repeated until the 45-minute limit. Workaround in the workflow: `mkdir -p ../models`. The app's own first-run download (`desktop.py`) creates the folder and is not affected.
4. **`data/synth/generate.py --splits test` exits with an error (Low, developer tooling).** It writes the files, then `self_check` asserts `65 <= len(dev) <= 85`, which fails because dev was not built: `AssertionError: (0, 378)` at `generate.py:2731`. Reproduced locally. `eval/run_ocr.py`'s docs imply the test split alone is enough. The workflow builds both splits.
5. **Macs: the embedding server takes 17 to 27 s to come up after the first download (Low to Medium).** On Windows `servers` is true the moment the download is done; on macOS it took 17 to 27 s, and the second launch took 3.5 s from start to `servers` true. `embed-server.log` shows llama-server listening about 2.6 s after it starts, so the rest is before that. I did not find the cause; first-run code-signature checks on the freshly copied `llama-server` are a guess. A user sees the first-run screen for about 30 s after pressing Download.
6. **Indexing 72 documents takes 65 to 145 s on these runners (informational, Medium on a slow laptop).** Windows 4 vCPU: 80 s (v0.2.0) and 65 s (current). macOS 3 cores: about 143 s. The first file is searchable after about 3 s, so search works while reading continues. The target i5-8250U (4 cores, 8 threads) is probably in the Windows range or slower; that is a guess, not measured.
7. **`/ask` answer names the file by its hash (Low).** `14,473 (9f5d83e4.pdf), from the newest document (2025-07).` Search results use readable titles ("Northern Electric, utility bill, Jun 2025"); the answer text does not, and has no currency or provider. Evidence: `search.ask.answer` in any `result.json`.
8. **The current build is labelled 0.1.0 (Low, check before merging).** `course/a4` does not contain `chore(release): version 0.2.0`: `desktop/src-tauri/tauri.conf.json` still says `0.1.0`, so the installers from Release run 47565652392 are `Sniff_0.1.0_*`. A build from this branch would look older than the published v0.2.0.
9. **Silent uninstall on Windows leaves 62 MB (informational).** 53 MB of models and data are kept by design, and 8.7 MB of WebView2 cache stays in `%LOCALAPPDATA%\pk.edu.nu.sniff`. The installer hook removes only the `Sniff` folders, so `/DELETEAPPDATA` would still leave the WebView2 folder (not tested).

Test-environment notes, not product problems:

- On macOS, `open -a Sniff` straight after `cp -R` failed with `Unable to find application named 'Sniff'` in the first four Mac jobs and worked in the last four (Launch Services had not yet registered the copied app). The test registers the app with `lsregister -f` and retries. A user who drags the app in with Finder is not affected.
- `generate.py` and `winocr`/`ocrmac` installs happen with `uv` on the runner and are not timed.

## What was not tested

- The target laptop (i5-8250U) and any Intel Mac (`Sniff_0.2.0_x64.dmg` and the Intel build were not run), Linux (AppImage, .deb).
- A browser-downloaded installer: SmartScreen and Gatekeeper dialogs, which need the quarantine flag or Mark of the Web and a person to click.
- Clicking through the UI. Screenshots show the screens; no search, ask or settings interaction was driven through the window. The global shortcut, tray menu and autostart were not exercised.
- AI features: the "This laptop" chat model download (1.36 GB), the model server, and AI-on indexing.
- Real documents; the OCR hard set (`--set hard`).
- `/DELETEAPPDATA`, upgrade over an existing install, and a second user account.
