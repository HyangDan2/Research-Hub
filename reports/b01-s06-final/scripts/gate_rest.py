"""B09 PDF/DOCX, D07 workflow guidance, D08 archive sync and recall, D06 expiry/renew in the UI. Mock model."""
from lib import *
import uuid,docx,pymupdf
from playwright.sync_api import sync_playwright
T=uuid.uuid4().hex[:4]; R="workspace_read_file"; P="system_task_plan_update"; bad=0; S=F.parent
def check(n,good,d=""):
    global bad; bad+=not good; print("PASS" if good else "FAIL",n,str(d)[:700],flush=True)
con=lambda scope:[P,{"plan":"확인","todos":[{"id":"t1","title":"확인","status":"pending"}],"contract":{"scope":scope,"deliverables":["값"],"completion_criteria":["근거 확인"]}}]
d=ST/"folders"/f"r{T}"; d.mkdir(); N=900
x=docx.Document(); p=pymupdf.open()
for i in range(1,N+1): x.add_paragraph(f"{i}번 설비의 점검 비용은 {i*13+7}원이며 담당은 {i%9}팀이고 점검 주기는 {i%12+1}개월입니다.")
x.save(d/"long.docx")
for q in range(0,N,30):
    g=p.new_page()
    for j in range(30): g.insert_text((60,60+j*24),f"Item {q+j+1} costs {(q+j+1)*13+7} USD and belongs to team {(q+j+1)%9}.",fontsize=11)
p.save(d/"long.pdf"); w,fs=folder(f"r{T}",2); cid=lambda:"r-"+uuid.uuid4().hex[:10]
def log(): return [json.loads(l) for l in open(S/"stub.log")]
for name,q,val,quote in (("long.docx","897번 설비의",f"{897*13+7}원",f"897번 설비의 점검 비용은 {897*13+7}원이며"),("long.pdf","Item 897",f"{897*13+7} USD",f"Item 897 costs {897*13+7} USD")):
    for _ in range(60):
        st=ok(c.get(f"{B}/workspaces/{w}/index/status")).json()
        if st["ready"]>=2: break
        time.sleep(.5)
    s=run(w,cid(),[con("targeted"),["workspace_search_text",{"query":q}]],json.dumps({"answer":val,"claims":[{"target":1,"value":val,"document_id":fs[name]["file_id"],"revision":1,"quote":quote}]},ensure_ascii=False)); check(f"B09 {name} targeted near the end",s["status"]=="completed" and val in s["answer"],[brief(s),traces(s)])
    n0=len(log()); s=run(w,cid(),[con("all"),[R,{"workspace_id":w,"path":name}]],"전체 확인.",limit=170); seen="".join(l["last"]+"".join(l.get("results",[])) for l in log()[n0:]); hit=sum((f"{i}번 설비" if "docx" in name else f"Item {i} costs") in seen for i in range(1,N+1))
    check(f"B09 {name} whole: every item reached the model, or the answer is not 'completed'",hit==N or s["status"]!="completed",[brief(s),s.get("partial_reasons"),"items seen",hit,"of",N])
with sync_playwright() as pw:
    b=pw.chromium.launch(); g=b.new_page(viewport={"width":1440,"height":900}); g.set_default_timeout(15000); reqs=[]; g.on("request",lambda q:reqs.append(json.loads(q.post_data)) if q.url.endswith("/agent/runs") and q.post_data else None)
    g.goto(U); g.wait_for_load_state("networkidle"); g.wait_for_timeout(800)
    def send(t):
        n=g.locator(".message-assistant").count(); g.locator("textarea").first.fill(t); g.keyboard.press("Enter"); g.wait_for_function("n=>document.querySelectorAll('.message-assistant').length>n",arg=n); g.wait_for_timeout(1500)
    send(msg(f"기억할 코드는 KX-{T} 입니다.",[],"기억했습니다."))
    for i in range(11): send(msg(f"잡담 {i}",[],f"답 {i}"))
    L=reqs[-1]; print("sync",{k:(v if k!="transcript" else len(v)) for k,v in (L.get("sync") or {}).items()})
    conv=L.get("session_id") or L.get("conversation_id"); r=c.get(f"{B}/conversations/{conv}/archive"); print("archive GET",r.status_code,r.text[:200])
    send(msg("처음에 말한 코드가 뭐였지?",[],"KX")); l=open(S/"last_messages.json").read(); check("D08 24 messages later the first one is still available to the model",f"KX-{T}" in l,len(l)); g.reload(); g.wait_for_timeout(1500); b.close()
print("failed",bad)
