"""Small synthetic documents, one fact each. No real data."""
import io, sys
from pathlib import Path
FACT="승인된 예산은 1,250만원이며 담당 부서는 시설팀입니다."
QUOTE={"md":FACT,"txt":FACT,"docx":FACT,"pdf":"Approved budget is 12,500 USD.","pptx":FACT,"xlsx":"1250"}
def make(d):
    d=Path(d); d.mkdir(parents=True,exist_ok=True)
    (d/"short.md").write_text(f"# 회의 결과\n\n{FACT}\n\n## 일정\n\n착수일은 3월 2일입니다.\n",encoding="utf-8"); (d/"short.txt").write_text(FACT+"\n",encoding="utf-8")
    import docx; x=docx.Document(); x.add_heading("회의 결과",1); x.add_paragraph(FACT); x.save(d/"short.docx")
    import pymupdf; p=pymupdf.open(); g=p.new_page(); g.insert_text((72,90),"Meeting result",fontsize=18); g.insert_text((72,130),QUOTE["pdf"]); p.save(d/"short.pdf")
    from pptx import Presentation; q=Presentation(); s=q.slides.add_slide(q.slide_layouts[1]); s.shapes.title.text="회의 결과"; s.placeholders[1].text=FACT; q.save(d/"short.pptx")
    import openpyxl; w=openpyxl.Workbook(); a=w.active; a.title="예산"; a.append(["항목","금액"]); a.append(["시설",1250]); a.append(["장비",300]); w.save(d/"short.xlsx")
if __name__=="__main__": make(sys.argv[1])
