"""The desktop entry point: the first-run download fetches only the embedding model, resumes after a dropped
connection and checks sha256; This laptop's chat model is a separate, optional download."""
import hashlib
import io
import json
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from sniff import config, desktop


class Response(io.BytesIO):
    status = 206


class Dropped(Response):
    def read(self, n=-1):  # the connection breaks after the first chunk
        if self.tell() >= desktop.CHUNK:
            raise ConnectionResetError("connection dropped")
        return super().read(n)


@pytest.fixture
def model(tmp_path, monkeypatch):
    data = os.urandom(3 * desktop.CHUNK + 5)
    monkeypatch.setattr(config, "MODELS_DIR", tmp_path)
    monkeypatch.setattr(desktop.time, "sleep", lambda s: None)
    monkeypatch.setattr(desktop, "MODELS", {"m.gguf": ("http://models.test/m", hashlib.sha256(data).hexdigest(), len(data))})
    monkeypatch.setattr(desktop, "SETUP", ["m.gguf"])
    return data


@pytest.fixture
def registry(monkeypatch):
    """Both models under their real names, with small fake contents from a fake registry. Returns the files asked for."""
    files = {name: os.urandom(desktop.CHUNK + 7) for name in desktop.MODELS}
    monkeypatch.setattr(desktop, "MODELS", {n: (f"http://models.test/{n}", hashlib.sha256(d).hexdigest(), len(d)) for n, d in files.items()})
    monkeypatch.setattr(desktop, "STATE", {"running": False, "error": None, "checking": False, "cancel": False})
    monkeypatch.setattr(desktop, "CHAT_STATE", {"running": False, "error": None, "checking": False, "cancel": False})
    asked = []

    def urlopen(req, timeout):
        asked.append(name := req.full_url.rsplit("/", 1)[1])
        return Response(files[name])

    monkeypatch.setattr(desktop.urllib.request, "urlopen", urlopen)
    return asked


def finished(client, path):
    for _ in range(500):
        if not (s := client.get(path).json())["running"]:
            return s
        time.sleep(0.01)
    raise TimeoutError(path)


def test_download_resumes_after_a_dropped_connection(model, tmp_path, monkeypatch):
    starts = []

    def urlopen(req, timeout):
        start = int(req.get_header("Range").removeprefix("bytes=").rstrip("-"))
        starts.append(start)
        return (Dropped if len(starts) == 1 else Response)(model[start:])

    monkeypatch.setattr(desktop.urllib.request, "urlopen", urlopen)
    desktop.fetch("m.gguf")
    assert starts == [0, desktop.CHUNK]  # the second request asks only for the rest
    assert (tmp_path / "m.gguf").read_bytes() == model
    assert not (tmp_path / "m.gguf.part").exists()


def test_download_with_a_wrong_checksum_is_deleted(model, tmp_path, monkeypatch):
    monkeypatch.setattr(desktop.urllib.request, "urlopen", lambda req, timeout: Response(b"x" * len(model)))
    with pytest.raises(RuntimeError, match="arrived damaged"):
        desktop.fetch("m.gguf")
    assert list(tmp_path.iterdir()) == []


def test_setup_reports_missing_models_and_no_servers(model, monkeypatch):
    monkeypatch.setattr(config, "EMBED_URL", "http://127.0.0.1:9/v1")  # port 9: nothing listens there
    s = TestClient(desktop.app).get("/setup").json()
    assert (s["servers"], s["ready"], s["running"]) == (False, False, False)
    assert s["models"] == [{"name": "m.gguf", "size": len(model), "have": 0}]


def test_first_run_fetches_the_embedding_model_and_ocr_reader_only(registry, monkeypatch):
    c = TestClient(desktop.app)
    first = ["all-minilm-l6-v2.gguf", "en_PP-OCRv5_rec_mobile.onnx", "ppocrv5_en_dict.txt"]
    assert [m["name"] for m in c.get("/setup").json()["models"]] == first
    with socket.create_server(("127.0.0.1", 0)) as embed_server:  # the embedding server answers; no chat server does
        monkeypatch.setattr(config, "EMBED_URL", f"http://127.0.0.1:{embed_server.getsockname()[1]}/v1")
        c.post("/setup/download")
        s = finished(c, "/setup")
    assert registry == first
    assert (s["ready"], s["servers"], s["error"]) == (True, True, None)  # the app opens without the chat model
    assert not (config.MODELS_DIR / desktop.CHAT).exists()


