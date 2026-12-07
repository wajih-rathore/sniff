import re
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import sqlite_vec

from . import config

SCHEMA = f"""
CREATE TABLE IF NOT EXISTS files(
  id INTEGER PRIMARY KEY,
  path TEXT UNIQUE NOT NULL,
  size INTEGER, mtime REAL, sha256 TEXT,
  doc_type TEXT,
  indexed_at TEXT,
  status TEXT NOT NULL DEFAULT 'new',   -- new (found, not read yet) | indexed | error
  error TEXT,
  copy_of INTEGER,                      -- set when this path holds the same bytes as an indexed file; it has no rows of its own
  type_guessed INTEGER NOT NULL DEFAULT 0  -- 1: doc_type is the classifier's guess (scan.read_facts), not confirmed in review
);
CREATE TABLE IF NOT EXISTS chunks(
  id INTEGER PRIMARY KEY,
  file_id INTEGER NOT NULL,
  page INTEGER NOT NULL,
  text TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS chunks_file ON chunks(file_id);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(text, content='chunks', content_rowid='id');
-- page 0 is a file's name (scan.add_name), kept in names_fts: in chunks_fts it would change how page text ranks
CREATE VIRTUAL TABLE IF NOT EXISTS names_fts USING fts5(text);
-- every word in the two indexes, for the nearest word to a typo (search.close_words)
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_vocab USING fts5vocab(chunks_fts, 'row');
CREATE VIRTUAL TABLE IF NOT EXISTS names_vocab USING fts5vocab(names_fts, 'row');
CREATE TRIGGER IF NOT EXISTS chunks_ai AFTER INSERT ON chunks WHEN new.page > 0 BEGIN
  INSERT INTO chunks_fts(rowid, text) VALUES (new.id, new.text);
END;
CREATE TRIGGER IF NOT EXISTS chunks_ad AFTER DELETE ON chunks WHEN old.page > 0 BEGIN
  INSERT INTO chunks_fts(chunks_fts, rowid, text) VALUES ('delete', old.id, old.text);
END;
CREATE TRIGGER IF NOT EXISTS names_ai AFTER INSERT ON chunks WHEN new.page = 0 BEGIN
  INSERT INTO names_fts(rowid, text) VALUES (new.id, new.text);
END;
CREATE TRIGGER IF NOT EXISTS names_ad AFTER DELETE ON chunks WHEN old.page = 0 BEGIN
  DELETE FROM names_fts WHERE rowid = old.id;
END;
CREATE VIRTUAL TABLE IF NOT EXISTS chunk_vec USING vec0(chunk_id INTEGER PRIMARY KEY, embedding float[{config.EMBED_DIM}] distance_metric=cosine);
CREATE TABLE IF NOT EXISTS facts(
  id INTEGER PRIMARY KEY,
  file_id INTEGER NOT NULL,
  field TEXT NOT NULL,
  value TEXT NOT NULL,
  value_type TEXT NOT NULL,             -- date | money | text | id
  page INTEGER NOT NULL DEFAULT 1,
  verified INTEGER NOT NULL DEFAULT 0,  -- 1 if on the page, next to its field's label, and passes the field's rules
  source_text TEXT,
  status TEXT NOT NULL DEFAULT 'needs_review',  -- verified | needs_review | corrected | approved
  reason TEXT                           -- why it needs review
);
CREATE INDEX IF NOT EXISTS facts_file ON facts(file_id);
CREATE TABLE IF NOT EXISTS reminders(
  id INTEGER PRIMARY KEY,
  fact_id INTEGER NOT NULL,
  title TEXT, date TEXT,
  calendar_event_id TEXT,
  status TEXT NOT NULL,                 -- created | failed
  created_at TEXT
);
CREATE TABLE IF NOT EXISTS watched(folder TEXT PRIMARY KEY, added_at TEXT);  -- folders kept in step live; read again on restart
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);  -- JSON values, e.g. key "mcp"
CREATE TABLE IF NOT EXISTS actions(id INTEGER PRIMARY KEY, ts TEXT, kind TEXT, payload TEXT);
-- files that are searchable but whose type and facts are not read yet (scan.read_facts); a table, so a restart resumes
CREATE TABLE IF NOT EXISTS queue(
  id INTEGER PRIMARY KEY AUTOINCREMENT,  -- never reused: read_facts checks its row is still the same one
  file_id INTEGER UNIQUE NOT NULL,
  pages TEXT NOT NULL,                  -- JSON [page, text] pairs, as read in phase 1, so phase 2 does not read the file again
  boxes TEXT NOT NULL,                  -- JSON layout boxes per page, for the checks in verify.py
  added_at TEXT
);
"""

