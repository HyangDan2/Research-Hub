# 1,000 valid synthetic files, one unique marker each. No real data.
import sys,json,hashlib,pathlib,random,multiprocessing as mp,warnings; warnings.filterwarnings("ignore")
R=pathlib.Path(sys.argv[1]); K=[("xlsx",250),("docx",250),("pptx",250),("pdf",150),("md",60),("txt",40)]
def body(i,k,n): r=random.Random(f"{k}{i}"); return [f"Item {j} site {r.randint(1,99)} value {r.randint(100,99999)} status {r.choice(['open','closed','hold'])}" for j in range(n)]
def make(a):
    k,i=a; m=f"MARK-{k.upper()}-{i:04d}"; p=R/f"{k}-{i//50:02d}"/f"synthetic_{k}_{i:04d}.{k}"; p.parent.mkdir(parents=True,exist_ok=True); L=body(i,k,40)
    if k=="xlsx":
        import openpyxl; w=openpyxl.Workbook(); s=w.active; s.title="Data"; s.append(["marker",m]); s.append(["item","text","value"])
        for j,t in enumerate(L*3): s.append([j,t,j*7+i])
        w.save(p)
    elif k=="docx":
        import docx; d=docx.Document(); d.add_heading(f"Synthetic report {i}",1); d.add_paragraph(m); [d.add_paragraph(t) for t in L]; d.save(p)
    elif k=="pptx":
        from pptx import Presentation; d=Presentation()
        for n in range(4):
            s=d.slides.add_slide(d.slide_layouts[1]); s.shapes.title.text=f"Synthetic {i} slide {n+1}"; s.placeholders[1].text="\n".join(([m] if n==0 else [])+L[n*6:n*6+6])
        d.save(p)
    elif k=="pdf":
        import pymupdf; d=pymupdf.open()
        for n in range(3): g=d.new_page(); g.insert_text((50,60),"\n".join(([m] if n==0 else [])+L[n*13:n*13+13]),fontsize=10)
        d.save(p)
    else: p.write_text(f"# Synthetic {i}\n\n{m}\n\n"+"\n".join(L)+"\n",encoding="utf-8")
    b=p.read_bytes(); return {"path":str(p.relative_to(R)),"type":k,"marker":m,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
if __name__=="__main__":
    with mp.Pool(4) as q: rows=q.map(make,[(k,i) for k,n in K for i in range(n)],20)
    by={k:[sum(1 for r in rows if r["type"]==k),sum(r["bytes"] for r in rows if r["type"]==k)] for k,_ in K}
    json.dump({"files":len(rows),"bytes":sum(r["bytes"] for r in rows),"by_type_count_bytes":by,"rows":rows},open(sys.argv[2],"w"),indent=0); print(len(rows),by)
