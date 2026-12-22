"""A file edited outside the app (Word, Excel) and then asked about at once."""
from lib import *
import fixtures, uuid, docx, sys
d=ST/"folders"/("ext"+uuid.uuid4().hex[:4]); fixtures.make(d); w,fs=folder(d.name,6); time.sleep(3)
P=["system.task_plan_update",{"plan":"확인","todos":[{"id":"t1","title":"확인","status":"pending"}],"contract":{"scope":"targeted","deliverables":["확인"],"completion_criteria":["확인"]}}]
def edit(n,t):
    if n.endswith("docx"): x=docx.Document(); x.add_paragraph(t); x.save(d/n)
    else: (d/n).write_text(t+"\n",encoding="utf-8")
for n in ("short.docx","short.md"):
    for k in range(3):
        t=f"수정본 {k} 금액은 {k}00원입니다."; edit(n,t); s=run(w,"e-"+uuid.uuid4().hex[:8],[P,["workspace.read_file",{"path":n}]])
        r=[json.loads(l) for l in open(F.parent/"stub.log")][-1]["results"][-1]; print(n,k,traces(s)[-1],"new text seen:",t in r)
