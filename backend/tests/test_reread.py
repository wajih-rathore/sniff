"""Read a file again from scratch (POST /documents/{id}/reread, POST /index/reread), keeping what a person approved."""
import time

import pytest
from fastapi.testclient import TestClient

from sniff import api, config
from sniff.ingest import scan


@pytest.fixture
def client(conn):
    return TestClient(api.app)


@pytest.fixture
def bill(conn, tmp_path, drain):
    f = tmp_path / "a.txt"
    f.write_text("Electricity bill for March. Amount due 1200.")
    scan.scan(conn, tmp_path)
    drain()
    return f, conn.execute("SELECT id FROM files").fetchone()[0]


def facts(conn):
    return {r["field"]: (r["value"], r["status"]) for r in conn.execute("SELECT * FROM facts")}


def test_reread_runs_extraction_again(client, conn, bill, drain):
    f, fid = bill
    conn.execute("UPDATE files SET indexed_at='2000-01-01T00:00:00'")
    conn.execute("UPDATE facts SET value='wrong' WHERE field='amount_due'")  # as if an older reader got it wrong
    conn.commit()
    d = client.post(f"/documents/{fid}/reread").json()
    assert d["id"] == fid
    assert conn.execute("SELECT indexed_at FROM files").fetchone()[0] > "2000"  # hash was unchanged, it was read anyway
    drain()
    assert facts(conn)["amount_due"][0] != "wrong"


@pytest.mark.parametrize("status", ["corrected", "approved"])
def test_approved_and_corrected_facts_survive(client, conn, bill, drain, status):
    f, fid = bill
    fact = conn.execute("SELECT id FROM facts WHERE field='amount_due'").fetchone()[0]
    conn.execute("UPDATE facts SET value='9999.0', status=? WHERE id=?", (status, fact))
    conn.commit()
    client.post(f"/documents/{fid}/reread")
    drain()
    rows = conn.execute("SELECT id, value, status FROM facts WHERE field='amount_due'").fetchall()
    assert [tuple(r) for r in rows] == [(fact, "9999.0", status)]  # same row and id (reminders point at it), no second reading


def test_folder_reread_keeps_corrections(client, conn, bill, tmp_path, drain, monkeypatch):
    f, fid = bill
    conn.execute("UPDATE facts SET value='9999.0', status='corrected' WHERE field='amount_due'")
    conn.execute("UPDATE files SET indexed_at='2000-01-01T00:00:00'")
    conn.commit()
    monkeypatch.setattr(api.WATCHER, "watches", {str(tmp_path): None})
    assert client.post("/index/reread", json={"folder": str(tmp_path)}).json() == {"queued": 1}
    while api.STATUS.get("indexing"):
        time.sleep(.05)
    assert conn.execute("SELECT indexed_at FROM files").fetchone()[0] > "2000"
    assert facts(conn)["amount_due"] == ("9999.0", "corrected")


def test_unknown_file_and_unwatched_folder(client, tmp_path):
    assert client.post("/documents/999/reread").status_code == 404
    r = client.post("/index/reread", json={"folder": str(tmp_path)})
    assert r.status_code == 400 and "not one of the folders" in r.json()["detail"]


def test_read_only_refuses(client, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "READ_ONLY", True)
    assert client.post("/documents/1/reread").status_code == 403
    assert client.post("/index/reread", json={"folder": str(tmp_path)}).status_code == 403
