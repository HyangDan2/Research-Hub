"""B07: a targeted answer that rests on one search or one retrieval, for text and parsed files. Mock model."""
from lib import *
import uuid
W=[x for x in ok(c.get(B+"/workspaces")).json()["items"] if x["name"].startswith("r") and len(x["name"])==5][-1]; w=W["workspace_id"]
d=Path(W["root"]["display_path"]) if W.get("root") else None; md=d/"plain.md"
if not md.exists(): md.write_text("# 표\n\n"+"\n\n".join(f"{i}번 설비의 점검 비용은 {i*13+7}원이며 담당은 {i%9}팀입니다." for i in range(1,300))); c.post(f"{B}/workspaces/{w}/scan"); time.sleep(4)
fs={i["name"]:i for i in ok(c.get(f"{B}/workspaces/{w}/files",params={"recursive":True})).json()["items"]}; print(sorted(fs)); bad=0
P=["system_task_plan_update",{"plan":"확인","todos":[{"id":"t1","title":"확인","status":"pending"}],"contract":{"scope":"targeted","deliverables":["값"],"completion_criteria":["근거 확인"]}}]
for name,q,val,quote in (("plain.md","290번 설비의",f"{290*13+7}원",f"290번 설비의 점검 비용은 {290*13+7}원이며"),("long.docx","897번 설비의",f"{897*13+7}원",f"897번 설비의 점검 비용은 {897*13+7}원이며"),("long.pdf","Item 897",f"{897*13+7} USD",f"Item 897 costs {897*13+7} USD")):
    if name not in fs: print("absent",name); continue
    for tool in ("workspace_search_text","workspace_retrieve"):
        for good in (True,False):
            v=val if good else ("9"+val); s=run(w,"t-"+uuid.uuid4().hex[:9],[P,[tool,{"query":q,"file_ids":[fs[name]["file_id"]]} if "retr" in tool else {"query":q}]],json.dumps({"answer":v,"claims":[{"target":1,"value":v,"document_id":fs[name]["file_id"],"revision":1,"quote":quote if good else quote.replace(val,v)}]},ensure_ascii=False))
            r=json.loads(open(F.parent/"stub.log").readlines()[-1])["results"][-1]; seen=quote in r
            right=(s["status"]=="completed")==(good and seen); bad+=not right; print("PASS" if right else "FAIL",name,tool,"true value" if good else "false value","quote in result",seen,s["status"],(s["answer"] or "")[:90].replace("\n"," ")); 
    if "-v" in sys.argv: print(r[:1200])
print("failed",bad)