MIGRATIONS = [("files", "copy_of", "INTEGER"), ("facts", "status", "TEXT NOT NULL DEFAULT 'needs_review'"), ("facts", "reason", "TEXT"),
              ("files", "type_guessed", "INTEGER NOT NULL DEFAULT 0")]


def guessed(conn: sqlite3.Connection) -> set[int]:
    """Documents whose type is the classifier's guess, not yet confirmed by a person (approving or correcting one of
    their facts). Agents and AI providers treat them as unclassified, whatever type was guessed."""
    return {r[0] for r in conn.execute("SELECT id FROM files WHERE type_guessed")}


def connect(path=None) -> sqlite3.Connection:
    path = path or config.DB_PATH
    if str(path) != ":memory:":
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")  # the API reads while the indexer writes
    if not hasattr(conn, "enable_load_extension"):  # e.g. the Python on GitHub's macOS machines (issue #18)
        raise RuntimeError(f"This Python ({sys.executable}) cannot load SQLite extensions, and Sniff needs sqlite-vec. "
                           "Use a Python that uv installs: delete backend/.venv, then run "
                           "`uv sync --python-preference only-managed` (docs/INSTALL.md).")
    conn.enable_load_extension(True)
    sqlite_vec.load(conn)
    conn.enable_load_extension(False)
    old = conn.execute("SELECT sql FROM sqlite_master WHERE name='chunks_ai'").fetchone()
    if old and " WHEN " not in old[0]:  # made before names had their own index: SCHEMA makes the triggers again
        conn.executescript("DROP TRIGGER chunks_ai; DROP TRIGGER chunks_ad;")
    conn.executescript(SCHEMA)
    for table, column, decl in MIGRATIONS:  # databases made before these columns existed
        if column not in {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {decl}")
    return conn


def log(conn: sqlite3.Connection, kind: str, payload: str) -> None:
    conn.execute("INSERT INTO actions(ts, kind, payload) VALUES (?,?,?)", (datetime.now().isoformat(timespec="seconds"), kind, payload))


def delete_file_data(conn: sqlite3.Connection, file_id: int, keep_user: bool = False) -> None:
    """Remove a file's chunks, vectors and facts (not the file row). keep_user: leave the facts a person approved or corrected."""
    conn.execute("DELETE FROM chunk_vec WHERE chunk_id IN (SELECT id FROM chunks WHERE file_id=?)", (file_id,))
    conn.execute("DELETE FROM chunks WHERE file_id=?", (file_id,))
    conn.execute("DELETE FROM facts WHERE file_id=? AND NOT (? AND status IN ('approved', 'corrected'))", (file_id, keep_user))
    conn.execute("DELETE FROM queue WHERE file_id=?", (file_id,))


BACKUP = re.compile(r"(?<![a-z])(backups?|cop(y|ies)|old|archived?|archives|duplicates?)(?![a-z])", re.I)


def main_key(path: str) -> tuple[bool, int]:
    """Of identical files, the one whose key is lowest is the document that answers cite: a path outside folders that
    look like backups or old copies, then the shortest. "Old Bills" and "backup_2024" count; "Gold" does not."""
    return any(BACKUP.search(folder) for folder in Path(path).parent.parts), len(path)


def release(conn: sqlite3.Connection, file_id: int, keep_user: bool = False) -> int | None:
    """Free a file row's chunks, vectors and facts before it is deleted or re-indexed. If other paths hold copies of
    it, the best copy (main_key) takes over the rows (and any corrections), so the document survives. Returns its id."""
    heirs = conn.execute("SELECT id, path FROM files WHERE copy_of=? ORDER BY id", (file_id,)).fetchall()
    if not heirs:
        delete_file_data(conn, file_id, keep_user)
        return None
    heir = min(heirs, key=lambda r: main_key(r["path"]))
    conn.execute("UPDATE chunks SET file_id=? WHERE file_id=?", (heir["id"], file_id))
    conn.execute("UPDATE facts SET file_id=? WHERE file_id=?", (heir["id"], file_id))
    conn.execute("UPDATE queue SET file_id=? WHERE file_id=?", (heir["id"], file_id))
    conn.execute("UPDATE files SET copy_of=NULL WHERE id=?", (heir["id"],))
    conn.execute("UPDATE files SET copy_of=? WHERE copy_of=?", (heir["id"], file_id))
    return heir["id"]
