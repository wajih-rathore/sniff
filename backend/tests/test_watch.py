"""F1 live watching: real file events in a temp folder, fake models, short waits."""
import time

import pytest
from fastapi.testclient import TestClient

from sniff import api, watch
from sniff.ingest import scan


def wait_for(cond, seconds=8):
    end = time.time() + seconds
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.05)
    return False


def rows(conn):
    return {r["path"]: r for r in conn.execute("SELECT * FROM files WHERE status='indexed'")}


@pytest.fixture
def watcher(conn):
    w = watch.Watcher({"running": False}, debounce=0.3, poll=0.05)
    facts = scan.FactsWorker(idle=0)  # reads the types the asserts below look at
    facts.start()
    yield w
    w.stop()
    facts.stop()


def test_relevant_ignores_temp_and_partial_files():
    assert watch.relevant("C:/d/bill.pdf") and watch.relevant("C:/d/notes.TXT") and watch.relevant("C:/d/sub", is_dir=True)
    for name in ("~$bill.docx", "bill.pdf.crdownload", "bill.pdf.part", "bill.tmp", "setup.exe"):
        assert not watch.relevant("C:/d/" + name)


def test_create_modify_rename_delete(conn, tmp_path, watcher):
    folder = tmp_path / "docs"
    folder.mkdir()
    watcher.add(folder)
    f = folder / "a.txt"

    f.write_text("Electricity bill for March. Amount due 1200.")
    assert wait_for(lambda: len(rows(conn)) == 1), "new file was not indexed"
    assert wait_for(lambda: next(iter(rows(conn).values()))["doc_type"] == "utility_bill"), "facts worker did not read the type"
    old = next(iter(rows(conn).values()))

    f.write_text("Lecture notes on transformers and attention.")
    assert wait_for(lambda: rows(conn).get(str(f.resolve())) and rows(conn)[str(f.resolve())]["doc_type"] == "other"), "edit was not re-indexed"

    g = folder / "renamed.txt"
    f.rename(g)
    assert wait_for(lambda: list(rows(conn)) == [str(g.resolve())]), "rename not followed"
    assert rows(conn)[str(g.resolve())]["id"] == old["id"]  # same row, new path: not indexed again

    g.unlink()
    assert wait_for(lambda: not rows(conn)), "deleted file still in the index"
    assert conn.execute("SELECT count(*) FROM chunks").fetchone()[0] == 0
    assert watcher.status["watch_last"]["folder"] == str(folder.resolve())


def test_temp_and_partial_files_are_ignored(conn, tmp_path, watcher):
    folder = tmp_path / "docs"
    folder.mkdir()
    watcher.add(folder)
    assert wait_for(lambda: "watch_last" in watcher.status)  # the first catch-up scan
    for name in ("~$a.docx", "b.pdf.crdownload", "c.part", "d.tmp"):
        (folder / name).write_text("Electricity bill")
    time.sleep(0.5)
    assert not watcher.pending and not rows(conn)


def test_a_file_that_is_still_growing_waits(conn, tmp_path, watcher):
    folder = tmp_path / "docs"
    folder.mkdir()
    watcher.add(folder)
    assert wait_for(lambda: "watch_last" in watcher.status)
    f = folder / "big.txt"
    with open(f, "w") as out:
        for i in range(5):  # a slow writer: gaps shorter than the debounce
            out.write("Electricity bill line\n")
            out.flush()
            time.sleep(0.15)
            assert not rows(conn)
    assert wait_for(lambda: len(rows(conn)) == 1)


def test_watched_folders_come_back_after_restart(conn, tmp_path):
    (tmp_path / "docs").mkdir()
    first = watch.Watcher({}, debounce=0.3, poll=0.05)
    first.add(tmp_path / "docs")
    first.stop()
    again = watch.Watcher({}, debounce=0.3, poll=0.05)
    try:
        again.restore()
        assert again.folders() == [str((tmp_path / "docs").resolve())]
        assert again.remove(tmp_path / "docs") == 0 and again.remove(tmp_path / "docs") is None
    finally:
        again.stop()
    assert conn.execute("SELECT count(*) FROM watched").fetchone()[0] == 0


