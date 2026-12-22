import ctypes,subprocess
from lib_a import *
lib=ctypes.CDLL("/usr/lib/libSystem.dylib")
lib.sandbox_check.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int]
def boxed(pid,op=None,path=None):
    return lib.sandbox_check(pid,None,0) if op is None else lib.sandbox_check(ctypes.c_int(pid),op.encode(),ctypes.c_int(1),ctypes.c_char_p(path.encode()))
for l in subprocess.run(["ps","-axo","pid=,command="],capture_output=True,text=True).stdout.splitlines():
    if "text_report_server.py" in l and "ps -" not in l:
        pid=int(l.split()[0]); print("child",pid,"sandboxed",boxed(pid))
        for p in (ST/"agcore-state"/"workspace.db",ST/"provider-registry.json",ST/"workflow_ledger.db",ST/"workspace",ST/"folders",Path.home()/".ssh"): print("  read denied" if boxed(pid,"file-read-data",str(p)) else "  READABLE",p.name)
        print("  sample script readable:",boxed(pid,"file-read-data",""+str(S)+"/rc/설치 본/HDAI-B0.1-macos-arm64/app/components/agcore/app/workflow/mcp_samples/text_report_server.py")==0)
w=ok(c.post(B+"/workspaces",json={"name":"chk"+time.strftime("%H%M%S")})).json()["workspace_id"]
for n,t in enumerate(("mcp.text-sample.other","no.such_tool")):
    cv=f"chk{n}{time.time()}"; r,s=run(w,cv,(t,{}),expect=("partial","failed","completed")); print(t,json.dumps(s,ensure_ascii=False)[:1800])
