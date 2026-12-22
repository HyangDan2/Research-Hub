import hashlib, json, time, httpx
from pathlib import Path
S=Path(__file__).parent; ST=S/"state_a"; U="http://127.0.0.1:18780"; B=U+"/api/v1"
c=httpx.Client(timeout=60, trust_env=False)
def ok(r,*s): assert r.status_code in (s or (200,201,202)),(r.status_code,r.text[:400]); return r
sha=lambda b: "sha256:"+hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
def msg(text,*steps): return text+" [[S06 "+json.dumps(steps,ensure_ascii=False).replace("!","\\u0021")+"]]"
def run(ws,conv,*steps,expect=("completed",),text="보고서를 저장해 줘."):
    r=ok(c.post(B+"/agent/runs",json={"message":msg(text,*steps),"workspace_id":ws,"conversation_id":conv,"bind_workspace":True})).json()["run_id"]
    for _ in range(240):
        s=ok(c.get(f"{B}/agent/runs/{r}",params={"conversation_id":conv})).json()
        if s["status"]=="awaiting_approval":
            p=s["pending_approval"]; c.post(f"{B}/agent/runs/{r}/approve",params={"conversation_id":conv},json={"decision":"approve","expected_approval_id":p["approval_id"],"expected_args_hash":p["args_hash"]})
        elif s["status"] in ("completed","partial","failed","cancelled"): 
            assert s["status"] in expect,(s["status"],json.dumps(s,ensure_ascii=False)[:1500]); return r,s
        time.sleep(.25)
    raise AssertionError("timeout")
items=lambda conv: ok(c.get(f"{B}/conversations/{conv}/deliverables")).json()["items"]
def get(i,pin=True,**kw): return c.get(f"{B}/workspaces/{i['workspace_id']}/files/{i['file_id']}/content",params={**({"revision":i["revision"],"content_hash":i["content_hash"]} if pin else {}),**kw})
