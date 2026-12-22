"""Gate B: every short format is read through the product path and answered with an exact quote (Mock model)."""
import uuid, subprocess
from lib import *
from fixtures import QUOTE
LOG=F.parent/"stub.log"
w,files=folder("docs",6)
P="system_task_plan_update"; R="workspace_read_file"
con={"scope":"targeted","deliverables":["예산"],"completion_criteria":["예산 확인"]}
plan=[P,{"plan":"문서 확인","todos":[{"id":"t1","title":"예산 확인","status":"in_progress"}],"contract":con}]
cid=lambda:"c-"+uuid.uuid4().hex[:10]
VAL={"pdf":"12,500 USD","xlsx":"1250"}
def tool_results(): return json.loads(LOG.read_text().splitlines()[-1])["results"]
for ext,q in QUOTE.items():
    n="short."+ext; v=VAL.get(ext,"1,250만원"); f=files[n]
    claim=lambda quote,rev=1:json.dumps({"answer":f"예산은 {v}입니다.","claims":[{"target":1,"value":v,"document_id":f["file_id"],"revision":rev,"quote":quote}]},ensure_ascii=False)
    good=run(w,cid(),[plan,[R,{"workspace_id":w,"path":n}]],claim(q)); res=tool_results()[-1]
    bad=run(w,cid(),[plan,[R,{"workspace_id":w,"path":n}]],claim(q+" 없는 문장 "+v))
    rep=run(w,cid(),[plan]+[[R,{"workspace_id":w,"path":n}]]*8,claim(q))
    print("==",n,"| exact",good["status"],traces(good)[-1],"| invented",bad["status"],repr(bad["answer"][:70]),"| same read x8",rep["status"],len(traces(rep)),traces(rep)[-1][1:])
    if good["status"]!="completed": print("   ",json.dumps(brief(good),ensure_ascii=False)[:300]); print("   ",res[:900])
