"""The chat model server, started on demand. Nothing starts it at launch: the first model call does, and it stops
again after SNIFF_LLM_IDLE seconds (default 120) without a call, so the 1.7B model (about 2 GB) is only in memory
while it is needed. Most documents never need it (type and fields come from rules and a small classifier).

Sniff manages only a server it started itself, on a local URL, with llama-server and the model file on disk. If
something else already answers on the chat URL (a server started by hand, the team server), it is used as it is and
never stopped. In the desktop app the back end runs inside the app's job object (Windows) or leads its own process
group (macOS, Linux), and the server it starts joins that job or group, so the server also ends when Sniff quits or
crashes (see desktop.end_with_parent); on a normal exit atexit stops it.
"""
import atexit
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlparse

import httpx
import openai

from .. import config

IDLE = float(os.environ.get("SNIFF_LLM_IDLE", "120"))  # seconds without a call before the server is stopped
MODEL_FILE = os.environ.get("SNIFF_LLM_FILE", "qwen3-1.7b-q4_k_m.gguf")
FLAGS = ["--jinja", "--reasoning-budget", "0", "-c", "8192", "--cache-ram", "512", "-np", "1"]
START_TIMEOUT = 60.0  # loading the model from a cold disk is the slow part; the screens say "up to a minute"
NO_WINDOW = 0x08000000

_lock = threading.RLock()
_proc: subprocess.Popen | None = None
_last = 0.0
_busy = 0
STATS = {"starts": 0, "last_start_s": None, "error": None}


class CannotStart(openai.APIConnectionError):
    """No chat server answers and Sniff could not start one. str(e) is a plain reason. It is a connection error, as
    when the server was simply down, so a file the facts worker was reading stays queued (ingest/scan.py)."""

    def __init__(self, reason: str):
        super().__init__(message=reason, request=httpx.Request("POST", config.LLM_URL))


def exe(platform: str = sys.platform, frozen: bool = getattr(sys, "frozen", False)) -> Path:
    """llama-server (llama-server.exe on Windows): SNIFF_LLAMA_SERVER if set; in the desktop app, next to the frozen
    back end (resources/llama); in a source checkout, models/llama, else the one on the PATH (Homebrew's llama.cpp on
    macOS, or a distro package)."""
    name = "llama-server.exe" if platform == "win32" else "llama-server"
    if env := os.environ.get("SNIFF_LLAMA_SERVER"):
        return Path(env)
    if frozen:
        return Path(sys.executable).resolve().parent.parent / "llama" / name
    local = config.MODELS_DIR / "llama" / name
    return local if local.exists() else Path(shutil.which(name) or local)


def _port() -> tuple[str, int]:
    u = urlparse(config.LLM_URL)
    return u.hostname or "127.0.0.1", u.port or 80


def missing() -> str | None:
    """Why this laptop cannot run its own chat model: the model or the llama-server program is not on disk."""
    if not (config.MODELS_DIR / MODEL_FILE).exists():
        return "This laptop's model is not downloaded."
    if not exe().exists():
        return "The AI program (llama-server) is missing, so this laptop cannot run its AI. Reinstalling Sniff puts it back."
    return None


def can_start() -> bool:
    """Sniff can start the chat server itself: the URL is on this machine and both files are there."""
    return _port()[0] in ("127.0.0.1", "localhost") and missing() is None


def ready() -> bool:
    """The chat server answers and has its model loaded (llama-server says 503 while it is still loading)."""
    host, port = _port()
    try:
        return httpx.get(f"http://{host}:{port}/health", timeout=2).status_code == 200
    except httpx.HTTPError:
        return False


def running() -> bool:
    return _proc is not None and _proc.poll() is None


def _log_file() -> Path:
    logs = Path(config.HOME, "logs") if config.HOME else config.DATA_DIR
    logs.mkdir(parents=True, exist_ok=True)
    return logs / "chat-server.log"


