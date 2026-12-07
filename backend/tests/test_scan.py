"""Functional tests for F1: indexing and keeping the index in step with the disk."""
import os
import threading
import time
from datetime import date

import pymupdf
from PIL import Image, ImageDraw, ImageFont

from sniff import db
from sniff.ingest import ocr, readers, scan
from sniff.search import search


def count(conn, table):
    return conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


def test_index_then_search(conn, tmp_path, drain):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "a.txt").write_text("Electricity bill for March. Amount due 1200.")
    (tmp_path / "docs" / "b.txt").write_text("Lecture notes on transformers and attention.")
    counts = scan.scan(conn, tmp_path / "docs")
    assert counts["indexed"] == 2 and counts["errors"] == 0
    hits = search(conn, "electricity", mode="bm25")
    assert hits[0].name == "a.txt" and hits[0].reading  # findable before its facts are read
    drain()
    types = dict(conn.execute("SELECT path, doc_type FROM files").fetchall())
    assert sorted(types.values()) == ["other", "utility_bill"]
    assert count(conn, "facts") == 1  # only the bill gets facts


def test_unchanged_files_are_skipped(conn, tmp_path):
    (tmp_path / "a.txt").write_text("Electricity bill")
    scan.scan(conn, tmp_path)
    counts = scan.scan(conn, tmp_path)
    assert counts == {"indexed": 0, "unchanged": 0, "renamed": 0, "removed": 0, "errors": 0}