def test_watch_endpoints(conn, tmp_path, monkeypatch):
    w = watch.Watcher(api.STATUS, debounce=0.3, poll=0.05)
    monkeypatch.setattr(api, "WATCHER", w)
    client = TestClient(api.app)
    folder = tmp_path / "docs"
    folder.mkdir()
    try:
        assert client.post("/watch", json={"folder": str(tmp_path / "nope")}).status_code == 400
        assert client.get("/watch").json()["folders"] == []
        assert client.post("/watch", json={"folder": str(folder)}).json()["folders"] == [str(folder.resolve())]
        assert api.STATUS["watching"] == [str(folder.resolve())]
        (folder / "a.txt").write_text("Electricity bill. Amount due 1200.")
        assert wait_for(lambda: len(rows(conn)) == 1)
        assert client.request("DELETE", "/watch", json={"folder": str(folder)}).json()["folders"] == []
        assert client.request("DELETE", "/watch", json={"folder": str(folder)}).status_code == 404
        (folder / "b.txt").write_text("Electricity bill. Amount due 900.")
        time.sleep(0.8)
        assert not rows(conn)  # a.txt went with the folder, and b.txt is not indexed: no longer watched
    finally:
        w.stop()


def test_index_and_watcher_scan_do_not_overlap(conn, tmp_path, monkeypatch):
    """/index starts while the watcher's scan of the same new files is due: the second waits, each file is indexed once."""
    calls = []
    real = scan.index_text

    def slow(conn, path, sha, ai=True):
        calls.append(path.name)
        time.sleep(0.5)  # long enough for the two scans to overlap if nothing stopped them
        return real(conn, path, sha, ai)

    monkeypatch.setattr(scan, "index_text", slow)
    api.STATUS.update(running=False, indexing=False)
    w = watch.Watcher(api.STATUS, debounce=0.3, poll=0.05)
    monkeypatch.setattr(api, "WATCHER", w)
    client = TestClient(api.app)
    folder = tmp_path / "docs"
    folder.mkdir()
    try:
        client.post("/watch", json={"folder": str(folder)})
        assert wait_for(lambda: "watch_last" in api.STATUS)
        for i in range(3):
            (folder / f"bill{i}.txt").write_text(f"Electricity bill number {i}")
        assert client.post("/index", json={"folder": str(folder)}).json() == {"started": True}
        assert wait_for(lambda: len(rows(conn)) == 3)
        time.sleep(2)  # the watcher's own scan runs after the /index one has finished
        assert sorted(calls) == ["bill0.txt", "bill1.txt", "bill2.txt"]
        assert conn.execute("SELECT count(*) FROM actions WHERE kind='indexed'").fetchone()[0] == 3
    finally:
        w.stop()


