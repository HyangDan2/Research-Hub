"""B06/B08/B09/B10, C01, C05: scripted model (Mock), real product path."""
from lib import *
import uuid
T=uuid.uuid4().hex[:4]; R="workspace_read_file"; P="system_task_plan_update"; bad=0
def check(n,good,d=""):
    global bad; bad+=not good; print("PASS" if good else "FAIL",n,str(d)[:500],flush=True)
con=lambda scope,*dl:[P,{"plan":"확인","todos":[{"id":"t1","title":"확인","status":"pending"}],"contract":{"scope":scope,"deliverables":list(dl) or ["예산"],"completion_criteria":["근거 확인"]}}]
d=ST/"folders"/f"c{T}"; d.mkdir()
(d/"A.md").write_text("# A안\n\nA안의 비용은 1,250만원입니다.\n"); (d/"B.md").write_text("# B안\n\nB안의 비용은 980만원입니다.\n")
sizes={60:0,150:0,300:0}
for k in sizes:
    out=[]; n=0; i=0
    while n<k*1000:
        i+=1; x=f"## {i}절\n\n{i}번 설비의 점검 비용은 {i*13+7}원입니다. 담당은 {i%9}팀이며 점검 주기는 {i%12+1}개월입니다.\n\n"; out.append(x); n+=len(x)
    (d/f"doc{k}k.md").write_text("".join(out)); sizes[k]=i
w,fs=folder(f"c{T}",5); print(sorted(fs)); cid=lambda:"c-"+uuid.uuid4().hex[:10]
def claims(*c): return json.dumps({"answer":" ".join(x[3] for x in c),"claims":[{"target":i+1,"value":x[1],"document_id":fs[x[0]]["file_id"],"revision":1,"quote":x[2]} for i,x in enumerate(c)]},ensure_ascii=False)
ca=("A.md","1,250만원","A안의 비용은 1,250만원입니다.","A안은 1,250만원,"); cb=("B.md","980만원","B안의 비용은 980만원입니다.","B안은 980만원으로 B안이 낮습니다.")
two=[con("targeted","A안 비용","B안 비용"),[[R,{"workspace_id":w,"path":"A.md"}],[R,{"workspace_id":w,"path":"B.md"}]]]
s=run(w,cid(),two,claims(ca,cb)); check("B10 two documents, both quoted: completed with the comparison",s["status"]=="completed" and "980" in s["answer"] and "1,250" in s["answer"],brief(s))
s=run(w,cid(),two,claims(ca)); check("B06 one of two sources missing: not completed",s["status"]=="partial",brief(s))
s=run(w,cid(),two,claims(ca,("B.md","890만원","B안의 비용은 890만원입니다.","B안은 890만원"))); check("B05 changed figure: not completed, false figure not shown","890" not in (s["answer"] or "") and s["status"]=="partial",brief(s))
s=run(w,cid(),[],"여기까지 쓰고 잘린 답",text="길게 써 줘. [[FIN length]]"); check("B08 output limit: partial, text kept, reason named",s["status"]=="partial" and "잘린 답" in s["answer"] and "output" in json.dumps(s.get("partial_reasons")),brief(s)|{"r":s.get("partial_reasons")})
for k,i in sizes.items():
    n=i-3; q=f"{n}번 설비의 점검 비용은 {n*13+7}원입니다."; name=f"doc{k}k.md"
    t0=time.time(); s=run(w,cid(),[con("targeted"),["workspace_search_text",{"query":f"{n}번 설비의"}]],claims((name,f"{n*13+7}원",q,f"{n*13+7}원입니다.")))
    check(f"B09 {k}k targeted question near the end",s["status"]=="completed" and f"{n*13+7}" in s["answer"],[f"{time.time()-t0:.1f}s",brief(s),traces(s)])
    open(S/"stub.log" if (S:=F.parent) else 0).read(); t0=time.time(); s=run(w,cid(),[con("all"),[R,{"workspace_id":w,"path":name}]],"전체 확인.",limit=170)
    L=[json.loads(x) for x in open(S/"stub.log") if '"source_range' in x.replace('\\\\"','"').replace('\\"','"')]
    rng=sorted({tuple(json.loads(x["last"].split('"source_range": ')[1].split("]")[0]+"]")) for x in L[-60:] if '"source_range": ' in x["last"]})
    check(f"B09 {k}k whole document",s["status"] in("completed","partial"),[f"{time.time()-t0:.1f}s",brief(s),s.get("partial_reasons"),"source chars",len((d/name).read_text()),"ranges",rng[-3:]])
# C01: switching A -> B -> A
W=[]
for x in "XY":
    e=ST/"folders"/f"{x}{T}"; e.mkdir()
    for i in range(400): (e/f"{x}{i:03}.md").write_text(f"# {x}{i}\n")
    W.append(folder(f"{x}{T}",400)[0])
def ls(i): t=time.time(); r=ok(c.get(f"{B}/workspaces/{i}/files",params={"recursive":True})).json(); it=r.get("files") or r.get("items"); return time.time()-t,{f["name"][0] for f in it},len(it)
r=[ls(i) for i in (W[0],W[1],W[0])]; check("C01 A-B-A listing: under 1 s, no foreign file",all(x[0]<1 for x in r) and [x[1] for x in r]==[{"X"},{"Y"},{"X"}],r)
# C05: attachment in a plain conversation
print("failed",bad)
