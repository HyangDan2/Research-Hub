"""WO-B01-S02 U2.5 §10: generated PDF fixtures (the original UAT PDF is not available)."""
import io
import re

import pymupdf as fitz


def _save(doc, **kw):
    buf = io.BytesIO(); doc.save(buf, **kw); doc.close(); return buf.getvalue()


def ko_en():
    doc = fitz.open(); page = doc.new_page()
    page.insert_text((50, 72), "English line U25-KOEN", fontsize=12)
    page.insert_text((50, 100), "한국어 문장 확인 U25-KO", fontsize=12, fontname="korea")
    return _save(doc)


def multi_page():
    doc = fitz.open()
    for n in range(1, 4):
        doc.new_page().insert_text((50, 72), f"Page {n} body U25-PAGE{n}")
    return _save(doc)


def multi_column():
    doc = fitz.open(); page = doc.new_page()
    for i in range(12):
        page.insert_text((50, 72 + 16 * i), f"Left column line {i} U25-LEFT")
        page.insert_text((320, 72 + 16 * i), f"Right column line {i} U25-RIGHT")
    return _save(doc)


def table():
    doc = fitz.open(); page = doc.new_page()
    rows = [("Item", "Qty", "Price"), ("Apple", "3", "1200"), ("Pear", "5", "900")]
    for r, row in enumerate(rows):
        for c, cell in enumerate(row):
            rect = fitz.Rect(50 + 120 * c, 72 + 24 * r, 170 + 120 * c, 96 + 24 * r)
            page.draw_rect(rect, color=(0, 0, 0), width=0.8)
            page.insert_text((rect.x0 + 6, rect.y0 + 16), cell)
    page.insert_text((50, 200), "Table caption U25-TABLE")
    return _save(doc)


def scanned():
    src = fitz.open(); src.new_page().insert_text((50, 72), "Scanned text U25-SCAN", fontsize=20)
    pix = src[0].get_pixmap(dpi=40); src.close()
    doc = fitz.open(); page = doc.new_page()
    page.insert_image(page.rect, stream=pix.tobytes("png"))
    return _save(doc)


def encrypted():
    doc = fitz.open(); doc.new_page().insert_text((50, 72), "Secret U25-ENC")
    return _save(doc, encryption=fitz.PDF_ENCRYPT_AES_256, user_pw="user-pw", owner_pw="owner-pw")


def truncated():
    data = multi_page()
    return data[: len(data) // 2]


def bad_xref():
    data = bytearray(multi_page())
    match = list(re.finditer(rb"startxref\s+(\d+)", bytes(data)))[-1]
    start, end = match.span(1)
    data[start:end] = b"9" * (end - start)
    xref = bytes(data).find(b"xref")
    if xref >= 0:
        data[xref:xref + 40] = b"#" * 40
    return bytes(data)


def damaged_garbage():
    import random
    rng = random.Random(25)
    return b"%PDF-1.7\n" + bytes(rng.randrange(256) for _ in range(4096))


FIXTURES = {"ko_en": ko_en, "multi_page": multi_page, "multi_column": multi_column, "table": table,
            "scanned_image_only": scanned, "encrypted": encrypted, "damaged_truncated": truncated,
            "damaged_bad_xref": bad_xref, "damaged_garbage": damaged_garbage}
