"""The product path of SNIFF_OCR=system: sniff.ingest.ocr.read() on one test image, with the system engine (when
SNIFF_OCR=system) or Sniff's own. Run from backend/ with uv; prints the text and the milliseconds as JSON."""
import json
import sys
import time
from pathlib import Path

from sniff.ingest import ocr

root = Path(__file__).resolve().parents[2] / "data" / "synth" / "out"
rows = [json.loads(l) for l in (root / "labels.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
row = next(r for r in rows if r["split"] == "test" and r["format"] == "image" and r.get("text"))
data = (root / row["file"]).read_bytes()
ocr.read(data)  # warm up: the first call loads the engine
t = time.perf_counter()
text, lines = ocr.read(data)
print(json.dumps({"system": ocr.SYSTEM, "file": row["file"], "ms": round((time.perf_counter() - t) * 1000), "lines": len(lines), "text": text[:400]}))
sys.exit(0 if text.strip() else 1)
