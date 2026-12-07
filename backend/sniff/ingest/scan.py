"""Index a folder and keep the index in step with the disk: new, changed, renamed and deleted files."""
import ctypes
import hashlib
import json
import os
import re
import sqlite3
import sys
import threading
import time
from collections import Counter, deque
from datetime import datetime
from pathlib import Path

import openai

from .. import config, db
from ..ai import classify, embed, extract, typer
from ..schemas import FACT_MODELS
from ..titles import type_name
from . import ocr, readers


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def iter_files(folder: Path):
    for p in folder.rglob("*"):
        if p.is_file() and p.suffix.lower() in config.SUPPORTED and not p.name.startswith(("~$", "._")):  # Office lock files, macOS resource forks
            yield p.resolve()


LOCK = threading.Lock()  # one scan at a time, whether it comes from /index or the watcher; the second one waits
# FILE_ATTRIBUTE_OFFLINE, _RECALL_ON_OPEN, _RECALL_ON_DATA_ACCESS: a OneDrive file kept only online. Opening it, even to
# check a PDF for text, makes Windows download it, so it is found by name and left unread until it is on this PC
ONLINE_ONLY = 0x1000 | 0x40000 | 0x400000
ONLINE_ONLY_ERROR = "Only in OneDrive, not on this PC. Right-click it and choose 'Always keep on this device' for Sniff to read it."
RETRY_AFTER = 30.0  # seconds before files another program held open are tried again
_retries: dict[str, threading.Timer] = {}  # folder -> its pending retry, so they do not pile up
RESUMED = threading.Event()  # cleared while the user has paused reading (POST /index/pause): scans and the facts worker wait
RESUMED.set()


def scan(conn: sqlite3.Connection, folder, ai: bool = True, status: dict | None = None, force: bool = False) -> dict:
    """Bring the index for `folder` up to date. Returns counts of what happened. force: read every file again from
    scratch even if its hash is unchanged; facts a person approved or corrected are kept."""
    with LOCK:
        return _scan(conn, folder, ai, status, force)


def reread(conn: sqlite3.Connection, file_id: int, ai: bool = True) -> None:
    """Read one indexed file again from scratch (phase 1 now, its type and facts again from the queue)."""
    with LOCK:
        p = Path(conn.execute("SELECT path FROM files WHERE id=?", (file_id,)).fetchone()["path"])
        try:
            index_text(conn, p, sha256(p), ai, keep_user=True)
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        QUEUED.set()


