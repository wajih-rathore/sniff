"""OCR backends on the dev scans and photos: seconds per item (warm) and CER. Same models for every engine."""
import json, re, sys, time
from pathlib import Path
import pymupdf
R = Path(__file__).resolve().parents[2]
SYN = R / "data/synth/out"
M = R / "models"
V5 = dict(rec_model_path=str(M / "en_PP-OCRv5_rec_mobile.onnx"), rec_keys_path=str(M / "ppocrv5_en_dict.txt"))
rows = [r for r in (json.loads(l) for l in (SYN / "labels.jsonl").read_text().splitlines() if l.strip()) if r["split"] == "dev"]
items = [r for r in rows if r.get("format") in ("image", "pdf_scan") and r.get("text")]

def data(r):
    p = SYN / r["file"]
    if p.suffix.lower() == ".pdf":
        with pymupdf.open(str(p)) as d:
            return d[0].get_pixmap(dpi=200).tobytes("png")
    return p.read_bytes()

def norm(s): return re.sub(r"\s+", " ", s.lower()).strip()
def cer(a, b):
    a, b = norm(a), norm(b); prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1): cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1] / max(len(b), 1)

def engine(name, threads):
    if name == "onnxruntime":
        from rapidocr_onnxruntime import RapidOCR
        return RapidOCR(intra_op_num_threads=threads, inter_op_num_threads=threads, use_cls=False, **V5)
    from rapidocr_openvino import RapidOCR
    return RapidOCR(inference_num_threads=threads, use_cls=False, **V5)

if __name__ == "__main__":
    name, threads = sys.argv[1], int(sys.argv[2])
    e = engine(name, threads)
    blobs = [data(r) for r in items]
    e(blobs[0])  # warm up
    ts, cs = [], []
    for r, b in zip(items, blobs):
        t = time.perf_counter(); out = e(b)[0] or []; ts.append(time.perf_counter() - t)
        cs.append(cer(" ".join(x[1] for x in out), r["text"]))
    ts.sort()
    print(json.dumps({"engine": name, "threads": threads, "n": len(items), "s_mean": round(sum(ts) / len(ts), 2),
                      "s_p50": round(ts[len(ts) // 2], 2), "s_p95": round(ts[int(len(ts) * .95)], 2), "CER": round(sum(cs) / len(cs), 4)}))
