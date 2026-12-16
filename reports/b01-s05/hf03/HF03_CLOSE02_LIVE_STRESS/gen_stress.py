"""Stress corpus for the live run: long Markdown (60k/150k/300k chars), a PDF and a DOCX attachment.
Each document hides one confirmation code in its LAST section, so an answer that names it proves the end was read."""
import json, sys
from pathlib import Path

import docx
import fitz

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
TOPICS = ["출장비", "숙박비", "보안 점검", "장비 교체", "교육 일정", "품질 감사", "고객 응대", "예산 집행", "재해 복구", "채용 절차"]


def section(doc_tag, i):
    t = TOPICS[i % len(TOPICS)]
    return (f"## {i}장 {t} 기준 ({doc_tag})\n"
            f"{i}장은 {t}에 관한 세부 기준을 정한다. 기준 번호 {doc_tag}-{i:03d}의 적용 대상은 {['본사', '지사', '연구소', '공장'][i % 4]}이며, "
            f"한도는 {(i * 37) % 900 + 100}만원, 승인권자는 {['팀장', '본부장', '대표'][i % 3]}이다. "
            f"예외는 사전 승인 후 {i % 7 + 1}일 이내에 보고한다. 점검 결과는 분기마다 기록하고, 위반 시 {i % 5 + 1}단계 조치를 따른다. "
            f"관련 서식은 {doc_tag}-F{i:03d}이며, 보관 기간은 {i % 10 + 1}년이다.\n")


def long_md(name, tag, target, code):
    parts, i = [f"# {name} ({tag})\n"], 1
    while sum(map(len, parts)) < target:
        parts.append(section(tag, i)); i += 1
    parts.append(f"## {i}장 마지막 장 (확인)\n이 문서의 최종 확인 코드는 {code}이다. 이 코드는 문서 끝까지 읽었는지 확인하는 데 쓴다.\n")
    text = "\n".join(parts)
    (OUT / f"{name}.md").write_text(text, encoding="utf-8")
    return {"file": f"{name}.md", "chars": len(text), "sections": i, "code": code}


meta = {"md": [long_md("규정집_60k", "A", 60_000, "ALPHA-7731"),
               long_md("규정집_150k", "B", 150_000, "BRAVO-4182"),
               long_md("규정집_300k", "C", 300_000, "CHARLIE-9057")]}

# PDF ~ 45 pages
pdf_lines = []
for i in range(1, 181):
    pdf_lines += section("P", i).replace("## ", "").split("\n")
pdf_lines += ["마지막 장 (확인)", "이 문서의 최종 확인 코드는 DELTA-2619이다."]
doc = fitz.open()
for start in range(0, len(pdf_lines), 40):
    page = doc.new_page()
    box = fitz.Rect(40, 40, 555, 800)
    page.insert_textbox(box, "\n".join(pdf_lines[start:start + 40]), fontname="korea", fontsize=7)
doc.save(str(OUT / "감사보고서.pdf"))
meta["pdf"] = {"file": "감사보고서.pdf", "pages": len(doc), "chars": sum(map(len, pdf_lines)), "code": "DELTA-2619"}

d = docx.Document()
d.add_heading("운영 매뉴얼 (D)", 0)
for i in range(1, 121):
    d.add_heading(f"{i}장 {TOPICS[i % len(TOPICS)]}", level=2)
    d.add_paragraph(section("D", i).split("\n", 1)[1])
d.add_heading("마지막 장 (확인)", level=2)
d.add_paragraph("이 문서의 최종 확인 코드는 ECHO-3348이다.")
d.save(str(OUT / "운영매뉴얼.docx"))
meta["docx"] = {"file": "운영매뉴얼.docx", "code": "ECHO-3348"}
(OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
print(json.dumps(meta, ensure_ascii=False))
