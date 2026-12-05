"""This laptop's AI: a call is capped and not retried, a server that cannot start says why, and This laptop is offered
only when it can run."""
import socket

import pytest
from fastapi.testclient import TestClient

from sniff import ai_settings, api, config
from sniff.ai import llm, server
from test_ai_providers import _timeout, sent, store  # noqa: F401  the fixtures and the fake HTTP transport

REAL_ENSURE = server.ensure  # conftest replaces it with a no-op for every test
LOCAL = {"provider": "local", "base_url": "", "model": "", "allow": []}


@pytest.fixture
def local_ai(monkeypatch, llama_exe):
    """AI is set to This laptop, with the model and the program on disk, and the real ensure() runs. Nothing answers
    on the chat port, and nothing else uses it."""
    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    (config.MODELS_DIR / server.MODEL_FILE).touch()
    monkeypatch.setattr(ai_settings, "current", lambda: LOCAL)
    monkeypatch.setattr(server, "ensure", REAL_ENSURE)
    monkeypatch.setattr(server, "ready", lambda: False)
    monkeypatch.setattr(server, "_proc", None)
    monkeypatch.setattr(server.socket, "create_connection", lambda *a, **kw: (_ for _ in ()).throw(OSError("nothing listens")))
    monkeypatch.setattr(server, "STATS", {"starts": 0, "last_start_s": None, "error": None})
    monkeypatch.setattr(config, "HOME", None)  # the server's log goes to the test's data folder
    return llama_exe


class Exited:
    """A llama-server that stopped at once, having written `said` to its log."""
    returncode = 3

    def poll(self):
        return 3


def crash(monkeypatch, said=b"error: failed to load model\n"):
    def popen(args, **kw):
        kw["stderr"].write(said)
        kw["stderr"].flush()
        return Exited()
    monkeypatch.setattr(server.subprocess, "Popen", popen)


# ---------- the time limit ----------
def test_a_local_call_gives_up_after_60_seconds_without_retrying_and_says_so(sent, monkeypatch, local_ai):
    llm.client.cache_clear()
    monkeypatch.setattr(server, "ensure", lambda: None)
    sent.reply = _timeout
    try:
        assert llm.client().timeout == llm.LOCAL_TIMEOUT == 60 and llm.client().max_retries == 0
        assert llm.check() == {"ok": False, "error": "This laptop's AI did not answer within 60 seconds."}
        assert len(sent) == 1  # one try, not three
    finally:
        llm.client.cache_clear()


# ---------- a server that cannot start ----------
def test_a_missing_program_is_the_reason_in_the_test_and_is_logged_once(local_ai, monkeypatch, capsys):
    local_ai.unlink()
    first = llm.check()
    assert first["ok"] is False and "llama-server" in first["error"] and "missing" in first["error"]
    assert llm.check() == first
    assert capsys.readouterr().err.count("chat server: The AI program (llama-server) is missing") == 1  # in backend.log, not repeated


def test_a_crashed_server_says_so_with_its_last_log_line(local_ai, monkeypatch, capsys):
    crash(monkeypatch)
    why = llm.check()["error"]
    assert "stopped while starting" in why and "exit code 3" in why and "failed to load model" in why
    assert "failed to load model" in capsys.readouterr().err


def test_a_busy_port_says_so(local_ai, monkeypatch):
    crash(monkeypatch, b"couldn't bind HTTP server socket\n")
    monkeypatch.setattr(server.socket, "create_connection", lambda *a, **kw: socket.socket())  # something answers on the port
    assert "Another program is using port" in llm.check()["error"]


def test_a_server_that_is_still_loading_is_not_killed_and_says_so(local_ai, monkeypatch):
    class Loading:
        stopped = False

        def poll(self):
            return 0 if self.stopped else None

        def terminate(self):
            self.stopped = True

        def wait(self, timeout=None):
            return 0
    launched = []
    monkeypatch.setattr(server.subprocess, "Popen", lambda args, **kw: launched.append(1) or Loading())
    monkeypatch.setattr(server, "START_TIMEOUT", 0.3)
    try:
        assert "still loading" in llm.check()["error"] and "Try again" in llm.check()["error"]
        assert server.running()  # the second try waited for the same server, it did not start another
        assert len(launched) == 1
    finally:
        server.stop()


def test_the_answer_stream_sends_the_reason_not_an_exception_name(local_ai, monkeypatch):
    def failed(conn, question):
        raise server.CannotStart("The AI program (llama-server) is missing.")
        yield
    monkeypatch.setattr(api, "ask_stream", failed)
    body = TestClient(api.app).post("/ask/stream", json={"question": "what is in my files?"}).text
    assert body == 'event: error\ndata: "The AI program (llama-server) is missing."\n\n'


# ---------- This laptop is offered only when it can run ----------
def test_this_laptop_needs_the_program_and_the_model(llama_exe):
    c = TestClient(api.app)
    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    llama_exe.unlink()
    (config.MODELS_DIR / server.MODEL_FILE).touch()  # the model without the program
    s = c.get("/ai/settings").json()
    assert s["local_available"] is False and "llama-server" in s["local_problem"]
    assert "llama-server" in c.put("/ai/settings", json={"provider": "local"}).json()["detail"]
    llama_exe.touch()
    s = c.get("/ai/settings").json()
    assert s["local_available"] is True and s["local_problem"] is None


def test_a_call_that_is_not_streamed_may_take_three_minutes(monkeypatch):
    # reading a long document's facts writes the whole reply before sending a byte; the AI Test keeps the 60 s limit
    import contextlib
    from types import SimpleNamespace
    seen = []
    def create(**kw):
        seen.append(kw["timeout"])
        raise RuntimeError
    monkeypatch.setattr(llm, "client", lambda: SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create))))
    monkeypatch.setattr(llm.server, "using", contextlib.nullcontext)
    for kw in ({}, {"timeout": llm.LOCAL_TIMEOUT}):
        with contextlib.suppress(RuntimeError):
            llm.Local().chat([{"role": "user", "content": "x"}], **kw)
    assert seen == [llm.WHOLE_REPLY, llm.LOCAL_TIMEOUT]