def _fail(reason: str):
    """Say why there is no chat server: raised to the caller, and written once to stderr (the desktop app keeps that in
    logs/backend.log; the facts worker asks again every few seconds, so a repeat is not written again)."""
    if STATS["error"] != reason:
        STATS["error"] = reason
        print(f"chat server: {reason}", file=sys.stderr, flush=True)
    raise CannotStart(reason)


def _why_stopped() -> str:
    """Why the server Sniff started is gone: another program holds its port, or it crashed (its last log line says why)."""
    host, port = _port()
    try:
        socket.create_connection((host, port), timeout=0.5).close()
        return f"Another program is using port {port}, so this laptop's AI cannot start. Close it and try again."
    except OSError:
        pass
    try:
        with open(_log_file(), "rb") as f:
            f.seek(max(0, f.seek(0, 2) - 2000))
            last = f.read().decode(errors="replace").strip().splitlines()[-1:]
    except OSError:
        last = []
    return f"This laptop's AI program stopped while starting (exit code {_proc.returncode})" + (f": {last[0][:200]}" if last else "") \
        + ". The details are in chat-server.log in the logs folder."


def ensure() -> None:
    """Make sure a chat server answers before a model call. Starts one if none answers and Sniff can. If it cannot, or it
    does not come up within START_TIMEOUT, it raises CannotStart with the reason."""
    global _proc, _last
    with _lock:
        if ready():
            STATS["error"] = None
            return
        if not can_start():
            host, port = _port()
            _fail(missing() or f"Nothing answers at {host}:{port}, and Sniff only starts a chat server on this laptop.")
        t = time.monotonic()
        if not running():
            host, port = _port()
            with open(_log_file(), "ab") as log:  # the child keeps its own handle
                _proc = subprocess.Popen([str(exe()), "-m", str(config.MODELS_DIR / MODEL_FILE), "--host", host, "--port", str(port), *FLAGS],
                                         stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                         creationflags=NO_WINDOW if sys.platform == "win32" else 0)
            STATS["starts"] += 1
            _last = time.monotonic()
            threading.Thread(target=_stopper, daemon=True, name="chat-server-stopper").start()
        while time.monotonic() - t < START_TIMEOUT and running() and not ready():
            time.sleep(0.25)
        STATS["last_start_s"] = round(time.monotonic() - t, 1)
        if not ready():  # it keeps loading if it is still running, so Try again finds it up
            _fail(f"This laptop's AI is still loading after {START_TIMEOUT:.0f} seconds. Try again in a minute." if running() else _why_stopped())
        STATS["error"] = None


def warm() -> None:
    """Load the model before the first question, so that answer does not wait the ~40 s a cold start takes. The
    launcher asks for this when it opens; a server that is already up only has its idle timer reset."""
    global _last
    with _lock:
        _last = time.monotonic()
    try:
        ensure()
    except CannotStart:
        pass  # logged by ensure(); the first question says why


@contextmanager
def using():
    """Wrap every model call: starts the server if needed, and keeps it up while the call (or a stream) runs."""
    global _busy, _last
    with _lock:
        _busy += 1  # first, so the idle stopper leaves the server alone from here on
    try:
        ensure()
        yield
    finally:
        with _lock:
            _busy -= 1
            _last = time.monotonic()


def stop() -> None:
    """Stop the server Sniff started (never one it found running)."""
    global _proc
    with _lock:
        if _proc is not None:
            if _proc.poll() is None:
                _proc.terminate()
                try:
                    _proc.wait(10)
                except subprocess.TimeoutExpired:
                    _proc.kill()
            _proc = None


def _stopper() -> None:
    me = _proc
    while _proc is me and running():
        time.sleep(min(5.0, IDLE / 4))
        with _lock:  # checked and stopped under the lock, so no call can start in between
            if _busy == 0 and time.monotonic() - _last > IDLE:
                stop()


atexit.register(stop)
