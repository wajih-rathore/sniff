"""Entry point of the desktop build (frozen with PyInstaller): the API on 127.0.0.1, plus the model downloads.

The desktop app (desktop/src-tauri) starts this with SNIFF_HOME set, and starts the embedding llama-server once its
model file is on disk. The first run downloads that file and the OCR text reader (8 MB): search, types and facts need
nothing else (the other OCR models ship inside the back end). The download screen (frontend/src/views/Setup.tsx) reads GET /setup and starts
POST /setup/download. The chat model for Settings > AI > This laptop is optional: GET /ai/local reports it and
POST /ai/local/download fetches it (POST /ai/local/cancel stops it; the .part file stays for a resume). The chat model server is started by this back end only when a model call needs
it (ai/server.py). Imports are absolute so PyInstaller can run this file as the main script.
"""
import hashlib
import http.client
import os
import signal
import socket
import sys
import threading
import time
import urllib.request
from contextlib import closing
from urllib.parse import urlparse

import uvicorn

from sniff import ai_settings, config, db
from sniff.api import app

PORT = 8765  # same as desktop/src-tauri/src/main.rs and frontend/src/api.ts
OLLAMA = "https://registry.ollama.ai/v2/library"
RAPIDOCR = "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0"  # where RapidOCR itself fetches its models
# file name in MODELS_DIR: (url, sha256, size). The two models the app can run, from the same source as eval/fetch_models.py.
MODELS = {
    "all-minilm-l6-v2.gguf": (f"{OLLAMA}/all-minilm/blobs/sha256:797b70c4edf85907fe0a49eb85811256f65fa0f7bf52166b147fd16be2be4662",
                              "797b70c4edf85907fe0a49eb85811256f65fa0f7bf52166b147fd16be2be4662", 45949216),
    "qwen3-1.7b-q4_k_m.gguf": (f"{OLLAMA}/qwen3/blobs/sha256:3d0b790534fe4b79525fc3692950408dca41171676ed7e21db57af5c65ef6ab6",
                               "3d0b790534fe4b79525fc3692950408dca41171676ed7e21db57af5c65ef6ab6", 1359279776),
    # PP-OCRv5's English text reader (ingest/ocr.py): keeps the spaces between words that the bundled one drops
    "en_PP-OCRv5_rec_mobile.onnx": (f"{RAPIDOCR}/onnx/PP-OCRv5/rec/en_PP-OCRv5_rec_mobile.onnx",
                                    "c3461add59bb4323ecba96a492ab75e06dda42467c9e3d0c18db5d1d21924be8", 7872351),
    "ppocrv5_en_dict.txt": (f"{RAPIDOCR}/paddle/PP-OCRv5/rec/en_PP-OCRv5_rec_mobile/ppocrv5_en_dict.txt",
                            "e025a66d31f327ba0c232e03f407ae8d105e1e709e7ccb3f408aa778c24e70d6", 1416),
}
# the first run: the embedding model search needs, and the OCR text reader (without it OCR uses the bundled older one)
SETUP = ["all-minilm-l6-v2.gguf", "en_PP-OCRv5_rec_mobile.onnx", "ppocrv5_en_dict.txt"]
CHAT = "qwen3-1.7b-q4_k_m.gguf"  # optional: This laptop's chat model (server.MODEL_FILE)
CHUNK = 1 << 20
OFFLINE = ("Sniff cannot reach the download right now. Check that this computer is online. It tries again in 10 "
           "seconds and keeps what it already has.")
# running; error: the back end's words; checking: all bytes are here and the sha256 is being checked (about 40 s on a slow
# disk); cancel: the screen asked to stop
STATE = {"running": False, "error": None, "checking": False, "cancel": False}  # the first-run download
CHAT_STATE = {"running": False, "error": None, "checking": False, "cancel": False}  # the chat model's download


class Cancelled(Exception):
    """The person pressed Cancel. Not an error: the .part file stays, so Download resumes where it stopped."""


def fetch(name: str, state: dict = STATE) -> None:
    """Download one model, resuming its .part file with an HTTP Range request. The file gets its final name only
    after its sha256 matches."""
    url, digest, size = MODELS[name]
    dest, part = config.MODELS_DIR / name, config.MODELS_DIR / (name + ".part")
    if dest.exists():
        return
    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    while (have := part.stat().st_size if part.exists() else 0) < size:
        req = urllib.request.Request(url, headers={"Range": f"bytes={have}-", "User-Agent": "sniff"})
        try:
            # the timeout is the stall check: no byte for 60 s means reconnect and resume
            with urllib.request.urlopen(req, timeout=60) as r, open(part, "ab" if r.status == 206 else "wb") as f:
                while b := r.read(CHUNK):
                    f.write(b)
                    state["error"] = None
                    if state.get("cancel"):
                        raise Cancelled
        except (OSError, http.client.HTTPException) as e:  # dropped or stalled connection: show it, wait, resume
            print(f"download {name}: {type(e).__name__}: {e}", file=sys.stderr, flush=True)  # the details, in the log
            state["error"] = OFFLINE
            for _ in range(10):  # wait 10 s, but not through a Cancel
                if state.get("cancel"):
                    raise Cancelled
                time.sleep(1)
    h = hashlib.sha256()
    state["checking"] = True  # the screen says "Checking the download…" instead of sitting on 100%
    try:
        with open(part, "rb") as f:
            while b := f.read(CHUNK):
                if state.get("cancel"):
                    raise Cancelled
                h.update(b)
    finally:
        state["checking"] = False
    if h.hexdigest() != digest:
        part.unlink()
        print(f"download {name}: sha256 {h.hexdigest()}, expected {digest}", file=sys.stderr, flush=True)
        raise RuntimeError("The download arrived damaged, so Sniff deleted it. Press Download to try again.")
    part.rename(dest)


