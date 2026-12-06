"""Synthetic Urdu documents (bills, rent agreements, fee vouchers, receipts, ID cards) with known text.
Nastaliq and Naskh fonts; each page also as a phone-photo-like copy (tilt, blur, noise, JPEG). Some lines are English.
Writes urdu-set/<id>.png|jpg and urdu-set/labels.jsonl (text in reading order, one line per entry)."""
import os
import json, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

OUT = Path(os.environ.get("OCR_BENCH", Path.home() / "scratch/ocr-bench")) / "urdu-set"
FONTS = {"nastaliq": (Path.home() / ".fonts/NotoNastaliqUrdu.ttf", 30, 2.3),
         "naskh": (Path(os.environ.get("OCR_BENCH", Path.home() / "scratch/ocr-bench")) / "fonts/NotoNaskhArabic-Regular.ttf", 30, 1.8)}
NAMES = ["محمد عمر", "عائشہ خان", "زینب علی", "احمد رضا", "فاطمہ نور", "بلال حسین", "حنا شیخ", "عثمان طارق", "سارہ اقبال", "حمزہ ملک"]
CITIES = ["لاہور", "کراچی", "اسلام آباد", "راولپنڈی", "پشاور", "ملتان", "فیصل آباد", "کوئٹہ"]
MONTHS = ["جنوری", "فروری", "مارچ", "اپریل", "مئی", "جون", "جولائی", "اگست", "ستمبر", "اکتوبر", "نومبر", "دسمبر"]
GRADES = ["نہم", "دہم", "ہشتم", "ہفتم"]


def doc(r: random.Random) -> list[str]:
    n1, n2 = r.sample(NAMES, 2)
    city, m, y = r.choice(CITIES), r.choice(MONTHS), r.choice([2025, 2026])
    date = lambda: f"{r.randint(1, 28)} {r.choice(MONTHS)} {r.choice([2024, 2025, 2026])}"
    amt = lambda lo, hi: f"{r.randint(lo, hi):,}"
    kind = r.choice(["bill", "rent", "fee", "receipt", "cnic"])
    if kind == "bill":
        return ["بجلی کا بل", f"صارف کا نام: {n1}", f"ریفرنس نمبر: {r.randint(10**13, 10**14 - 1)}",
                f"بل کا مہینہ: {m} {y}", f"واجب الادا رقم: {amt(1500, 25000)} روپے", f"آخری تاریخ: {date()}",
                f"پتہ: مکان نمبر {r.randint(1, 300)}، گلی نمبر {r.randint(1, 40)}، {city}",
                "مقررہ تاریخ کے بعد ادائیگی پر جرمانہ عائد ہوگا", f"Consumer ID: {r.randint(10**9, 10**10 - 1)}"]
    if kind == "rent":
        return ["کرایہ نامہ", f"مالک مکان: {n1}", f"کرایہ دار: {n2}", f"ماہانہ کرایہ: {amt(15000, 120000)} روپے",
                f"معاہدے کی مدت: {r.choice([6, 11, 12, 24])} ماہ", f"تاریخ آغاز: {date()}",
                f"زر ضمانت: {amt(30000, 300000)} روپے", "کرایہ ہر ماہ کی پانچ تاریخ تک ادا کیا جائے گا", f"شہر: {city}"]
    if kind == "fee":
        return ["فیس واؤچر", f"طالب علم کا نام: {n1}", f"والد کا نام: {n2}", f"جماعت: {r.choice(GRADES)}",
                f"ماہانہ فیس: {amt(2000, 30000)} روپے", f"آخری تاریخ: {date()}", "بینک: حبیب بینک لمیٹڈ",
                f"Voucher No. {r.randint(100000, 999999)}"]
    if kind == "receipt":
        items = r.sample(["آٹا", "چینی", "دودھ", "چاول", "گھی", "دال", "چائے", "انڈے"], 4)
        lines = ["رسید", f"دکان: {r.choice(['نور', 'مدینہ', 'الفلاح', 'رحمان'])} جنرل سٹور، {city}", f"تاریخ: {date()}"]
        lines += [f"{it}: {r.randint(80, 2500)} روپے" for it in items]
        return lines + [f"کل رقم: {amt(1000, 9000)} روپے", "خریداری کا شکریہ"]
    cnic = f"{r.randint(10000, 99999)}-{r.randint(10**6, 10**7 - 1)}-{r.randint(1, 9)}"
    return ["اسلامی جمہوریہ پاکستان", "قومی شناختی کارڈ", f"نام: {n1}", f"والد کا نام: {n2}", f"شناختی کارڈ نمبر: {cnic}",
            f"تاریخ پیدائش: {date()}", f"تاریخ اجراء: {date()}", f"تاریخ تنسیخ: {date()}", f"مستقل پتہ: {city}"]


def render(lines: list[str], font: str) -> Image.Image:
    path, size, lead = FONTS[font]
    f = ImageFont.truetype(str(path), size, layout_engine=ImageFont.Layout.RAQM)
    W, step = 1100, int(size * lead)
    im = Image.new("RGB", (W, 80 + step * len(lines)), "white")
    d = ImageDraw.Draw(im)
    for i, t in enumerate(lines):
        latin = t.isascii()
        kw = {} if latin else {"direction": "rtl", "language": "ur"}
        w = d.textlength(t, font=f, **kw)
        x = 60 if latin else W - 60 - w  # English lines left, Urdu lines right, as on real forms
        d.text((x, 40 + i * step), t, font=f, fill="black", **kw)
    return im


def photo(im: Image.Image, r: random.Random) -> Image.Image:
    im = im.rotate(r.uniform(-2, 2), expand=True, fillcolor=(235, 232, 225), resample=Image.BICUBIC)
    im = im.resize((int(im.width * .75), int(im.height * .75))).filter(ImageFilter.GaussianBlur(0.8))
    a = np.asarray(im).astype(np.int16) + np.random.default_rng(r.randint(0, 9999)).normal(0, 10, (im.height, im.width, 3)).astype(np.int16)
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    r, rows = random.Random(7), []
    for i in range(30):
        font = "nastaliq" if i % 2 == 0 else "naskh"
        lines = doc(r)
        im = render(lines, font)
        im.save(OUT / f"u{i:02d}-scan.png")
        photo(im, r).save(OUT / f"u{i:02d}-photo.jpg", quality=60)
        for v, ext in (("scan", "png"), ("photo", "jpg")):
            rows.append({"file": f"u{i:02d}-{v}.{ext}", "font": font, "variant": v, "lines": lines})
    (OUT / "labels.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows))
    print(len(rows), "images in", OUT)