def test_touched_but_same_content_is_not_reindexed(conn, tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("Electricity bill")
    scan.scan(conn, tmp_path)
    st = f.stat()
    os.utime(f, (st.st_atime, st.st_mtime + 10))
    assert scan.scan(conn, tmp_path)["unchanged"] == 1


def test_changed_file_replaces_old_rows(conn, tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("Electricity bill for March")
    scan.scan(conn, tmp_path)
    f.write_text("Gas bill for April, a different text")
    st = f.stat()
    os.utime(f, (st.st_atime, st.st_mtime + 10))
    assert scan.scan(conn, tmp_path)["indexed"] == 1
    assert search(conn, "March", mode="bm25") == []
    assert search(conn, "April", mode="bm25")[0].name == "a.txt"
    assert count(conn, "chunks WHERE page>0") == count(conn, "chunk_vec")  # no orphan vectors (page 0: the name, no vector)


def test_rename_keeps_rows_without_reindexing(conn, tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("Electricity bill")
    scan.scan(conn, tmp_path)
    file_id = conn.execute("SELECT id FROM files").fetchone()[0]
    f.rename(tmp_path / "renamed.txt")
    counts = scan.scan(conn, tmp_path)
    assert counts["renamed"] == 1 and counts["indexed"] == 0
    assert conn.execute("SELECT id, path FROM files").fetchone()[0] == file_id


def test_deleted_file_is_removed(conn, tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("Electricity bill")
    scan.scan(conn, tmp_path)
    f.unlink()
    assert scan.scan(conn, tmp_path)["removed"] == 1
    assert count(conn, "files") == count(conn, "chunks") == count(conn, "chunk_vec") == count(conn, "facts") == 0


def test_stale_check(conn, tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("Electricity bill")
    scan.scan(conn, tmp_path)
    file_id = conn.execute("SELECT id FROM files").fetchone()[0]
    assert not scan.is_stale(conn, file_id)
    f.write_text("Electricity bill, edited after indexing")
    assert scan.is_stale(conn, file_id)


def test_bad_file_does_not_stop_scan(conn, tmp_path):
    (tmp_path / "good.txt").write_text("Electricity bill")
    (tmp_path / "broken.pdf").write_bytes(b"not a pdf")
    counts = scan.scan(conn, tmp_path)
    assert counts["indexed"] == 1 and counts["errors"] == 1
    assert conn.execute("SELECT status FROM files WHERE path LIKE '%broken.pdf'").fetchone()[0] == "error"


def test_files_without_ocr_are_read_first(conn, tmp_path, monkeypatch):
    with pymupdf.open() as doc:
        doc.new_page()  # no text layer: a scan
        doc.save(tmp_path / "a_scan.pdf")
    with pymupdf.open() as doc:
        doc.new_page().insert_text((50, 50), "Electricity bill for March. Amount due 1200.")
        doc.save(tmp_path / "b_text.pdf")
    Image.new("RGB", (60, 40), "white").save(tmp_path / "c_photo.png")
    os.utime(tmp_path / "a_scan.pdf", (0, 1e9))  # older than the photo, still read before it: a scan is a document
    (tmp_path / "d_notes.txt").write_text("Lecture notes on attention.")
    order = []
    monkeypatch.setattr(readers, "read_layout", lambda p: order.append(p.name) or ([(1, p.name)], {}))
    assert scan.scan(conn, tmp_path)["indexed"] == 4
    assert set(order[:2]) == {"b_text.pdf", "d_notes.txt"} and order[2:] == ["a_scan.pdf", "c_photo.png"]


def test_newest_files_are_read_first(conn, tmp_path, monkeypatch):
    for i, name in enumerate(["old.txt", "newest.txt", "middle.txt"]):
        (tmp_path / name).write_text(f"Note {name}")
        os.utime(tmp_path / name, (0, [1e9, 3e9, 2e9][i]))
    Image.new("RGB", (60, 40), "white").save(tmp_path / "photo.png")  # newer than all, but needs OCR: still last
    order = []
    monkeypatch.setattr(readers, "read_layout", lambda p: order.append(p.name) or ([(1, p.name)], {}))
    scan.scan(conn, tmp_path)
    assert order == ["newest.txt", "middle.txt", "old.txt", "photo.png"]


def test_a_photo_without_text_is_not_read_in_full(conn, tmp_path, monkeypatch):
    """The real detector decides; recognition is faked, so the test shows which images reach it."""
    Image.new("RGB", (1600, 1200), (90, 140, 70)).save(tmp_path / "garden.jpg")
    note = Image.new("RGB", (1600, 1200), "white")
    ImageDraw.Draw(note).text((80, 500), "Electricity bill, amount due 1200", fill="black", font=ImageFont.load_default(size=60))
    note.save(tmp_path / "note.png")
    full = []
    monkeypatch.setattr(ocr, "read", lambda data: full.append(data) or ("Electricity bill, amount due 1200", []))
    assert scan.scan(conn, tmp_path)["indexed"] == 2
    assert len(full) == 1 and search(conn, "electricity", mode="bm25")[0].name == "note.png"
    assert conn.execute("SELECT status FROM files WHERE path LIKE '%garden.jpg'").fetchone()[0] == "indexed"


def test_identical_files_cite_the_one_in_a_normal_folder(conn, tmp_path, drain):
    bill = "Metro Gas bill for September. Amount due 1200."
    for folder in ("Backup", "Bills", "Docs"):
        (tmp_path / folder).mkdir()
    (tmp_path / "Backup" / "Metro Gas Sep 2026.txt").write_text(bill)
    scan.scan(conn, tmp_path / "Backup")  # the backup is indexed first
    (tmp_path / "Bills" / "Metro Gas Sep 2026.txt").write_text(bill)
    (tmp_path / "Docs" / "Metro Gas Sep 2026 bill.txt").write_text(bill)
    scan.scan(conn, tmp_path)
    drain()
    hit = search(conn, "metro gas", mode="bm25")[0]
    assert hit.path.endswith(os.path.join("Bills", "Metro Gas Sep 2026.txt")) and hit.doc_type == "utility_bill"
    assert count(conn, "facts") == 1 and conn.execute("SELECT count(*) FROM files WHERE copy_of=?", (hit.file_id,)).fetchone()[0] == 2
    (tmp_path / "Bills" / "Metro Gas Sep 2026.txt").unlink()
    scan.scan(conn, tmp_path)  # the main copy is deleted: the other one outside Backup takes over, though it is longer
    assert search(conn, "metro gas", mode="bm25")[0].path.endswith(os.path.join("Docs", "Metro Gas Sep 2026 bill.txt"))
    assert count(conn, "facts") == 1
    assert db.main_key("/d/Gold/a.pdf") < db.main_key("/d/Old Bills/a.pdf") and db.main_key("/d/backup_2024/a.pdf")[0]


def test_scanning_one_folder_leaves_a_sibling_with_the_same_prefix_alone(conn, tmp_path):
    for name in ("docs", "docs2"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "a.txt").write_text(f"Electricity bill {name}")
    scan.scan(conn, tmp_path / "docs")
    scan.scan(conn, tmp_path / "docs2")
    assert scan.scan(conn, tmp_path / "docs")["removed"] == 0
    assert count(conn, "files") == 2


def test_a_file_is_found_by_its_name_before_it_is_read(conn, tmp_path, monkeypatch):
    (tmp_path / "a_notes.txt").write_text("Lecture notes on attention.")
    Image.new("RGB", (60, 40), "white").save(tmp_path / "passport_scan.png")  # needs OCR: read last
    seen = []

    def read(p):
        if p.name == "a_notes.txt":  # while the first file is read, the photo is still waiting
            seen.extend((h.name, h.reading) for h in search(conn, "passport", mode="bm25"))
        return [(1, "Lecture notes" if p.suffix == ".txt" else "")], {}
    monkeypatch.setattr(readers, "read_layout", read)
    scan.scan(conn, tmp_path)
    assert seen == [("passport_scan.png", True)]


def test_the_name_stays_findable_but_answers_are_not_written_from_it(conn, tmp_path):
    (tmp_path / "MetroGasBill.txt").write_text("Amount due 1200 by 15 October.")
    scan.scan(conn, tmp_path)
    assert [h.name for h in search(conn, "gas", mode="bm25")] == ["MetroGasBill.txt"]  # camelCase split into words
    assert search(conn, "gas", mode="bm25", names=False) == []
    assert search(conn, "amount", mode="bm25", names=False)[0].page == 1


def test_a_renamed_file_is_found_by_its_new_name(conn, tmp_path):
    (tmp_path / "scan1.txt").write_text("Electricity bill for March")
    scan.scan(conn, tmp_path)
    (tmp_path / "scan1.txt").rename(tmp_path / "lesco.txt")
    assert scan.scan(conn, tmp_path)["renamed"] == 1
    assert [h.name for h in search(conn, "lesco", mode="bm25")] == ["lesco.txt"]
    assert search(conn, "scan1", mode="bm25") == [] and count(conn, "files") == 1


def test_reading_waits_while_paused(conn, tmp_path, monkeypatch):
    (tmp_path / "a.txt").write_text("Electricity bill")
    read = []
    monkeypatch.setattr(readers, "read_layout", lambda p: read.append(p.name) or ([(1, "Electricity bill")], {}))
    scan.RESUMED.clear()
    try:
        t = threading.Thread(target=scan.scan, args=(conn, tmp_path))
        t.start()
        time.sleep(0.3)
        assert read == [] and t.is_alive()
    finally:
        scan.RESUMED.set()
    t.join(5)
    assert read == ["a.txt"]


def test_a_file_name_typed_as_a_search_finds_that_file_first(conn, tmp_path):
    (tmp_path / "WhatsApp Images").mkdir()
    (tmp_path / "WhatsApp Images" / "IMG-20260427-WA0220.txt").write_text("Fee voucher, Northfield College, Rs 45,000")
    (tmp_path / "CamScanner 01-01-2019.txt").write_text("Electricity bill, scanned with a phone app")
    (tmp_path / "notes.txt").write_text("I scanned the 2019 bill with CamScanner, see the WhatsApp images folder")
    scan.scan(conn, tmp_path)
    assert search(conn, "CamScanner 01-01-2019", mode="bm25")[0].name == "CamScanner 01-01-2019.txt"
    assert search(conn, "IMG-20260427-WA0220", mode="bm25")[0].name == "IMG-20260427-WA0220.txt"
    assert search(conn, "whatsapp", mode="bm25")[0].name == "IMG-20260427-WA0220.txt"  # by its folder


def test_a_onedrive_online_only_file_is_found_by_name_and_never_opened(conn, tmp_path, monkeypatch):
    # opening a file OneDrive keeps only online makes Windows download it: Sniff keeps its name and leaves it unread
    from pathlib import Path
    (tmp_path / "cloud bill.pdf").write_bytes(b"%PDF-1.4 not here")
    (tmp_path / "note.txt").write_text("Gas bill paid on 3 March")
    real = Path.stat

    class OnlineOnly:  # Windows' stat of such a file: everything as usual, plus its attributes
        def __init__(self, st):
            self.st, self.st_file_attributes = st, scan.ONLINE_ONLY
        def __getattr__(self, k):
            return getattr(self.st, k)
    monkeypatch.setattr(Path, "stat", lambda self, **kw: OnlineOnly(real(self, **kw)) if self.name.startswith("cloud") else real(self, **kw))
    opened = []
    for mod, fn in ((scan, "sha256"), (readers, "needs_ocr")):
        monkeypatch.setattr(mod, fn, lambda p, f=getattr(mod, fn): opened.append(p.name) or f(p))
    scan.scan(conn, tmp_path, ai=False)
    row = conn.execute("SELECT status, error FROM files WHERE path LIKE '%cloud bill.pdf'").fetchone()
    assert row["status"] == "error" and row["error"] == scan.ONLINE_ONLY_ERROR and "cloud bill.pdf" not in opened
    assert "note.txt" in opened  # the file on this PC is read as usual
    assert [h.name for h in search(conn, "cloud bill", mode="bm25")][0] == "cloud bill.pdf"


def test_a_typo_still_finds_the_word_it_meant(conn, tmp_path):
    (tmp_path / "bill.txt").write_text("Northern electricity bill for March, amount due 4320")
    (tmp_path / "recipe.txt").write_text("Biryani recipe with rice and yoghurt")
    scan.scan(conn, tmp_path, ai=False)
    assert [h.name for h in search(conn, "electrcity bil", mode="bm25")][:1] == ["bill.txt"]
    from sniff.search import fts_query
    assert fts_query("electricity bill", conn) == '"electricity" OR "bill"'  # words the index has: unchanged


def test_open_my_passport_searches_for_the_passport(conn, tmp_path):
    docs = tmp_path / "docs"  # tmp_path's own name holds this test's words, and folder names are searched too
    docs.mkdir()
    (docs / "passport.txt").write_text("Passport. Surname Morgan. Given names Alex")
    (docs / "bank.txt").write_text("To open an account, open the bank app")
    scan.scan(conn, docs, ai=False)
    assert [h.name for h in search(conn, "Open my passport", mode="bm25")] == ["passport.txt"]
    assert [h.name for h in search(conn, "open", mode="bm25")] == ["bank.txt"]  # the word alone is still searched


def test_last_year_means_the_year_before_this_one(conn, tmp_path):
    year = date.today().year
    docs = tmp_path / "reports"
    docs.mkdir()
    (docs / "a.txt").write_text(f"Q2 {year} sales report for the board")
    (docs / "b.txt").write_text(f"Q2 {year - 1} sales report for the board")
    scan.scan(conn, docs, ai=False)
    assert search(conn, "find the Q2 report from last year", mode="bm25")[0].name == "b.txt"
    assert search(conn, "Q2 report this year", mode="bm25")[0].name == "a.txt"


def test_macos_resource_forks_are_not_read(tmp_path):
    # a zip made on a Mac carries ._name.png beside each picture: 200 bytes of metadata, not a picture
    (tmp_path / "form.png").write_bytes(b"x")
    (tmp_path / "._form.png").write_bytes(b"\x00\x05\x16\x07")
    assert [p.name for p in scan.iter_files(tmp_path)] == ["form.png"]
    from sniff.watch import relevant
    assert relevant(str(tmp_path / "form.png")) and not relevant(str(tmp_path / "._form.png"))
