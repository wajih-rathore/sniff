"""RapidOCR 3.10 on the dev scans and photos: detector x reader combinations, seconds per item (warm) and CER."""
import json, sys, time
sys.path.insert(0, str(Path(__file__).parent))
from bench import items, data, cer, M
from rapidocr import RapidOCR, OCRVersion, ModelType, LangRec, LangDet

V4_DET = str(Path(__import__("rapidocr_onnxruntime").__file__).parent / "models/ch_PP-OCRv4_det_infer.onnx")
det, rec = sys.argv[1], sys.argv[2]  # det: v4 | tiny | small ; rec: v5en | tiny | small
p = {"Global.use_cls": False, "Global.log_level": "error",
     "EngineConfig.onnxruntime.intra_op_num_threads": 4, "EngineConfig.onnxruntime.inter_op_num_threads": 4}
if det == "v4":
    p |= {"Det.model_path": V4_DET, "Det.ocr_version": OCRVersion.PPOCRV4, "Det.model_type": ModelType.MOBILE, "Det.lang_type": LangDet.CH}
else:
    p |= {"Det.ocr_version": OCRVersion.PPOCRV6, "Det.model_type": ModelType(det), "Det.lang_type": LangDet.EN}
if rec == "v5en":
    p |= {"Rec.model_path": str(M / "en_PP-OCRv5_rec_mobile.onnx"), "Rec.rec_keys_path": str(M / "ppocrv5_en_dict.txt"),
          "Rec.ocr_version": OCRVersion.PPOCRV5, "Rec.model_type": ModelType.MOBILE, "Rec.lang_type": LangRec.EN}
else:
    p |= {"Rec.ocr_version": OCRVersion.PPOCRV6, "Rec.model_type": ModelType(rec), "Rec.lang_type": LangRec.EN}
e = RapidOCR(params=p)
blobs = [data(r) for r in items]
e(blobs[0])
ts, cs = [], []
for r, b in zip(items, blobs):
    t = time.perf_counter(); out = e(b); ts.append(time.perf_counter() - t)
    cs.append(cer(" ".join(out.txts or ()), r["text"]))
ts.sort()
print(json.dumps({"det": det, "rec": rec, "n": len(items), "s_mean": round(sum(ts) / len(ts), 2), "s_p50": round(ts[len(ts) // 2], 2),
                  "s_p95": round(ts[int(len(ts) * .95)], 2), "CER": round(sum(cs) / len(cs), 4)}), flush=True)
