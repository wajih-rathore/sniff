"""This laptop's model download: it can be cancelled and resumed, says when it is checking the file, and switches
Settings > AI to This laptop when it is done."""
import hashlib
import os
import threading

import pytest
from fastapi.testclient import TestClient

from sniff import config, desktop
from test_desktop import Response, finished


@pytest.fixture
def chat_download(monkeypatch, llama_exe):
    """The chat model as a small fake download that waits at the gate. The fake registry honours Range, as the real one does."""
    data = os.urandom(3 * desktop.CHUNK + 5)
    monkeypatch.setattr(desktop, "MODELS", {desktop.CHAT: ("http://models.test/m", hashlib.sha256(data).hexdigest(), len(data))})
    monkeypatch.setattr(desktop, "CHAT_STATE", {"running": False, "error": None, "checking": False, "cancel": False})
    gate, starts = threading.Event(), []

    def urlopen(req, timeout):
        gate.wait(5)
        starts.append(start := int(req.get_header("Range").removeprefix("bytes=").rstrip("-")))
        return Response(data[start:])
    monkeypatch.setattr(desktop.urllib.request, "urlopen", urlopen)
    return gate, starts


def test_cancel_stops_the_download_keeps_the_part_file_and_the_next_download_resumes(chat_download):
    gate, starts = chat_download
    c = TestClient(desktop.app)
    c.post("/ai/local/download")
    assert c.post("/ai/local/cancel").json()["running"] is True  # it stops once it reaches the next chunk
    gate.set()
    s = finished(c, "/ai/local")
    part = config.MODELS_DIR / (desktop.CHAT + ".part")
    assert (s["ready"], s["error"], s["cancel"]) == (False, None, False)  # stopped, not failed
    assert part.stat().st_size == desktop.CHUNK == s["have"]  # the first chunk stays
    assert c.get("/ai/settings").json()["provider"] == "off"

    c.post("/ai/local/download")
    s = finished(c, "/ai/local")
    assert starts == [0, desktop.CHUNK] and s["ready"] is True and not part.exists()


def test_cancel_with_nothing_running_does_not_stop_the_next_download(chat_download):
    gate, _ = chat_download
    gate.set()
    c = TestClient(desktop.app)
    assert c.post("/ai/local/cancel").json()["running"] is False
    c.post("/ai/local/download")
    assert finished(c, "/ai/local")["ready"] is True


def test_the_checksum_is_reported_while_it_runs(chat_download, monkeypatch):
    gate, _ = chat_download
    gate.set()
    seen, real = [], hashlib.sha256

    class Spy:
        def __init__(self):
            self.h = real()

        def update(self, b):
            seen.append(desktop.CHAT_STATE["checking"])
            self.h.update(b)

        def hexdigest(self):
            return self.h.hexdigest()
    monkeypatch.setattr(desktop.hashlib, "sha256", Spy)
    desktop.fetch(desktop.CHAT, desktop.CHAT_STATE)
    assert seen and all(seen)
    assert TestClient(desktop.app).get("/ai/local").json()["checking"] is False  # and it says so once it is done


def test_a_finished_download_switches_to_this_laptop_and_keeps_the_other_settings(chat_download):
    gate, _ = chat_download
    gate.set()
    c = TestClient(desktop.app)
    c.put("/ai/settings", json={"provider": "openai", "base_url": "https://llm.example.test/v1", "model": "m", "allow": ["other"]})
    c.post("/ai/local/download")
    finished(c, "/ai/local")
    s = c.get("/ai/settings").json()
    assert (s["provider"], s["base_url"], s["allow"]) == ("local", "https://llm.example.test/v1", ["other"])