def _scan(conn, folder, ai, status, force=False) -> dict:
    folder = Path(folder).resolve()
    status = status if status is not None else {}
    on_disk = {str(p): p for p in iter_files(folder)}
    known = {r["path"]: r for r in conn.execute("SELECT * FROM files") if r["path"].startswith(str(folder).rstrip(os.sep) + os.sep)}  # "docs" must not claim "docs2"
    gone = {p: r for p, r in known.items() if p not in on_disk}
    gone_by_hash = {r["sha256"]: r for r in gone.values() if r["sha256"]}

    # cheap check first: size and modification time
    todo, mtime, online = [], {}, []
    for p_str, p in on_disk.items():
        st, r = p.stat(), known.get(p_str)
        if r and r["status"] == "indexed" and r["size"] == st.st_size and r["mtime"] == st.st_mtime and not force:
            continue
        if getattr(st, "st_file_attributes", 0) & ONLINE_ONLY:  # Windows only; an indexed copy keeps its text
            online += [] if r and r["status"] == "indexed" else [p]
            continue
        todo.append(p)
        mtime[p] = st.st_mtime
    slow = {p: readers.needs_ocr(p) for p in todo}
    # files without OCR first, so most of a new folder is searchable within minutes; then scanned PDFs, then pictures,
    # which are often photos with no document in them. Newest first within each: recent files are looked for soonest
    todo.sort(key=lambda p: (slow[p] + (slow[p] and p.suffix.lower() in readers.IMAGES), -mtime[p]))

    for p in todo + online:  # found, not read yet: a row now (status 'new'), so search finds it by its name while it waits
        if str(p) not in known:
            add_name(conn, conn.execute("INSERT INTO files(path) VALUES (?)", (str(p),)).lastrowid, p)
    for p in online:  # an error row is checked again on every scan, so it is read once it is kept on this PC
        conn.execute("UPDATE files SET status='error', error=? WHERE path=?", (ONLINE_ONLY_ERROR, str(p)))
    for r in conn.execute("SELECT id, path FROM files f WHERE status='indexed' AND copy_of IS NULL AND NOT EXISTS "
                          "(SELECT 1 FROM chunks WHERE file_id=f.id AND page=0)").fetchall():  # read before names were kept
        add_name(conn, r["id"], Path(r["path"]))
    conn.commit()

    counts = {"indexed": 0, "unchanged": 0, "renamed": 0, "removed": 0, "errors": 0}
    status.update(running=True, done=0, total=len(todo), current=None, errors=0)
    locked, left = [], Counter(slow.values())
    pictures = iter([p for p in todo if p.suffix.lower() in readers.IMAGES] if ocr.cloud_on() else [])
    for p in todo:
        RESUMED.wait()  # paused: the file in hand is finished, the next one waits
        while readers.ahead() < readers.AHEAD and (q := next(pictures, None)):  # a few at a time: none while paused
            readers.read_ahead(q)
        status.update(current=str(p), seconds_left=_seconds_left(left, TOOK))
        left[slow[p]] -= 1
        try:
            st, r, h = p.stat(), known.get(str(p)), sha256(p)
        except OSError as e:  # held open by another program (Windows will not share it), or gone meanwhile
            if not (known.get(str(p)) and known[str(p)]["status"] == "indexed"):  # an indexed copy stays findable
                _mark_error(conn, p, None, None, e)
            locked.append(p)
            counts["errors"] += 1
            status["errors"] += 1
            status["done"] += 1
            readers.drop(p)
            continue
        if r and r["status"] == "indexed" and r["sha256"] == h and not force:  # touched, content unchanged
            conn.execute("UPDATE files SET size=?, mtime=? WHERE id=?", (st.st_size, st.st_mtime, r["id"]))
            counts["unchanged"] += 1
        elif not r and h in gone_by_hash:  # moved or renamed: same content, new path
            old = gone_by_hash.pop(h)
            gone.pop(old["path"], None)
            if found := conn.execute("SELECT id FROM files WHERE path=? AND status='new'", (str(p),)).fetchone():
                db.delete_file_data(conn, found["id"])  # the row made for it at the start of this scan
                conn.execute("DELETE FROM files WHERE id=?", (found["id"],))
            conn.execute("UPDATE files SET path=?, size=?, mtime=? WHERE id=?", (str(p), st.st_size, st.st_mtime, old["id"]))
            if old["copy_of"] is None:
                add_name(conn, old["id"], p)
            db.log(conn, "renamed", f"{old['path']} -> {p}")
            counts["renamed"] += 1
        else:
            try:
                t = time.monotonic()
                (index_text(conn, p, h, ai, keep_user=True) if force else index_text(conn, p, h, ai))  # searchable now; the facts worker reads its type and facts later
                TOOK[slow[p]].append(time.monotonic() - t)
                counts["indexed"] += 1
            except Exception as e:  # one bad file must not stop the scan
                conn.rollback()
                _mark_error(conn, p, h, st, e)
                if isinstance(e, PermissionError):  # locked while it was being read
                    locked.append(p)
                counts["errors"] += 1
                status["errors"] += 1
        conn.commit()
        QUEUED.set()  # after the commit, so the worker's own connection sees the new queue row
        status["done"] += 1
        readers.drop(p)

    for r in gone.values():
        db.release(conn, r["id"])  # a copy elsewhere keeps the document alive
        conn.execute("DELETE FROM files WHERE id=?", (r["id"],))
        db.log(conn, "removed", r["path"])
        counts["removed"] += 1
    conn.commit()
    status.update(running=False, current=None, seconds_left=None)
    ocr.give_back()  # page images and PDF renders of this scan are freed by now
    if locked:
        _retry_later(folder, ai)
    return counts


GUESS = {False: 1.0, True: 10.0}  # seconds per file without and with OCR on a 4-core laptop, until one has been timed
TOOK = {False: deque(maxlen=20), True: deque(maxlen=20)}  # seconds the last files of each kind took, over all scans


def _seconds_left(left: Counter, took: dict) -> int:
    """Time until every file of the scan is searchable: the files left of each kind times the mean of its recent ones.
    OCR files are counted apart, as they take ten times longer and come last."""
    return round(sum(n * (sum(took[k]) / len(took[k]) if took[k] else GUESS[k]) for k, n in left.items()))


