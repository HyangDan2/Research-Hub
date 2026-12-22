"""B03/B12: runs that make no progress must stop by themselves, and every channel must report the same end. Mock model."""
from lib import *
import uuid,collections
T=uuid.uuid4().hex[:4]; d=ST/"folders"/f"loop{T}"; d.mkdir()
(d/"short.md").write_text("# 예산\n\n승인된 예산은 1,250만원이며 담당 부서는 시설팀입니다.\n")
(d/"long.md").write_text("# 장문\n\n"+"".join(f"## {i}절\n\n{i}번 항목의 금액은 {i*7}만원입니다. "+"설명 문장입니다. "*40+"\n\n" for i in range(1,121)))
w,fs=folder(f"loop{T}",2); R="workspace_read_file"; P="system_task_plan_update"
con=lambda scope:[P,{"plan":"확인","todos":[{"id":"t1","title":"확인","status":"pending"}],"contract":{"scope":scope,"deliverables":["예산"],"completion_criteria":["예산 확인"]}}]
def ends(r,conv):
    q={"conversation_id":conv}; rest=ok(c.get(f"{B}/agent/runs/{r}",params=q)).json(); ev=[]
    with c.stream("GET",f"{B}/agent/runs/{r}/events",params=q,timeout=20) as h:
        name=None
        for l in h.iter_lines():
            if l.startswith("event:"): name=l[6:].strip()
            elif l.startswith("data:"):
                try: x=json.loads(l[5:])
                except ValueError: continue
                ev.append((name or x.get("type"),x))
    t=ok(c.get(f"{B}/agent/runs/{r}/trajectory",params=q)).json()
    return rest,ev,t
def go(name,steps,final="확인했습니다.",want=None):
    conv="l-"+uuid.uuid4().hex[:10]; t0=time.time(); s=run(w,conv,steps,final,limit=170); r=s["run_id"]; rest,ev,t=ends(r,conv)
    tr=collections.Counter((a,b,e) for a,b,e in traces(s))
    TERM=("completed","partial","failed","cancelled"); last=[(n,x.get("status") or (x.get("data") or {}).get("status")) for n,x in ev][-2:]
    terms=[n for n,x in ev if any(n and n.endswith(k) for k in TERM) and "run" in n]
    print("==",name,f"{time.time()-t0:.1f}s",json.dumps(brief(s),ensure_ascii=False)[:330]); print("   calls",dict(tr)); print("   events",len(ev),"last",last,"terminal events",terms,"| trajectory",{k:t.get(k) for k in t if k in("status","terminal_status","outcome","final_status","run_status")}, list(t)[:14])
    return s,ev,t
rd=[R,{"workspace_id":w,"path":"short.md"}]
go("normal short read",[con("targeted"),rd])
go("same file read 25 times",[con("targeted")]+[rd]*25)
go("missing file asked 25 times",[con("targeted")]+[[R,{"workspace_id":w,"path":"없음.md"}]]*25)
go("search with no hits, new words each time, 25 times",[con("targeted")]+[["workspace_retrieve",{"query":f"zzqx{i}"}] for i in range(25)])
go("same first page of a long document 25 times (unread range)",[con("all")]+[[R,{"workspace_id":w,"path":"long.md","max_tokens":2000}]]*25)
go("evidence restore of an unknown reference 25 times",[con("targeted"),rd]+[["system_evidence_restore",{"reference":"ev-"+"a"*32,"revision":1,"sha256":"b"*64}]]*25)
