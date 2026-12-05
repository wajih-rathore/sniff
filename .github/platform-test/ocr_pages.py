"""Per-page view of eval/run_ocr.py: the same pages, RapidOCR and the OS engine, with CER, word recall and ms per page.
CER depends on reading order (label-then-value against value-then-label), so word recall (the share of the true words
the engine found, in any order) is printed next to it. Run from backend/: uv run --with winocr|ocrmac python ../.github/platform-test/ocr_pages.py"""
import json
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "eval"))  # run_ocr imports common from there
import run_ocr  # noqa: E402
from common import RESULTS, labels, path_of, stratified  # noqa: E402

from sniff.ingest import ocr  # noqa: E402


def recall(pred: str, gold: str) -> float:
    g, p = Counter(run_ocr.norm(gold).split()), Counter(run_ocr.norm(pred).split())
    return sum((g & p).values()) / max(sum(g.values()), 1)


items = stratified([l for l in labels("test") if l.get("format") in ("image", "pdf_scan") and l.get("text")], 40)
native = run_ocr.system_ocr()
if not native:
    sys.exit("no OS OCR wrapper installed")
rows = []
for l in items:
    data = run_ocr.image_bytes(path_of(l))
    t = time.perf_counter()
    a = ocr.image_bytes(data)
    ta = (time.perf_counter() - t) * 1000
    t = time.perf_counter()
    b = native[1](data)
    tb = (time.perf_counter() - t) * 1000
    rows.append({"file": l["file"], "format": l["format"], "cer_rapid": run_ocr.cer(a, l["text"]), "cer_os": run_ocr.cer(b, l["text"]),
                 "recall_rapid": recall(a, l["text"]), "recall_os": recall(b, l["text"]), "ms_rapid": ta, "ms_os": tb})
out = {"engine": native[0], "n": len(rows), "by_format": {}}
for fmt in (None, "image", "pdf_scan"):
    r = [x for x in rows if fmt is None or x["format"] == fmt]
    if r:
        out["by_format"][fmt or "all"] = {"n": len(r), **{k: round(statistics.mean(x[k] for x in r), 3) for k in ("cer_rapid", "cer_os", "recall_rapid", "recall_os")},
                                          "median_cer_rapid": round(statistics.median(x["cer_rapid"] for x in r), 3),
                                          "median_cer_os": round(statistics.median(x["cer_os"] for x in r), 3),
                                          "ms_rapid_p50": round(statistics.median(x["ms_rapid"] for x in r)), "ms_os_p50": round(statistics.median(x["ms_os"] for x in r))}
out["pages_os_worse_by_0.2"] = sum(1 for x in rows if x["cer_os"] - x["cer_rapid"] > 0.2)
out["pages_os_better_by_0.2"] = sum(1 for x in rows if x["cer_rapid"] - x["cer_os"] > 0.2)
print(json.dumps(out, indent=1))
RESULTS.mkdir(parents=True, exist_ok=True)
(RESULTS / "ocr_pages.json").write_text(json.dumps({**out, "rows": rows}, indent=1), encoding="utf-8")
