"""Phase 1 on dev with one OCR reader (cls off), into .sniff/fast-dev.db; run from backend/."""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd().parent / "eval"))
import run_fastindex
from rapidocr_onnxruntime import RapidOCR
from sniff.ingest import ocr
M = Path(__file__).resolve().parents[2] / "models"
rec = {"cur": {"rec_model_path": str(M / "en_PP-OCRv5_rec_mobile.onnx"), "rec_keys_path": str(M / "ppocrv5_en_dict.txt")},
       "v6tiny": {"rec_model_path": str(Path(os.environ.get("OCR_BENCH", Path.home() / "scratch/ocr-bench")) / ".venv/lib/python3.12/site-packages/rapidocr/models/PP-OCRv6_rec_tiny.onnx")}}[sys.argv[1]]
eng = RapidOCR(intra_op_num_threads=4, inter_op_num_threads=4, use_cls=False, **rec)
ocr._engine = lambda: eng
run_fastindex.prepare(run_fastindex.ROOT / "data" / "synth" / "out", "dev")
