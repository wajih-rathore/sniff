"""Turn a file into (page number, text) pairs. Pages with no text layer go through OCR.
The readers are imported when a file of their kind is read, not at start: an idle back end does not hold them."""
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path

from . import ocr

MIN_TEXT = 20  # fewer characters than this on a PDF page means it is a scan
IMAGES = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}
AHEAD = 4  # pictures the AI provider reads at once (Settings > AI > Read scans and photos)
_ahead: dict[str, Future] = {}
_pool: ThreadPoolExecutor | None = None


def read_ahead(path: Path) -> None:
    """Start reading a picture with the AI provider now, on its own thread: the provider reads several at once, so the
    scan finds it done when it gets there. Only the scan's thread calls this, ahead() and drop()."""
    global _pool
    _pool = _pool or ThreadPoolExecutor(AHEAD, thread_name_prefix="cloud-read")
    _ahead[str(path)] = _pool.submit(_by_cloud, path)


def ahead() -> int:
    return len(_ahead)


def drop(path: Path) -> None:
    """Forget a read started for a file the scan did not read after all (unchanged, renamed or gone)."""
    if f := _ahead.pop(str(path), None):
        f.cancel()


def _by_cloud(path: Path):
    """read_layout of a picture by the provider; None when it cannot read it now, and the scan reads it here as usual.
    A picture without text is never sent. shortcut: a file changed between this read and the scan's keeps this text
    until its next change; rare, as the scan is at most AHEAD files behind."""
    data = path.read_bytes()
    if not ocr.has_text(data):
        return [(1, "")], {1: []}
    text = ocr.cloud(data)
    return None if text is None else ([(1, text)], {1: []})


def read(path: Path) -> list[tuple[int, str]]:
    return read_layout(path)[0]


def read_layout(path: Path) -> tuple[list[tuple[int, str]], dict[int, list[tuple]]]:
    """(page, text) pairs, plus word or OCR boxes per page where the format has a layout (PDFs and images)."""
    ext = path.suffix.lower()
    if ext == ".pdf":
        return _pdf(path)
    if ext in IMAGES:
        if f := _ahead.pop(str(path), None):
            try:
                if (done := f.result()) is not None:
                    return done
            except OSError:
                pass  # read below, where a locked or missing file is reported as usual
        data = path.read_bytes()
        if not ocr.has_text(data):  # a photo without text, the same rows as a full read that finds none
            return [(1, "")], {1: []}
        text, boxes = ocr.read(data)
        return [(1, text)], {1: boxes}
    return _plain(path, ext), {}


def needs_ocr(path: Path) -> bool:
    """True for images and for PDFs whose first page has no text layer: the slow files, which a scan reads last.
    Only the first page is looked at, as this only decides the order."""
    ext = path.suffix.lower()
    if ext != ".pdf":
        return ext in IMAGES
    import pymupdf

    try:
        with pymupdf.open(str(path)) as doc:
            return len(doc[0].get_text().strip()) < MIN_TEXT
    except Exception:  # damaged, empty or held open: reading it will fail quickly wherever it comes
        return False


def _plain(path: Path, ext: str) -> list[tuple[int, str]]:
    if ext == ".docx":
        import docx

        d = docx.Document(str(path))
        parts = [p.text for p in d.paragraphs]
        parts += [cell.text for t in d.tables for row in t.rows for cell in row.cells]
        return [(1, "\n".join(p for p in parts if p.strip()))]
    if ext == ".pptx":
        from pptx import Presentation

        prs = Presentation(str(path))
        return [
            (i, "\n".join(sh.text_frame.text for sh in slide.shapes if sh.has_text_frame))
            for i, slide in enumerate(prs.slides, 1)
        ]
    return [(1, path.read_text(encoding="utf-8", errors="ignore"))]


def _pdf(path: Path):
    import pymupdf

    pages, boxes = [], {}
    with pymupdf.open(str(path)) as doc:
        for i, page in enumerate(doc, 1):
            text = page.get_text().strip()
            if len(text) < MIN_TEXT:
                # the pixels as they are: a PNG of the page took longer to write than the page to render
                text, boxes[i] = ocr.read(page.get_pixmap(dpi=200).pil_image())
            else:
                lines: dict[tuple, list] = {}  # words grouped into PyMuPDF's own lines
                for x0, y0, x1, y1, w, block, line, _ in page.get_text("words"):
                    lines.setdefault((block, line), []).append((x0, y0, x1, y1, w))
                boxes[i] = [(min(w[0] for w in ws), min(w[1] for w in ws), max(w[2] for w in ws), max(w[3] for w in ws),
                             " ".join(w[4] for w in ws)) for ws in lines.values()]
            pages.append((i, text))
    return pages, boxes


def chunk(pages: list[tuple[int, str]], size: int = 180, overlap: int = 30) -> list[tuple[int, str]]:
    """Split each page into overlapping windows of `size` words, keeping the page number."""
    out = []
    for page, text in pages:
        words = text.split()
        for i in range(0, max(len(words) - overlap, 1), size - overlap):
            if words[i : i + size]:
                out.append((page, " ".join(words[i : i + size])))
    return out