def estimate(folder: Path) -> tuple[int, int]:
    """Before a folder is added: the files Sniff would read in it, and the seconds until they are searchable. Pictures
    count as OCR files; a scanned PDF counts as a text one, as telling them apart means opening each."""
    kinds = Counter(p.suffix.lower() in readers.IMAGES for p in iter_files(folder))
    return sum(kinds.values()), _seconds_left(kinds, TOOK)


def progress(conn: sqlite3.Connection, status: dict) -> dict:
    """File counts over the whole index for a progress bar. found also counts the files a scan has found but not read
    yet (status 'new'); read means phase 2 is done too (a copy is read when its document is)."""
    searchable, read, errors, new = conn.execute(
        "SELECT coalesce(sum(status='indexed'), 0), coalesce(sum(status='indexed' AND coalesce(copy_of, id) NOT IN (SELECT file_id FROM queue)), 0), "
        "coalesce(sum(status='error'), 0), coalesce(sum(status='new'), 0) FROM files").fetchone()
    return {"found": searchable + errors + new, "searchable": searchable, "read": read, "errors": errors}


def _retry_later(folder: Path, ai: bool) -> None:
    """Scan the folder again in RETRY_AFTER seconds, for the files that were held open. An error row is never
    skipped by the size and time check, so those files are read then; the rest is a quick check."""
    if (t := _retries.get(str(folder))) and t.is_alive():
        return

    def run():
        _retries.pop(str(folder), None)
        conn = db.connect()
        try:
            scan(conn, folder, ai)
        finally:
            conn.close()

    t = _retries[str(folder)] = threading.Timer(RETRY_AFTER, run)
    t.daemon = True
    t.start()


def add_name(conn: sqlite3.Connection, file_id: int, path: Path) -> None:
    """The file's name, as typed and with camelCase split ("CamScanner", "Cam Scanner"), and its folder's name
    ("WhatsApp Images"), as a keyword-only chunk (page 0, no vector): search finds a file by its name before it is
    read too. Answers are not written from it (search names=False). Names have their own index (db names_fts): in
    the page index they shifted BM25's statistics and cost 0.8 points of R@5; apart, the search eval moves from 0.835
    to 0.833 (the folder names), and every one of the 327 test-set file names, typed as a search, finds its file first."""
    split = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", path.stem)
    conn.execute("DELETE FROM chunks WHERE file_id=? AND page=0", (file_id,))
    conn.execute("INSERT INTO chunks(file_id, page, text) VALUES (?, 0, ?)",
                 (file_id, " ".join(dict.fromkeys([path.stem, split, path.parent.name]))))


def index_file(conn: sqlite3.Connection, path: Path, sha: str, ai: bool = True) -> int:
    """Both phases at once, for the evaluation and the answer refresh in /ask. The rows are the same as the queue makes."""
    file_id = index_text(conn, path, sha, ai)
    read_facts(conn, file_id)
    return file_id


