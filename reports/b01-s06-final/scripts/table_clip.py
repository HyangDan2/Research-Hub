"""How large are the tables AGTools returns per read page, against AGCore's 4,000-character table clip?"""
import sys,json,io; sys.path.insert(0,"/Volumes/Storage/CLDWS/wt-s06-agtools")
from pathlib import Path; import openpyxl, docx, tempfile
from app.knowledge.contracts import ReadRequest, DocumentRef
from app.knowledge.engines import xlsx_engine as X, docx_engine as D
d=Path(tempfile.mkdtemp())
w=openpyxl.Workbook(); a=w.active; a.append(["번호","항목","금액"]); [a.append([i,f"항목 {i}",i*10]) for i in range(1,601)]; w.save(d/"t.xlsx")
q=docx.Document(); t=q.add_table(rows=0,cols=3)
for i in range(300):
    c=t.add_row().cells; c[0].text=str(i); c[1].text=f"항목 {i}"; c[2].text=str(i*10)
q.save(d/"t.docx")
for eng,n in ((X,"t.xlsx"),(D,"t.docx")):
    cur=None; pages=0; full=seen=0
    while True:
        r=eng.read_path(d/n,DocumentRef(document_id="doc-1",name=n,mime_type="a",revision=1,content_hash="sha256:"+"0"*64,size_bytes=1),ReadRequest(document_id="doc-1",cursor=cur,max_chars=6000)); pages+=1
        def walk(ns):
            for k in ns:
                if k.table is not None: yield json.dumps(k.table.model_dump(mode="json"),ensure_ascii=False)
                yield from walk(k.children)
        for s in walk(r.nodes): full+=len(s); seen+=min(len(s),4000)
        cur=r.next_cursor
        if not cur or pages>60: break
    print(n,"pages",pages,"table chars",full,"passed to the model",seen,"truncated flag",r.truncated,r.warnings)