def test_this_laptops_model_is_an_optional_download(registry, llama_exe):
    c = TestClient(desktop.app)
    s = c.get("/ai/local").json()
    assert (s["name"], s["ready"], s["have"], s["running"]) == (desktop.CHAT, False, 0, False)
    assert c.get("/ai/settings").json()["local_available"] is False  # not usable yet
    assert c.put("/ai/settings", json={"provider": "local"}).status_code == 422

    c.post("/ai/local/download")
    s = finished(c, "/ai/local")
    assert registry == [desktop.CHAT]
    assert (s["ready"], s["have"], s["error"]) == (True, s["size"], None)
    ai = c.get("/ai/settings").json()
    assert ai["local_available"] is True and ai["provider"] == "local"  # the finished download switched to it


def test_progress_is_right_while_the_part_file_is_renamed(registry, monkeypatch):
    """A poll can look for the final file just before the .part is renamed to it, then find no .part either."""
    dest = config.MODELS_DIR / desktop.CHAT
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(b"done")  # the rename has happened by the time the .part is looked at
    real, first = type(dest).exists, [True]

    def exists(p):  # the first look at the final file comes just before the rename
        if p == dest and first:
            first.pop()
            return False
        return real(p)

    monkeypatch.setattr(type(dest), "exists", exists)
    assert desktop.progress(desktop.CHAT)["have"] == desktop.MODELS[desktop.CHAT][2]


def test_mcp_mode_uses_the_apps_data_and_writes_only_json_rpc_to_stdout(tmp_path):
    """`sniff-backend --mcp` as an agent starts it: frozen, without SNIFF_HOME. The MCP server runs over stdio on the
    app's data folder (config.app_home). Stdout is the MCP channel, so the refusal (MCP is off) is logged to stderr only."""
    msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "list_documents", "arguments": {}}}]
    env = {k: v for k, v in os.environ.items() if not k.startswith("SNIFF_")} \
        | {"HOME": str(tmp_path), "LOCALAPPDATA": str(tmp_path), "XDG_DATA_HOME": str(tmp_path)}
    # mcp's stdio module is imported before faking sys.frozen: on Windows it loads pywin32, which looks for its DLL where
    # a real PyInstaller build keeps it once sys.frozen is set (the real build bundles it with PyInstaller's pywin32 hook)
    frozen = ("import runpy, sys; import mcp.server.stdio; sys.frozen = True; "
              "runpy.run_module('sniff.desktop', run_name='__main__')")
    p = subprocess.Popen([sys.executable, "-c", frozen, "--mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True, env=env, cwd=Path(desktop.__file__).parents[1])
    timer = threading.Timer(60, p.kill)  # a hung server fails the test instead of blocking it
    timer.daemon = True
    timer.start()
    p.stdin.write("".join(json.dumps(m) + "\n" for m in msgs))
    p.stdin.flush()
    replies = [json.loads(p.stdout.readline()) for _ in range(2)]  # read before closing stdin: EOF ends the server
    p.stdin.close()
    assert p.wait(30) == 0 and p.stdout.read() == ""
    assert [r["id"] for r in replies] == [1, 2] and "turned off" in replies[1]["result"]["content"][0]["text"]
    assert "turned off" in p.stderr.read()
    assert (config.app_home(env=env) / "data" / "mcp_access.log").exists()


def test_the_first_run_download_starts_by_itself(model, monkeypatch):
    fetched = []
    monkeypatch.setattr(desktop, "fetch", lambda name, state: fetched.append(name))
    desktop.first_run()
    assert wait_for_download() and fetched == desktop.SETUP
    for name in desktop.SETUP:
        (desktop.config.MODELS_DIR / name).write_bytes(b"x")
    fetched.clear()
    desktop.first_run()  # everything on disk: nothing to fetch
    assert fetched == []


def wait_for_download(seconds=5):
    end = time.time() + seconds
    while desktop.STATE["running"] and time.time() < end:
        time.sleep(0.01)
    return not desktop.STATE["running"]


def test_an_offline_download_says_so_in_plain_words(model, monkeypatch):
    def offline(req, timeout):
        raise OSError("[Errno 11001] getaddrinfo failed")
    monkeypatch.setattr(desktop.urllib.request, "urlopen", offline)
    monkeypatch.setattr(desktop.time, "sleep", lambda s: (_ for _ in ()).throw(KeyboardInterrupt))  # stop after one try
    with pytest.raises(KeyboardInterrupt):
        desktop.fetch("m.gguf")
    assert desktop.STATE["error"] == desktop.OFFLINE and "Errno" not in desktop.STATE["error"]
