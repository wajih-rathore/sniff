"""Only Sniff's own window can read the local API; other websites and DNS-rebinding hosts cannot."""
import pytest
from fastapi.testclient import TestClient

from sniff import api


@pytest.mark.parametrize("origin", ["http://tauri.localhost", "tauri://localhost", "http://localhost:5173", "http://127.0.0.1:4173"])
def test_sniffs_own_window_may_read(origin):
    r = TestClient(api.app).options("/search", headers={"Origin": origin, "Access-Control-Request-Method": "GET"})
    assert r.headers.get("access-control-allow-origin") == origin


@pytest.mark.parametrize("origin", ["https://evil.example", "http://localhost.evil.example", "null"])
def test_other_websites_get_no_cors(origin):
    r = TestClient(api.app).options("/search", headers={"Origin": origin, "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in r.headers


def test_a_rebinding_host_name_is_refused():
    assert TestClient(api.app, base_url="http://evil.example:8765").get("/setup").status_code == 400
    assert TestClient(api.app, base_url="http://127.0.0.1:8765").get("/docs").status_code == 200


def test_a_read_only_demo_answers_questions_but_changes_nothing(monkeypatch, conn):
    from sniff import config
    monkeypatch.setattr(config, "READ_ONLY", True)
    c = TestClient(api.app)
    for method, path, body in [("post", "/index", {"folder": "/"}), ("post", "/open", {"file_id": 1}),
                               ("put", "/ai/settings", {"provider": "off"}), ("post", "/setup/download", None),
                               ("patch", "/facts/1", {"value": "x"}), ("delete", "/watch", None)]:
        assert c.request(method.upper(), path, json=body).status_code == 403, path
    assert c.post("/ask", json={"question": "anything"}).status_code == 200
    assert c.get("/overview").status_code == 200
