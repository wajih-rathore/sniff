"""Tests run without the LLM server and without downloading models: AI calls are replaced by small fakes."""
import hashlib
import os

import numpy as np
import pytest

from sniff import config, db
from sniff.ai import classify, embed, extract, server, typer

# Tests never read or write the real credential store (Credential Manager, Keychain, Secret Service): keyring's
# "fail" backend behaves like a system without one.
os.environ.setdefault("PYTHON_KEYRING_BACKEND", "keyring.backends.fail.Keyring")


def fake_vector(text: str) -> np.ndarray:
    seed = int(hashlib.md5(text.encode()).hexdigest()[:8], 16)
    v = np.random.default_rng(seed).standard_normal(config.EMBED_DIM).astype(np.float32)
    return v / np.linalg.norm(v)


@pytest.fixture(autouse=True)
def no_chat_server(monkeypatch):
    """Tests never start, or even probe, the chat model server."""
    monkeypatch.setattr(server, "ensure", lambda: None)


@pytest.fixture
def llama_exe(tmp_path, monkeypatch):
    """A llama-server program on disk (an empty file). This laptop's AI needs it and the model file, both."""
    exe = tmp_path / "llama-server"
    exe.touch()
    monkeypatch.setenv("SNIFF_LLAMA_SERVER", str(exe))
    return exe


@pytest.fixture(autouse=True)
def own_database(tmp_path, monkeypatch):
    """Model calls read the AI settings from the database: never from the developer's own, nor from SNIFF_AI. Whether
    this laptop's model is downloaded is read from an empty models folder, not the developer's."""
    monkeypatch.setattr(config, "DATA_DIR", tmp_path / "data")
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "data" / "test.db")
    monkeypatch.setattr(config, "MODELS_DIR", tmp_path / "models")
    monkeypatch.delenv("SNIFF_AI", raising=False)
    monkeypatch.delenv("ANTHROPIC_BASE_URL", raising=False)  # a developer's gateway would redirect the SDK's requests


@pytest.fixture
def conn(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path / "data")
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "data" / "test.db")
    monkeypatch.setattr(embed, "embed", lambda texts: [fake_vector(t) for t in texts])
    monkeypatch.setattr(embed, "embed_query", fake_vector)
    monkeypatch.setattr(embed, "tokens", lambda text: len(text.split()) + 2)  # no embedding server in tests
    monkeypatch.setattr(typer, "classify", lambda conn, file_id, pages: None)  # fake vectors: the fake model decides the type
    monkeypatch.setattr(typer, "guess", lambda conn, file_id: None)
    monkeypatch.setattr(classify, "classify", lambda pages: "utility_bill" if any("bill" in t.lower() for _, t in pages) else "other")
    monkeypatch.setattr(extract, "extract", lambda doc_type, pages, boxes=None, fill_gaps=True: [
        {"field": "amount_due", "value": "1200.0", "value_type": "money", "page": 1, "verified": True, "source_text": None}
    ])
    c = db.connect()
    yield c
    c.close()


VALUE_TYPES = {"date": "date", "money": "money", "id": "id"}


@pytest.fixture
def add_doc(conn):
    """Insert an indexed document with facts: add_doc(path, doc_type, {field: value}, status=..., statuses={field: status})."""
    from sniff.schemas import FIELDS

    def add(path, doc_type, facts, status="verified", statuses=None):
        fid = conn.execute("INSERT INTO files(path, doc_type, status) VALUES (?,?, 'indexed')", (path, doc_type)).lastrowid
        for field, value in facts.items():
            st = (statuses or {}).get(field, status)
            conn.execute("INSERT INTO facts(file_id, field, value, value_type, page, verified, status) VALUES (?,?,?,?,1,?,?)",
                         (fid, field, value, VALUE_TYPES.get(FIELDS[doc_type][field].kind, "text"), int(st == "verified"), st))
        conn.commit()
        return fid
    return add


@pytest.fixture
def drain(conn):
    """Read the type and facts of every queued file now, as the background worker would."""
    from sniff.ingest import scan

    def run():
        while row := conn.execute("SELECT file_id FROM queue ORDER BY id LIMIT 1").fetchone():
            scan.read_facts(conn, row["file_id"])
            conn.commit()
    return run
