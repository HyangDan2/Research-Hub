import json, time, sys, httpx
from pathlib import Path
F=Path(__file__).parent; ST=F/"state"; U="http://127.0.0.1:18780"; B=U+"/api/v1"
c=httpx.Client(timeout=90, trust_env=False)
def ok(r,*s): assert r.status_code in (s or (200,201,202)),(r.status_code,r.text[:500]); return r
def esc(x): return json.dumps(x,ensure_ascii=False).replace("!","\\u0021")
def msg(text,steps,final=None): return text+" [[S06 "+esc(steps)+"]]"+(f" [[FINAL {esc(final)}]]" if final is not None else "")
def run(ws,conv,steps,final=None,text="문서를 확인해 줘.",decide="approve",limit=60):
    r=ok(c.post(B+"/agent/runs",json={"message":msg(text,steps,final),**({"workspace_id":ws,"bind_workspace":True} if ws else {}),"conversation_id":conv})).json()["run_id"]
    end=time.time()+limit
    while time.time()<end:
        s=ok(c.get(f"{B}/agent/runs/{r}",params={"conversation_id":conv})).json()
        if s["status"]=="awaiting_approval":
            p=s["pending_approval"]; c.post(f"{B}/agent/runs/{r}/approve",params={"conversation_id":conv},json={"decision":decide,"expected_approval_id":p["approval_id"],"expected_args_hash":p["args_hash"]})
        elif s["status"] in ("completed","partial","failed","cancelled"): return s
        time.sleep(.2)
    raise AssertionError("timeout "+s["status"])
def brief(s): return {k:s.get(k) for k in ("status","outcome","error","error_code","stop_reason","reasons","partial","answer") if s.get(k) not in (None,"",[])}
def traces(s): return [(t.get("tool_name"),t.get("status"),t.get("error_code")) for t in s.get("traces") or []]
def folder(name,n=1):
    p=ST/"folders"/name; r=ok(c.post(B+"/workspaces/open-folder",json={"path":str(p),"name":name})).json()
    w=(r.get("workspace") or r)["workspace_id"]
    for _ in range(60):
        fs=ok(c.get(f"{B}/workspaces/{w}/files",params={"recursive":True})).json(); it=fs.get("files") or fs.get("items") or []
        if len(it)>=n: return w,{i.get("name"):i for i in it}
        time.sleep(.5)
    return w,{}
