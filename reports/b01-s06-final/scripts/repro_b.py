import uuid
from lib import *
import subprocess
subprocess.run([str(F/"dev/runtime/bin/python3.12"),str(F/"fixtures.py"),str(ST/"folders/docs")],check=True)
w,files=folder("docs",6); print(sorted(files))
P="system_task_plan_update"; R="workspace_read_file"
con={"scope":"targeted","deliverables":["예산"],"completion_criteria":["예산 확인"]}
plan=lambda st="pending",ev=(),**k:[P,{"plan":"문서 확인","todos":[{"id":"t1","title":"예산 확인","status":st,"evidence_call_ids":list(ev)}],**k}]
fid=files["short.md"]["file_id"]; read=[R,{"workspace_id":w,"path":"short.md"}]
ans="승인된 예산은 1,250만원입니다."
def show(n,s): print("==",n,json.dumps(brief(s),ensure_ascii=False)[:420]); print("  ",traces(s))
cid=lambda:"c-"+uuid.uuid4().hex[:10]
claim=json.dumps({"answer":ans,"claims":[{"target":1,"value":"1,250만원","document_id":fid,"revision":1,"quote":"승인된 예산은 1,250만원이며 담당 부서는 시설팀입니다."}]},ensure_ascii=False)
show("plan then read, no todo claims",run(w,cid(),[plan(contract=con),read],claim))
show("first plan already marks the todo completed, then read",run(w,cid(),[plan("completed",contract=con),read],claim))
show("same batch: plan completed citing the read, then read again",run(w,cid(),[[plan("completed",["$ID1"],contract=con),read]],claim))
show("read, then plan completed without the call id",run(w,cid(),[plan(contract=con),read,plan("completed")],claim))
show("no document: plan marks completed, plain answer",run(None,cid(),[plan("completed")],"안녕하세요. 정리했습니다.",text="할 일 두 가지를 정리해 줘."))
show("read without a plan first",run(w,cid(),[read,plan(contract=con),read],claim))
b=ok(c.post(B+"/workspaces/local-browser",json={"name":"브라우저폴더","client_handle_id":"browser-x","display_path":"x","entries":[{"path":"short.pdf","size_bytes":0,"text":None},{"path":"short.md","size_bytes":10,"text":"예산은 1,250만원"}]}))
bw=(b.json().get("workspace") or b.json())["workspace_id"]
show("browser-connected folder, PDF read",run(bw,cid(),[plan(contract=con),[R,{"workspace_id":bw,"path":"short.pdf"}]],ans))
