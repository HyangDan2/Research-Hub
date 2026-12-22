from lib_a import *
import subprocess
h=S/"home"; ws=ok(c.post(B+"/workspaces/open-folder",json={"path":str(h/"S06-UAT")})).json()["workspace_id"]
conv="home-1"
r,s=run(ws,conv,("mcp.text-sample.draft_text_report",{"title":"S06 확인","points":["하나","둘"],"output_path":"reports/s06.md"}),expect=("completed","partial","failed"))
print(s["status"],s["error"],s["answer"][:200],s["approval_decisions"])
it=items(conv); print("items",len(it)); f=h/"S06-UAT/reports/s06.md"
print("disk",f.exists()); 
if it: q=get(it[0]); print("download",q.status_code, sha(q.content)==sha(f.read_bytes())==it[0]["content_hash"])
print([l[:160] for l in subprocess.run(["ps","-axo","pid=,command="],capture_output=True,text=True).stdout.splitlines() if "text_report_server.py" in l])