def index_text(conn: sqlite3.Connection, path: Path, sha: str, ai: bool = True, keep_user: bool = False) -> int:
    """Phase 1, about a second: read, chunk and embed the file and replace its rows, so search finds it at once. Its type
    and facts come later from the queue (read_facts). A file with the same bytes as one already indexed is recorded as
    a copy of it instead; if this path is the better one to cite (db.main_key), the document moves here and the older
    path becomes the copy. Returns the document's id."""
    st = path.stat()
    row = conn.execute("SELECT id FROM files WHERE path=?", (str(path),)).fetchone()
    same = conn.execute("SELECT id, path, doc_type, type_guessed FROM files WHERE sha256=? AND status='indexed' AND copy_of IS NULL AND path<>? "
                        "ORDER BY id LIMIT 1", (sha, str(path))).fetchone()
    if same:  # exact copy in another folder: one document, several paths, facts stored once
        if row:
            db.release(conn, row["id"])
        conn.execute(
            "INSERT INTO files(path, size, mtime, sha256, doc_type, type_guessed, indexed_at, status, copy_of) VALUES (?,?,?,?,?,?,?, 'indexed', ?) "
            "ON CONFLICT(path) DO UPDATE SET size=excluded.size, mtime=excluded.mtime, sha256=excluded.sha256, doc_type=excluded.doc_type, "
            "type_guessed=excluded.type_guessed, indexed_at=excluded.indexed_at, status='indexed', error=NULL, copy_of=excluded.copy_of",
            (str(path), st.st_size, st.st_mtime, sha, same["doc_type"], same["type_guessed"], datetime.now().isoformat(timespec="seconds"), same["id"]),
        )
        db.log(conn, "copy", f"{path} = file {same['id']}")
        if db.main_key(str(path)) < db.main_key(same["path"]):  # Bills\x.pdf, not Backup\x.pdf: answers cite this copy
            main = db.release(conn, same["id"])
            conn.execute("UPDATE files SET copy_of=? WHERE id=?", (main, same["id"]))
            return main
        return same["id"]

    pages, boxes = readers.read_layout(path)
    pieces = embed.fit(readers.chunk(pages))
    vectors = embed.embed([t for _, t in pieces]) if pieces else []
    if row:
        file_id = row["id"]
        db.release(conn, file_id, keep_user)
    else:
        file_id = conn.execute("INSERT INTO files(path) VALUES (?)", (str(path),)).lastrowid
    for (page, text), vec in zip(pieces, vectors):
        cid = conn.execute("INSERT INTO chunks(file_id, page, text) VALUES (?,?,?)", (file_id, page, text)).lastrowid
        if vec is not None:  # refused by the embedding server: keyword search still finds the chunk
            conn.execute("INSERT INTO chunk_vec(chunk_id, embedding) VALUES (?,?)", (cid, vec.tobytes()))
    add_name(conn, file_id, path)
    missed = sum(v is None for v in vectors)
    if ai and pieces:
        conn.execute("INSERT OR REPLACE INTO queue(file_id, pages, boxes, added_at) VALUES (?,?,?,?)",
                     (file_id, json.dumps(pages), json.dumps(boxes), datetime.now().isoformat(timespec="seconds")))
    conn.execute(
        "UPDATE files SET size=?, mtime=?, sha256=?, doc_type=NULL, type_guessed=0, indexed_at=?, status='indexed', error=?, copy_of=NULL WHERE id=?",
        (st.st_size, st.st_mtime, sha, datetime.now().isoformat(timespec="seconds"),
         f"{missed} of {len(pieces)} chunks could not be embedded; keyword search still finds them" if missed else None, file_id),
    )
    db.log(conn, "indexed", str(path))
    return file_id


def read_facts(conn: sqlite3.Connection, file_id: int) -> bool:
    """Phase 2: classify and extract one queued file from the pages saved in phase 1, and store its type and facts.
    The type comes from the classifier on the stored vectors when it is sure (typer), else from the chat model; the
    fields come from rules first (extract). A confident "other" never reaches the model at all. When no model can sort
    the document, the classifier's guess above a floor is used, with the rules only, and its facts go to review.
    Returns False if the file is not queued (done, re-indexed or deleted meanwhile). If the chat server cannot be reached,
    the error is raised and the file stays queued; any other model failure is recorded on the file, as before."""
    q = conn.execute("SELECT * FROM queue WHERE file_id=?", (file_id,)).fetchone()
    if not q:
        return False
    pages = [tuple(p) for p in json.loads(q["pages"])]
    boxes = {int(k): [tuple(b) for b in v] for k, v in json.loads(q["boxes"]).items()}  # JSON turned the keys into strings
    doc_type, facts, ai_error, guessed = None, [], None, False
    try:
        doc_type = typer.classify(conn, file_id, pages) or classify.classify(pages)
        guessed = doc_type is None
        doc_type = doc_type or typer.guess(conn, file_id)
        if doc_type in FACT_MODELS:
            facts = extract.extract(doc_type, pages, boxes, fill_gaps=not guessed)
        if guessed:  # no model could sort it: the classifier's guess. Every fact waits for the user, and agents and AI
            # providers treat the document as unclassified until the user approves or corrects one (files.type_guessed)
            facts = [f | {"status": "needs_review", "reason": "; ".join(filter(None, (f"the document type ({type_name(doc_type)}) is a guess", f.get("reason"))))} for f in facts]
    except openai.APIConnectionError:
        raise
    except Exception as e:  # model output stayed invalid after retries: keep the file searchable, record why
        ai_error = f"{type(e).__name__}: {e}"[:500]

    if not conn.in_transaction:
        conn.execute("BEGIN IMMEDIATE")  # hold the write lock from this check to the commit, so a re-index cannot slip in
    if not conn.execute("SELECT 1 FROM queue WHERE id=? AND file_id=?", (q["id"], file_id)).fetchone():
        return False  # the file changed, went away or handed its rows to a better copy while the model read it; a queue row is read next
    mine = {r[0] for r in conn.execute("SELECT field FROM facts WHERE file_id=? AND status IN ('approved', 'corrected')", (file_id,))}
    for f in (f for f in facts if f["field"] not in mine):  # a person's value for a field stands over a new reading
        status = f.get("status") or ("verified" if f["verified"] else "needs_review")
        conn.execute(
            "INSERT INTO facts(file_id, field, value, value_type, page, verified, source_text, status, reason) VALUES (?,?,?,?,?,?,?,?,?)",
            (file_id, f["field"], f["value"], f["value_type"], f["page"], int(f["verified"]), f["source_text"], status, f.get("reason")),
        )
    conn.execute("UPDATE files SET doc_type=?, type_guessed=? WHERE id=? OR copy_of=?", (doc_type, int(guessed and doc_type is not None), file_id, file_id))
    if ai_error:
        conn.execute("UPDATE files SET error=coalesce(error || '; ', '') || ? WHERE id=?", (ai_error, file_id))
    conn.execute("DELETE FROM queue WHERE id=?", (q["id"],))
    return True


