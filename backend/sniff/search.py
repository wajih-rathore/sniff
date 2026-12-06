"""Hybrid search: BM25 keyword ranking and embedding similarity, fused with reciprocal rank fusion (RRF)."""
import difflib
import re
import sqlite3
from datetime import date
from pathlib import Path

from .ai import embed
from .schemas import Hit

RRF_K = 60
CANDIDATES = 50
STOP = {"a", "an", "the", "my", "our", "of", "for", "in", "on", "to", "and", "or", "is", "are", "what", "when",
        "where", "which", "who", "how", "much", "many", "do", "does", "did", "i", "we", "me", "with", "from", "this", "that"}


def fts_query(q: str, conn: sqlite3.Connection | None = None) -> str:
    """The words of q, ORed. With conn, a word the index does not have also brings the words it most likely meant."""
    words = [w for w in re.findall(r"\w+", q.lower()) if w not in STOP]
    if conn:
        words += [near for w in words for near in close_words(conn, w)]
    return " OR ".join(f'"{w}"' for w in dict.fromkeys(words))


def close_words(conn: sqlite3.Connection, w: str) -> list[str]:
    """Indexed words a typo most likely meant ("electrcity" -> "electricity"); none for a word the index has.
    shortcut: only words with the same first letter and length within 2 are compared (a typo in the first letter is
    not corrected); compare all words if that turns out to matter."""
    if len(w) < 4 or not w.isalpha():
        return []
    if conn.execute("SELECT 1 FROM chunks_vocab WHERE term=? UNION ALL SELECT 1 FROM names_vocab WHERE term=? LIMIT 1", (w, w)).fetchone():
        return []
    near = "SELECT term FROM {} WHERE term >= ? AND term < ? AND length(term) BETWEEN ? AND ?"
    args = (w[0], chr(ord(w[0]) + 1), len(w) - 2, len(w) + 2)
    terms = [r[0] for r in conn.execute(f"{near.format('chunks_vocab')} UNION {near.format('names_vocab')}", args * 2)]
    return difflib.get_close_matches(w, terms, n=2, cutoff=0.8)


def search(conn: sqlite3.Connection, q: str, k: int = 10, mode: str = "hybrid", names: bool = True) -> list[Hit]:
    """mode: hybrid | bm25 | vector (the last two exist so the evaluation can compare them). names: a file may match
    by its name (scan.add_name); False for passages an answer is written from."""
    q = re.sub(r"^\s*(open|show|find)\s+", "", q, flags=re.I) or q  # "open my passport" looks for the passport
    year = date.today().year  # "the Q2 report from last year" looks for 2025's
    q = re.sub(r"\blast year\b", str(year - 1), re.sub(r"\bthis year\b", str(year), q, flags=re.I), flags=re.I)
    scores: dict[int, float] = {}
    if mode in ("hybrid", "bm25") and (match := fts_query(q, conn)):
        words = set(re.findall(r"\w+", q.lower())) - STOP
        for table in ["chunks_fts"] + ["names_fts"] * names:  # file names rank on their own, then join the fusion
            rows = conn.execute(
                f"SELECT rowid AS id, text FROM {table} WHERE {table} MATCH ? ORDER BY bm25({table}) LIMIT ?",
                (match, CANDIDATES),
            ).fetchall()
            for rank, r in enumerate(rows):
                # a name holding every word of the query is what someone typing a file name wants: it counts double.
                # Always doubling names put dates and "scan" in names above page text (search eval R@5 0.833 -> 0.817)
                w = 2 if table == "names_fts" and words <= set(re.findall(r"\w+", r["text"].lower())) else 1
                scores[r["id"]] = scores.get(r["id"], 0) + w / (RRF_K + rank)
    if mode in ("hybrid", "vector"):
        rows = conn.execute(
            "SELECT chunk_id AS id FROM chunk_vec WHERE embedding MATCH ? AND k = ? ORDER BY distance",
            (embed.embed_query(q).tobytes(), CANDIDATES),
        ).fetchall()
        for rank, r in enumerate(rows):
            scores[r["id"]] = scores.get(r["id"], 0) + 1 / (RRF_K + rank)

    hits: dict[int, Hit] = {}  # best chunk per file
    for cid, score in sorted(scores.items(), key=lambda x: -x[1]):
        row = conn.execute(
            "SELECT c.file_id, c.page, c.text, f.path, f.doc_type, f.status='new' OR EXISTS(SELECT 1 FROM queue q WHERE q.file_id=c.file_id) AS reading "
            "FROM chunks c JOIN files f ON f.id=c.file_id WHERE c.id=?",
            (cid,),
        ).fetchone()
        if not row or row["file_id"] in hits:
            continue
        hits[row["file_id"]] = Hit(
            chunk_id=cid, file_id=row["file_id"], path=row["path"], name=Path(row["path"]).name, page=max(row["page"], 1),
            snippet=snippet(row["text"], q), score=round(score, 5), doc_type=row["doc_type"], reading=bool(row["reading"]),
        )
        if len(hits) == k:
            break
    return list(hits.values())


def snippet(text: str, q: str, width: int = 240) -> str:
    text = re.sub(r"\s*[-=*_.~]{4,}\s*", " ", text)  # drop separator lines like "-------" from receipts
    low = text.lower()
    positions = [low.find(w) for w in re.findall(r"\w+", q.lower()) if w not in STOP and low.find(w) >= 0]
    start = max(0, min(positions) - 60) if positions else 0
    return ("…" if start else "") + text[start : start + width] + ("…" if start + width < len(text) else "")
