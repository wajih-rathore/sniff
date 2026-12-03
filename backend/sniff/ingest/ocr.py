import io
import math
import os
import threading
from functools import lru_cache
from pathlib import Path

from .. import config

IDLE = 300.0  # seconds without OCR before its models are dropped (about 30 MB); loading them again takes about 4 s
_timer: threading.Timer | None = None


@lru_cache(1)
def _engine():
    from rapidocr_onnxruntime import RapidOCR  # loads ONNX models, so only on first use

    # By default ONNX Runtime takes every core, which starves a chat model running beside it; -1 keeps that default
    n = int(os.environ.get("SNIFF_OCR_THREADS", "-1"))
    # use_cls: the angle classifier turns text lines it thinks are upside down. Documents are upright, and on the dev
    # set it turned more lines wrongly than rightly (CER 0.181 -> 0.174 without it, one more field read)
    # PP-OCRv5's English reader (downloaded on the first run, desktop.SETUP) keeps word spaces the bundled PP-OCRv4 one
    # drops ("WARRANTYCERTIFICATE"): dev CER 0.181 -> 0.140, fields with AI off 0.932 -> 0.979, same speed
    rec, keys = config.MODELS_DIR / "en_PP-OCRv5_rec_mobile.onnx", config.MODELS_DIR / "ppocrv5_en_dict.txt"
    v5 = {"rec_model_path": str(rec), "rec_keys_path": str(keys)} if rec.exists() and keys.exists() else {}
    return RapidOCR(intra_op_num_threads=n, inter_op_num_threads=n, use_cls=False, **v5)


def _in_use():
    """The engine, with the idle countdown started again."""
    global _timer
    if _timer:
        _timer.cancel()
    _timer = threading.Timer(IDLE, release)
    _timer.daemon = True
    _timer.start()
    return _engine()


def has_text(data: bytes, side: int = 1000) -> bool:
    """Text detection alone, on a copy at most `side` px long: about a fifth of a full read. Photo folders hold
    thousands of pictures without text, which then need no full-size pass. Smaller would not be faster, only
    blurrier: the detector enlarges the short side to 736 px anyway."""
    from PIL import Image

    img = Image.open(io.BytesIO(data))
    img.draft("RGB", (side, side))  # a JPEG is decoded at a fraction of its size
    img = img.convert("RGB")
    img.thumbnail((side, side))
    return bool(_in_use()(img, use_cls=False, use_rec=False)[0])


def read(data) -> tuple[str, list[tuple[float, float, float, float, str]]]:
    """Text in reading order, plus each OCR box as (x0, y0, x1, y1, text) for the layout checks in verify.py.
    data: the bytes of an image file, or a Pillow image (a rendered PDF page)."""
    result = _in_use()(data)[0] or []
    # scans and photos are often tilted a few degrees; turn the boxes back so a label and its value share a row
    angles = sorted(math.atan2(b[1][1] - b[0][1], b[1][0] - b[0][0]) for b, _, _ in result if abs(b[1][0] - b[0][0]) > 3 * abs(b[3][1] - b[0][1]))
    a = angles[len(angles) // 2] if angles else 0.0
    cos, sin = math.cos(a), math.sin(a)
    boxes = []
    for b, text, _ in result:
        pts = [(x * cos + y * sin, -x * sin + y * cos) for x, y in b]
        boxes.append((min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts), text))
    return join_lines(result), boxes


def release() -> None:
    """Drop the OCR models. The next image loads them again."""
    _engine.cache_clear()


def image_bytes(data: bytes) -> str:
    return read(data)[0]


def image_file(path: Path) -> str:
    return image_bytes(Path(path).read_bytes())


def join_lines(result: list) -> str:
    """RapidOCR returns boxes in no guaranteed order; rebuild lines top to bottom, left to right."""
    items = sorted(
        ((b[0][1] + b[2][1]) / 2, b[0][0], text, abs(b[2][1] - b[0][1]))
        for b, text, _score in result
    )
    lines, cur, cur_y, cur_h = [], [], 0.0, 0.0
    for y, x, text, h in items:
        if cur and abs(y - cur_y) > max(cur_h, h) * 0.5:
            lines.append(" ".join(t for _, t in sorted(cur)))
            cur = []
        if not cur:
            cur_y, cur_h = y, h
        cur.append((x, text))
    if cur:
        lines.append(" ".join(t for _, t in sorted(cur)))
    return "\n".join(lines)