QUEUED = threading.Event()  # set when a scan has queued files, so the worker starts on them without waiting


def waiting(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT count(*) FROM queue").fetchone()[0]


class FactsWorker:
    """One background thread that reads types and facts for queued files, oldest first. It holds back while someone is
    searching or asking (user_active), so the chat server is free for them, and retries later when the server is down."""

    def __init__(self, idle: float = 3.0, retry: float = 10.0):
        self.idle, self.retry = idle, retry
        self.last_user = 0.0
        self.stopping = threading.Event()
        self.thread = None

    def user_active(self) -> None:
        self.last_user = time.monotonic()

    def start(self) -> None:
        if not self.thread:
            self.stopping.clear()
            self.thread = threading.Thread(target=self._run, daemon=True, name="facts-worker")
            self.thread.start()

    def stop(self) -> None:
        self.stopping.set()
        QUEUED.set()
        if self.thread:
            self.thread.join(5)
        self.thread = None

    def _run(self) -> None:
        if sys.platform == "win32":  # below normal, like the Windows Search indexer
            ctypes.windll.kernel32.SetThreadPriority(ctypes.windll.kernel32.GetCurrentThread(), -1)
        conn = db.connect()
        try:
            while not self.stopping.is_set():
                if not RESUMED.is_set():  # the user paused reading
                    self.stopping.wait(1)
                    continue
                if (quiet := self.idle - (time.monotonic() - self.last_user)) > 0:
                    self.stopping.wait(quiet)
                    continue
                QUEUED.clear()
                row = conn.execute("SELECT file_id FROM queue ORDER BY id LIMIT 1").fetchone()
                if not row:
                    QUEUED.wait(5)
                    continue
                try:
                    read_facts(conn, row["file_id"])
                    conn.commit()
                except Exception:  # server down or database busy: the file stays queued, try again later
                    conn.rollback()
                    self.stopping.wait(self.retry)
        finally:
            conn.close()


def _mark_error(conn, path: Path, sha: str | None, st, err: Exception) -> None:
    """Record why a file could not be indexed. `st` is None when the file could not even be opened."""
    conn.execute(
        "INSERT INTO files(path, size, mtime, sha256, status, error) VALUES (?,?,?,?, 'error', ?) "
        "ON CONFLICT(path) DO UPDATE SET size=excluded.size, mtime=excluded.mtime, sha256=excluded.sha256, status='error', error=excluded.error",
        (str(path), st.st_size if st else None, st.st_mtime if st else None, sha, f"{type(err).__name__}: {err}"[:500]),
    )
    conn.commit()


def is_stale(conn: sqlite3.Connection, file_id: int) -> bool:
    """True if the file changed or vanished since it was indexed (checked before showing an answer)."""
    r = conn.execute("SELECT path, size, mtime FROM files WHERE id=?", (file_id,)).fetchone()
    p = Path(r["path"]) if r else None
    if not p or not p.exists():
        return True
    st = p.stat()
    return (st.st_size, st.st_mtime) != (r["size"], r["mtime"])
