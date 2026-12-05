"""Small vision-language OCR models through llama.cpp b12628 (llama-mtmd-cli), 4 threads, on the first N dev scans and
photos: seconds per page (model load excluded: timed from the CLI's own log) and CER against the labels."""
import os
import json, re, subprocess, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from bench import items, data, cer

BIN = str(Path(__file__).resolve().parents[2] / "models/llama/llama-b12628/llama-mtmd-cli")
V = Path(os.environ.get("OCR_BENCH", Path.home() / "scratch/ocr-bench")) / "vlm"
MODELS = {
    "granite-docling": ("granite-docling-258M-Q8_0.gguf", "mmproj-granite-docling-258M-Q8_0.gguf", "Convert this page to docling."),
    "lightonocr2": ("LightOnOCR-2-1B-Q8_0.gguf", "mmproj-LightOnOCR-2-1B-Q8_0.gguf", "Extract the text."),
    "paddleocr-vl": ("PaddleOCR-VL-1.8-GGUF.gguf", "PaddleOCR-VL-1.8-GGUF-mmproj.gguf", "OCR:"),
    "hunyuanocr": ("HunyuanOCR-Q8_0.gguf", "mmproj-HunyuanOCR-Q8_0.gguf", "Extract all the text in the image."),
}


def clean(s):  # drop DocTags/markdown/location tokens so only the words are compared
    s = re.sub(r"<loc_\d+>|<[^>]{1,40}>", " ", s)
    return re.sub(r"[#*|`]+", " ", s)


name, n = sys.argv[1], int(sys.argv[2])
m, mm, prompt = MODELS[name]
out = []
for r in items[:n]:
    with tempfile.NamedTemporaryFile(suffix=".png") as f:
        f.write(data(r)); f.flush()
        t = time.perf_counter()
        p = subprocess.run([BIN, "-m", str(V / m), "--mmproj", str(V / mm), "--image", f.name, "-p", prompt, "-t", "4",
                            "--temp", "0", "-n", "1200", "-c", "8192", "--no-warmup"]
                           + (["--jinja"] if name == "paddleocr-vl" else []), capture_output=True, text=True, timeout=1800)
        wall = time.perf_counter() - t
    log = p.stderr
    enc = sum(float(x) for x in re.findall(r"image slice encoded in (\d+) ms", log)) / 1000 or None
    dec = re.search(r"eval time =\s+([\d.]+) ms /\s+(\d+) runs", log)
    pp = re.search(r"prompt eval time =\s+([\d.]+) ms /\s+(\d+) tokens", log)
    load = re.search(r"load time =\s+([\d.]+) ms", log)
    text = p.stdout.strip()
    row = {"model": name, "file": r["file"], "rc": p.returncode, "wall_s": round(wall, 1),
           "load_s": round(float(load[1]) / 1000, 1) if load else None, "encode_s": enc,
           "prompt_s": round(float(pp[1]) / 1000, 1) if pp else None, "prompt_tok": int(pp[2]) if pp else None,
           "gen_s": round(float(dec[1]) / 1000, 1) if dec else None, "gen_tok": int(dec[2]) if dec else None,
           "CER": round(cer(clean(text), r["text"]), 4), "out": text[:200]}
    if p.returncode:
        row["err"] = log[-600:]
    print(json.dumps(row), flush=True)
