"""SNIFF_OCR=system: the operating system's OCR, in RapidOCR's form, and RapidOCR whenever it cannot read an image.
The wrappers are faked with the result shapes of winocr 0.0.15 and ocrmac 1.0.1 (read from their source)."""
import io
import sys
import types

from PIL import Image

from sniff.ingest import ocr


def png():
    b = io.BytesIO()
    Image.new("RGB", (400, 200), "white").save(b, "PNG")
    return b.getvalue()


def word(text, x, y, w, h):
    return {"text": text, "bounding_rect": {"x": x, "y": y, "width": w, "height": h}}


def system(monkeypatch, platform):
    monkeypatch.setattr(sys, "platform", platform)
    monkeypatch.setattr(ocr, "SYSTEM", True)


def test_windows_ocr_lines_become_rapidocr_boxes(monkeypatch):
    result = {"text": "LESCO Amount due 1200", "lines": [
        {"text": "Amount due 1200", "words": [word("Amount", 10, 20, 60, 12), word("due", 75, 21, 30, 12), word("1200", 110, 20, 40, 12)]},
        {"text": "LESCO", "words": [word("LESCO", 10, 5, 50, 12)]}]}
    monkeypatch.setitem(sys.modules, "winocr", types.SimpleNamespace(recognize_pil_sync=lambda img, lang: result))
    system(monkeypatch, "win32")
    text, boxes = ocr.read(png())
    assert text == "LESCO\nAmount due 1200"  # top to bottom, whatever order the OS gave
    assert boxes[0] == (10, 20, 150, 33, "Amount due 1200") and ocr.has_text(png())


def test_apple_vision_lines_become_rapidocr_boxes(monkeypatch):
    class OCR:
        def __init__(self, img, recognition_level, language_preference):
            assert recognition_level == "accurate"

        def recognize(self, px):
            return [("Total 900", 0.9, (12.0, 40.0, 120.0, 55.0))]
    monkeypatch.setitem(sys.modules, "ocrmac", types.SimpleNamespace(ocrmac=types.SimpleNamespace(OCR=OCR)))
    system(monkeypatch, "darwin")
    assert ocr.read(png()) == ("Total 900", [(12.0, 40.0, 120.0, 55.0, "Total 900")])


def test_rapidocr_reads_what_the_system_ocr_cannot(monkeypatch):
    def no_english_pack(img, lang):
        raise AssertionError('Add-WindowsCapability -Online -Name "Language.OCR~~~en-US~0.0.1.0"')
    monkeypatch.setitem(sys.modules, "winocr", types.SimpleNamespace(recognize_pil_sync=no_english_pack))
    system(monkeypatch, "win32")
    monkeypatch.setattr(ocr, "_in_use", lambda: lambda data: ([([[0, 0], [90, 0], [90, 12], [0, 12]], "from RapidOCR", 0.9)], None))
    assert ocr.read(png())[0] == "from RapidOCR"
