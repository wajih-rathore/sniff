"""Urdu reading on urdu-set/: the shipped English reader, PaddleOCR's Arabic-script reader (lists Urdu), and both
(English first, lines it is unsure of re-read with the Arabic-script reader). rapidocr_onnxruntime 1.4.4, as shipped.
Prints CER (letters folded to Urdu forms, NFKC) and word recall (order-free), per font and variant, and s/image.
`english` instead runs the Arabic-script reader on the 44 English dev scans and photos."""
import os
import json, re, sys, time, unicodedata
from collections import Counter
from pathlib import Path
import numpy as np, yaml
from bidi.algorithm import get_display
from rapidocr_onnxruntime import RapidOCR

S = Path(os.environ.get("OCR_BENCH", Path.home() / "scratch/ocr-bench"))
M = Path(__file__).resolve().parents[2] / "models"
KEYS = S / "urdu-model/arabic_keys.txt"
if not KEYS.exists():
    KEYS.write_text("\n".join(yaml.safe_load((S / "urdu-model/inference.yml").read_text())["PostProcess"]["character_dict"]) + "\n")
kw = dict(intra_op_num_threads=4, inter_op_num_threads=4, use_cls=False)
EN = RapidOCR(rec_model_path=str(M / "en_PP-OCRv5_rec_mobile.onnx"), rec_keys_path=str(M / "ppocrv5_en_dict.txt"), **kw)
AR = RapidOCR(rec_model_path=str(S / "urdu-model/inference.onnx"), rec_keys_path=str(KEYS), **kw)
ARABIC = re.compile(r"[؀-ۿ]")
FOLD = str.maketrans({"ك": "ک", "ي": "ی", "ى": "ی", "ه": "ہ", "ة": "ہ", "ۀ": "ۂ"})


def norm(s): return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", s).translate(FOLD)).strip().lower()


def cer(a, b):
    a, b = norm(a), norm(b); prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1): cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1] / max(len(b), 1)


def recall(pred, gold):
    p, g = Counter(norm(pred).split()), Counter(norm(gold).split())
    return sum((p & g).values()) / max(sum(g.values()), 1)


def fix(t):  # the reader emits Arabic-script lines in visual order; bidi turns them back into reading order
    return get_display(t) if ARABIC.search(t) else t


def read(mode, data, floor=0.9):
    if mode in ("en", "ar"):
        out = (EN if mode == "en" else AR)(data)[0] or []
        return [fix(x[1]) if mode == "ar" else x[1] for x in out]
    # both: one detection, English reader on every line, Arabic-script reader on the lines English scores below floor
    e = EN
    img = e.load_img(data)
    img, _, _ = e.preprocess(img)
    img, _ = e.maybe_add_letterbox(img, {})
    boxes, _ = e.auto_text_det(img)
    if boxes is None:
        return []
    crops = e.get_crop_img_list(img, boxes)
    res = [list(r[:2]) for r in e.text_rec(crops, False)[0]]
    low = [i for i, r in enumerate(res) if r[1] < floor]
    if low:
        for i, r in zip(low, AR.text_rec([crops[i] for i in low], False)[0]):
            if r[1] > res[i][1]:
                res[i] = [fix(r[0]), r[1]]
    return [t for t, s in res if s >= 0.5]


if __name__ == "__main__":
    if sys.argv[1] == "english":
        sys.path.insert(0, str(S / "bin"))
        from bench import items, data
        for mode in ("en", "ar", "both"):
            ts, cs = [], []
            for r in items:
                b = data(r); t = time.perf_counter(); txt = " ".join(read(mode, b)); ts.append(time.perf_counter() - t)
                cs.append(cer(txt, r["text"]))
            print(json.dumps({"set": "english-dev", "mode": mode, "n": len(items), "s_mean": round(sum(ts) / len(ts), 2),
                              "CER": round(sum(cs) / len(cs), 4)}), flush=True)
        sys.exit()
    rows = [json.loads(l) for l in (S / "urdu-set/labels.jsonl").read_text().splitlines()]
    EN((S / "urdu-set" / rows[0]["file"]).read_bytes()); AR((S / "urdu-set" / rows[0]["file"]).read_bytes())  # warm up
    for mode in sys.argv[1:]:
        by = {}
        for r in rows:
            b = (S / "urdu-set" / r["file"]).read_bytes()
            t = time.perf_counter(); txt = " ".join(read(mode, b)); dt = time.perf_counter() - t
            gold = " ".join(r["lines"])
            for k in ("all", r["font"], r["variant"]):
                by.setdefault(k, []).append((cer(txt, gold), recall(txt, gold), dt))
            if r["file"] in ("u00-scan.png", "u01-photo.jpg"):
                print(mode, r["file"], "->", txt[:160], file=sys.stderr)
        for k, v in by.items():
            print(json.dumps({"mode": mode, "slice": k, "n": len(v), "CER": round(sum(x[0] for x in v) / len(v), 4),
                              "word_recall": round(sum(x[1] for x in v) / len(v), 4),
                              "s_mean": round(sum(x[2] for x in v) / len(v), 2)}, ensure_ascii=False), flush=True)
