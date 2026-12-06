import io
import math
import os
import sys
import threading
import time
from functools import lru_cache
from pathlib import Path

from .. import config

IDLE = 300.0  # seconds without OCR before its models are dropped (about 30 MB); loading them again takes about 4 s
# SNIFF_OCR=system: the operating system's own OCR (Windows OCR through winocr, Apple Vision through ocrmac), which
# needs no models and runs in a fraction of a second; RapidOCR wherever it is missing or fails. Off by default until
# eval/run_ocr.py has measured it against RapidOCR on real Windows and Mac laptops.
SYSTEM = os.environ.get("SNIFF_OCR") == "system" and sys.platform in ("win32", "darwin")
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


PAUSE = 60.0  # after the cloud fails (no connection, a used-up free limit), this laptop reads for this long
_cloud_off_until = 0.0
_said: set[str] = set()


def cloud_on() -> bool:
    """Settings > AI > Read scans and photos is on, with a cloud provider."""
    from .. import ai_settings

    s = ai_settings.current()
    return bool(s.get("read_images")) and ai_settings.remote(s)


def cloud(data) -> str | None:
    """The picture's text read by the AI provider, when the user turned that on; None when it is off or failed, and
    this laptop reads it instead, so nothing is lost. data: image bytes or a Pillow image (a rendered PDF page)."""
    global _cloud_off_until
    if time.monotonic() < _cloud_off_until or not cloud_on():
        return None
    from .. import ai_settings
    from ..ai import llm

    try:
        return llm.read_image(_jpeg(data), llm.provider(ai_settings.current()))
    except llm.Unavailable as e:
        _cloud_off_until = time.monotonic() + PAUSE
        if str(e) not in _said:  # once per reason, into logs/backend.log
            _said.add(str(e))
            print(f"Reading with the AI provider failed ({e}); this laptop reads for the next {PAUSE:.0f} s", file=sys.stderr)
        return None


def _jpeg(data, side: int = 1600) -> bytes:
    """A JPEG at most `side` px long: a few hundred KB to upload instead of several MB. The providers scale larger
    pictures down to about this size anyway."""
    from PIL import Image

    img = Image.open(io.BytesIO(data)) if isinstance(data, (bytes, bytearray)) else data
    img.draft("RGB", (side, side))  # a JPEG is decoded at a fraction of its size
    img = img.convert("RGB")
    img.thumbnail((side, side))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=85)
    return out.getvalue()


def has_text(data: bytes, side: int = 1000) -> bool:
    """Text detection alone, on a copy at most `side` px long: about a fifth of a full read. Photo folders hold
    thousands of pictures without text, which then need no full-size pass. Smaller would not be faster, only
    blurrier: the detector enlarges the short side to 736 px anyway. The system OCR reads a whole page faster than
    this check, so with it every picture is read."""
    from PIL import Image

    if SYSTEM:
        return True
    img = Image.open(io.BytesIO(data))
    img.draft("RGB", (side, side))  # a JPEG is decoded at a fraction of its size
    img = img.convert("RGB")
    img.thumbnail((side, side))
    return bool(_in_use()(img, use_cls=False, use_rec=False)[0])


def read(data) -> tuple[str, list[tuple[float, float, float, float, str]]]:
    """Text in reading order, plus each OCR box as (x0, y0, x1, y1, text) for the layout checks in verify.py.
    data: the bytes of an image file, or a Pillow image (a rendered PDF page)."""
    if (text := cloud(data)) is not None:
        return text, []  # no boxes: the checks in verify.py use line order, as for Word files
    result = _system(data) if SYSTEM else None
    if result is None:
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


def _system(data) -> list | None:
    """The operating system's OCR, as RapidOCR's (box corners, text, score) lines; None if it cannot read this image
    (wrapper not installed, Windows without its English OCR pack, an image larger than it takes)."""
    from PIL import Image

    img = data if isinstance(data, Image.Image) else Image.open(io.BytesIO(data))
    try:
        if sys.platform == "win32":
            from winocr import recognize_pil_sync

            boxes = []
            for line in recognize_pil_sync(img.convert("RGB"), "en")["lines"]:
                r = [w["bounding_rect"] for w in line["words"]]
                boxes.append((min(b["x"] for b in r), min(b["y"] for b in r), max(b["x"] + b["width"] for b in r),
                              max(b["y"] + b["height"] for b in r), line["text"]))
        else:
            from ocrmac import ocrmac

            boxes = [(*box, text) for text, _, box in
                     ocrmac.OCR(img.convert("RGB"), recognition_level="accurate", language_preference=["en-US"]).recognize(px=True)]
    except Exception:
        return None
    return [([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], text, 1.0) for x0, y0, x1, y1, text in boxes]


def release() -> None:
    """Drop the OCR models. The next image loads them again."""
    _engine.cache_clear()
    give_back()


def give_back() -> None:
    """Hand memory Sniff freed back to the system, so an idle Sniff is small in Task Manager: Python and the C library
    keep freed memory for reuse otherwise (VM: 226 MB after 10 photos, 164 MB after releasing the models, 136 MB after
    this). Never fails: on a system without the call, memory stays as it was."""
    import ctypes
    import gc

    gc.collect()
    try:
        if sys.platform == "win32":  # pages nobody touched lately leave the working set; they come back on use
            k = ctypes.windll.kernel32
            k.SetProcessWorkingSetSize(k.GetCurrentProcess(), ctypes.c_size_t(-1), ctypes.c_size_t(-1))
        elif sys.platform == "darwin":
            ctypes.CDLL("libSystem.dylib").malloc_zone_pressure_relief(None, 0)
        else:
            ctypes.CDLL("libc.so.6").malloc_trim(0)
    except (OSError, AttributeError):
        pass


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