def test_suggested_folders_are_the_usual_places_not_watched_yet(tmp_path, monkeypatch):
    for d in ("Documents", "Downloads", "OneDrive/Desktop"):
        (tmp_path / d).mkdir(parents=True)
    monkeypatch.setattr(api.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(api.WATCHER, "folders", lambda: [str(tmp_path / "Downloads")])
    (tmp_path / "Documents" / "bill.txt").write_text("Electricity bill")
    (tmp_path / "Documents" / "receipt.jpg").write_bytes(b"")
    monkeypatch.setattr(scan, "TOOK", {False: [2.0], True: [8.0]})  # as measured on this laptop so far
    got = TestClient(api.app).get("/folders/suggest").json()
    assert got == [{"name": "Documents", "path": str(tmp_path / "Documents"), "files": 2, "seconds": 10},
                   {"name": "OneDrive Desktop", "path": str(tmp_path / "OneDrive" / "Desktop"), "files": 0, "seconds": 0}]


def test_a_missing_folder_is_explained_in_plain_words(tmp_path):
    r = TestClient(api.app).post("/watch", json={"folder": str(tmp_path / "Scanz")})
    assert r.status_code == 400 and r.json()["detail"].startswith(f"There is no folder at {tmp_path / 'Scanz'}. Check the path")


def watched_client(conn, watcher, monkeypatch, tmp_path, folders):
    """Watch each folder ({"docs": {"a.txt": text}}) and wait until every file is indexed and its facts are read."""
    monkeypatch.setattr(api, "WATCHER", watcher)
    for folder, files in folders.items():
        (tmp_path / folder).mkdir(parents=True, exist_ok=True)
        for name, text in files.items():
            (tmp_path / folder / name).write_text(text)
        watcher.add(tmp_path / folder)
    assert wait_for(lambda: len(rows(conn)) == sum(map(len, folders.values())) and not conn.execute("SELECT count(*) FROM queue").fetchone()[0])
    return TestClient(api.app)


def remove(client, folder):
    return client.request("DELETE", "/watch", json={"folder": str(folder)}).json()


def test_removing_a_folder_removes_its_documents(conn, tmp_path, watcher, monkeypatch):
    client = watched_client(conn, watcher, monkeypatch, tmp_path,
                            {"docs": {"a.txt": "Electricity bill for March. Amount due 1200.", "b.txt": "Lecture notes on transformers."}})
    assert client.get("/overview").json()["documents"] == 2 and conn.execute("SELECT count(*) FROM facts").fetchone()[0] == 1
    assert client.get("/watch").json()["counts"][str((tmp_path / "docs").resolve())]["files"] == 2  # what the launcher shows before removing
    assert remove(client, tmp_path / "docs")["removed"] == 2
    assert client.get("/search", params={"q": "electricity", "mode": "bm25"}).json() == []
    assert client.get("/overview").json()["documents"] == 0
    for table in ("files", "chunks", "chunk_vec", "facts", "queue"):
        assert conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0


def test_a_copy_in_another_watched_folder_keeps_the_document(conn, tmp_path, watcher, monkeypatch):
    bill = "Electricity bill for March. Amount due 1200."
    client = watched_client(conn, watcher, monkeypatch, tmp_path, {"docs": {"a.txt": bill}, "other": {"a copy.txt": bill}})
    assert remove(client, tmp_path / "docs")["removed"] == 0
    assert [h["name"] for h in client.get("/search", params={"q": "electricity", "mode": "bm25"}).json()] == ["a copy.txt"]
    assert client.get("/overview").json()["documents"] == 1 and conn.execute("SELECT count(*) FROM facts").fetchone()[0] == 1


def test_removing_docs_leaves_docs2_alone(conn, tmp_path, watcher, monkeypatch):
    client = watched_client(conn, watcher, monkeypatch, tmp_path, {"docs": {"a.txt": "Electricity bill docs"}})
    (tmp_path / "docs2").mkdir()  # indexed once but not watched, so only the folder name protects it
    (tmp_path / "docs2" / "a.txt").write_text("Electricity bill docs2")
    scan.scan(conn, tmp_path / "docs2")
    assert remove(client, tmp_path / "docs")["removed"] == 1
    assert list(rows(conn)) == [str((tmp_path / "docs2" / "a.txt").resolve())]


def test_files_under_a_folder_that_is_still_watched_stay(conn, tmp_path, watcher, monkeypatch):
    client = watched_client(conn, watcher, monkeypatch, tmp_path, {"docs": {"a.txt": "Electricity bill outer"}, "docs/inner": {"b.txt": "Electricity bill inner"}})
    assert remove(client, tmp_path / "docs")["removed"] == 1  # a.txt goes, b.txt is in the inner folder, still watched
    assert list(rows(conn)) == [str((tmp_path / "docs" / "inner" / "b.txt").resolve())]


def test_a_change_no_event_reported_is_found_by_the_periodic_check(conn, tmp_path, monkeypatch):
    # a network drive changed by another computer sends no event: the regular full check still finds the file
    (tmp_path / "docs").mkdir()
    w = watch.Watcher({}, debounce=0.1, poll=0.05, recheck=0.5)
    try:
        w.add(tmp_path / "docs")
        assert wait_for(lambda: "watch_last" in w.status)
        monkeypatch.setattr(watch._Handler, "on_any_event", lambda self, event: None)  # events stop arriving
        (tmp_path / "docs" / "note.txt").write_text("Gas bill paid on 3 March")
        assert wait_for(lambda: any(p.endswith("note.txt") for p in rows(conn)))
    finally:
        w.stop()


def test_a_folder_is_marked_looked_at_once_scanned(conn, tmp_path, watcher):
    # "0 files" means waiting before the first scan and an empty folder after it: the folder list says which
    (tmp_path / "empty").mkdir()
    assert str((tmp_path / "empty").resolve()) not in watcher.looked
    watcher.add(tmp_path / "empty")
    assert wait_for(lambda: str((tmp_path / "empty").resolve()) in watcher.looked)


def test_status_says_how_many_folders_wait_behind_the_one_being_read(conn, monkeypatch):
    monkeypatch.setattr(api.WATCHER, "pending", {"/a": {}, "/b": {}})
    assert TestClient(api.app).get("/index/status").json()["folders_waiting"] == 2
