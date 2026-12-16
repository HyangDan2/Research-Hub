"""Reproducible WS-S corpus (WO 6.2, ADDENDUM AD-1.2): every name-trap file + 30 md/txt, 10 pdf, 5 docx.

Every "보고서" file carries the common phrase "분기 실적" (an unscoped search hits all of them) and a unique
marker, so a citation proves which file was used. WS-S8 is the E08 variant where only A_보고서.pdf is "A 보고서".
Usage: python gen_corpus.py <out_dir>
"""
import sys, unicodedata
from pathlib import Path

import docx
import fitz

out = Path(sys.argv[1])


def pdf(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open()
    for chunk in [lines[i:i + 30] for i in range(0, len(lines), 30)] or [[""]]:
        page = doc.new_page()
        page.insert_text((50, 60), "\n".join(chunk), fontname="korea", fontsize=10)
    doc.save(str(path))


def docx_file(path, paras):
    path.parent.mkdir(parents=True, exist_ok=True)
    d = docx.Document()
    for i, p in enumerate(paras):
        if i % 5 == 0:
            d.add_heading(f"{i // 5 + 1}장 {p[:12]}", level=1)
        d.add_paragraph(p)
    d.save(str(path))


def text(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")


def report(marker):
    return [f"{marker} 보고서", f"이번 분기 실적은 {marker} 기준으로 정리했다.", f"분기 실적 요약: 매출과 비용 ({marker}).",
            "세부 내용은 부록을 참조한다."]


def traps(root, full=True):
    pdf(root / "A_보고서.pdf", report("MARK-A-MAIN"))
    docx_file(root / "A 보고서 회의록.docx", report("MARK-A-MINUTES"))
    pdf(root / "A_보고서_부록.pdf", report("MARK-A-APPX"))
    pdf(root / "B_보고서.pdf", report("MARK-B"))
    if full:
        text(root / "a보고서.md", "\n\n".join(report("MARK-a-MD")))
        text(root / unicodedata.normalize("NFD", "분기_실적_정리.md"), "\n\n".join(report("MARK-NFD")))
        pdf(root / "2024" / "A_보고서.pdf", report("MARK-A-2024"))
        pdf(root / "2025" / "A_보고서.pdf", report("MARK-A-2025"))


def filler(root):
    topics = ["출장비 정산", "숙박비 상한", "보안 점검", "휴가 규정", "교육 계획", "장비 구매", "회의 운영", "채용 절차",
              "고객 응대", "품질 관리"]
    for i in range(30):
        t = topics[i % len(topics)]
        body = "\n\n".join(f"{t} 문서 {i} 문단 {j}: {t}에 관한 내용으로 규정 {i}-{j}를 설명한다." for j in range(6))
        text(root / "docs" / f"note_{i:02d}.{'md' if i % 2 == 0 else 'txt'}", body)
    for i in range(10):
        pdf(root / "pdf" / f"policy_{i:02d}.pdf", [f"정책 {i} 항목 {j}: {topics[(i + j) % 10]} 기준" for j in range(40)])
    for i in range(5):
        docx_file(root / "docx" / f"manual_{i}.docx", [f"매뉴얼 {i} 절 {j}: {topics[(i * 2 + j) % 10]} 절차" for j in range(15)])


if __name__ == "__main__":
    traps(out / "WS-S", full=True)
    filler(out / "WS-S")
    traps(out / "WS-S8", full=False)
    filler(out / "WS-S8")
    for ws in ("WS-S", "WS-S8"):
        files = [p for p in (out / ws).rglob("*") if p.is_file()]
        print(ws, len(files))