def download(names: list[str], state: dict, then=None) -> None:
    """then: runs once every file has arrived."""
    try:
        for name in names:
            fetch(name, state)
        if then:
            then()
    except Cancelled:
        state["error"] = None
    except Exception as e:
        state["error"] = str(e)
    finally:
        state.update(running=False, cancel=False)


def start(names: list[str], state: dict, then=None) -> None:
    if not state["running"]:
        state.update(running=True, error=None, cancel=False)
        threading.Thread(target=download, args=(names, state, then), daemon=True).start()


def use_local() -> None:
    """The chat model has arrived: switch Settings > AI to This laptop (the other settings stay), so nobody has to pick it by hand."""
    with closing(db.connect()) as conn:
        s = ai_settings.load(conn)
        ai_settings.save(conn, "local", s["base_url"], "", s["allow"])


def progress(name: str) -> dict:
    dest, part, size = config.MODELS_DIR / name, config.MODELS_DIR / (name + ".part"), MODELS[name][2]
    if dest.exists():
        return {"name": name, "size": size, "have": size}
    try:
        have = part.stat().st_size
    except FileNotFoundError:  # not started, or the .part was renamed to its final name since the check above
        have = size if dest.exists() else 0
    return {"name": name, "size": size, "have": have}


def answers(url: str) -> bool:
    """Something listens on the URL's port. A TCP connect only, so it sends the model server no request."""
    u = urlparse(url)
    try:
        socket.create_connection((u.hostname, u.port), timeout=0.5).close()
        return True
    except OSError:
        return False


@app.get("/setup")
def setup():
    """servers: the embedding server answers, so Sniff can index and search. The chat server is not waited for: it is
    optional, and starts on the first model call."""
    state = dict(STATE)  # read before the files: once a download has stopped, its files are final
    return {"servers": answers(config.EMBED_URL), "ready": all((config.MODELS_DIR / n).exists() for n in SETUP),
            "folder": str(config.MODELS_DIR), "models": [progress(n) for n in SETUP], **state}


@app.post("/setup/download")
def start_download():
    start(SETUP, STATE)
    return setup()


@app.get("/ai/local")
def local_model():
    """This laptop's chat model: its download progress, and ready once the file is on disk (Settings > AI then offers
    This laptop)."""
    state = dict(CHAT_STATE)  # read before the files, as in setup()
    return {**progress(CHAT), "ready": (config.MODELS_DIR / CHAT).exists(), **state}


@app.post("/ai/local/download")
def start_local_download():
    start([CHAT], CHAT_STATE, use_local)
    return local_model()


@app.post("/ai/local/cancel")
def cancel_local_download():
    """Stop the chat model's download. The thread stops after the chunk it is on and keeps the .part file."""
    if CHAT_STATE["running"]:
        CHAT_STATE["cancel"] = True
    return local_model()


def check() -> None:
    """`sniff-backend.exe --check`: the frozen build loads OCR, PDF and vector search. It needs no model server."""
    import pymupdf

    from sniff import db
    from sniff.ingest import ocr

    doc = pymupdf.open()
    doc.new_page().insert_text((40, 80), "Sniff check 2026", fontsize=36)
    text = ocr.image_bytes(doc[0].get_pixmap(dpi=100).tobytes("png"))
    vec = db.connect(":memory:").execute("SELECT vec_version()").fetchone()[0]
    print(f"OCR read {text!r}; sqlite-vec {vec}")


def first_run() -> None:
    """Start the first-run download as soon as the back end starts, so the setup screen shows progress at once instead
    of waiting for a press (its Download button stays for a resume after an error)."""
    if not all((config.MODELS_DIR / n).exists() for n in SETUP):
        start(SETUP, STATE)


def end_with_parent(poll: float = 2.0) -> None:
    """macOS and Linux: the desktop app starts this back end as the leader of its own process group, and the chat
    server started here stays in that group. The app stops the group when it quits; if the app dies without doing so
    (a crash, SIGKILL), we are handed to another parent, and this ends the group. Windows uses a job object instead."""
    parent = os.getppid()
    while os.getppid() == parent:
        time.sleep(poll)
    os.killpg(os.getpgrp(), signal.SIGTERM)


if __name__ == "__main__":
    # only when we lead our own process group (the app starts us so): the signal then reaches no one else's processes
    if os.name == "posix" and config.HOME and os.getpgrp() == os.getpid():
        threading.Thread(target=end_with_parent, daemon=True, name="end-with-parent").start()
    if "--mcp" in sys.argv:  # `sniff-backend --mcp`: the MCP server for Claude Code and other agents, on the app's data
        from sniff.mcp_server import mcp  # stdout is the MCP channel: its logging goes to stderr

        mcp.run(transport="stdio")
    else:
        if "--check" in sys.argv:
            check()
        else:
            first_run()
            uvicorn.run(app, host="127.0.0.1", port=PORT)
