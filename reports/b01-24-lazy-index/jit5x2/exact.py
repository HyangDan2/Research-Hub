# The exact 6 pins, no key and no model: start, page, registration, search, restart of one part, and what a whole semantic index costs to prepare
import json,pathlib,sqlite3,subprocess,time,ctypes,sys
from playwright.sync_api import sync_playwright
S=pathlib.Path(__file__).parent.parent; X=S/"t24/exact"; ST=X/"state"; PK=X/"pkg"; R={}; F=pathlib.Path.home()/"HDAI-UAT-24/jit/files1000-live2-1"
run=lambda *a: subprocess.run([str(PK/"hdai"),"--state-dir",str(ST),*a],capture_output=True,text=True,timeout=150)
class RU(ctypes.Structure): _fields_=[("uuid",ctypes.c_uint8*16)]+[(n,ctypes.c_uint64) for n in "utime stime pkg_wk int_wk pageins wired resident phys start exit cu cs cpk cint cpg cel dr dw".split()]
lib=ctypes.CDLL("/usr/lib/libproc.dylib"); tb=(ctypes.c_uint32*2)(); ctypes.CDLL(None).mach_timebase_info(tb); K=tb[0]/tb[1]/1e9
def ru(p): r=RU(); lib.proc_pid_rusage(p,2,ctypes.byref(r)); return ((r.utime+r.stime)*K,r.dw/1e6,r.resident/1e6)
q=lambda s,*a: sqlite3.connect(f"file:{ST/'agcore-state/workspace.db'}?mode=ro",uri=True,timeout=5).execute(s,a).fetchall()
sv=lambda: json.load(open(ST/"services.json"))
try:
    o=run("start","--no-open","--dta-port","8772"); R["start"]=o.returncode; assert not o.returncode,(o.stdout+o.stderr)[-600:]
    p0=sv()["pids"]; P=json.load(open(PK/"app/assembly-provenance.json")); R["pins"]={**{k:v["sha"] for k,v in P["components"].items()},"hdai":P["desktop"]["sha"]}
    with sync_playwright() as p:
        g=p.chromium.launch().new_page(viewport={"width":1440,"height":950}); g.set_default_timeout(15000); errs=[]; g.on("pageerror",lambda e: errs.append(str(e)[:200])); g.goto(sv()["urls"]["ui"]); g.wait_for_selector("textarea"); g.wait_for_timeout(1500)
        if g.get_by_label("탐색기 펼치기").count(): g.get_by_label("탐색기 펼치기").first.click()
        g.locator(".ax-panel .ax-switch-btn").click(); g.get_by_text("연결 또는 만들기").click(); d=g.get_by_role("dialog",name="워크스페이스 폴더"); d.locator("input:not([type])").first.fill(str(F)); d.locator("button.ws-btn-primary").last.click(); g.wait_for_timeout(6000)
        ws=q("select workspace_id from workspace where status!='deleted' order by created_at desc limit 1")[0][0]; c=lambda: dict(q("select ifnull(index_status,'none'),count(*) from workspace_file where workspace_id=? and kind='file' and deleted_at is null group by 1",ws))
        R["registered"]=c(); R["hashed"]=q("select count(*) from workspace_file_revision")[0][0]; R["jobs"]=q("select count(*) from workspace_index_job")[0][0]; R["rows_shown"]=g.locator(".ax-list .ax-row").count()
        r=run("restart","agcore"); p1=sv()["pids"]; R["restart_agcore"]=dict(exit=r.returncode,changed=[k for k in p0 if p0[k]!=p1[k]]); g.reload(); g.wait_for_selector("textarea"); g.wait_for_timeout(2000); R["after_restart"]=c()
        a={n:ru(p1[n]) for n in ("agcore","agtools")}; peak={n:0 for n in a}; t=time.time()
        R["index_request"]=g.evaluate("async u=>{const r=await fetch(u,{method:'POST',headers:{'content-type':'application/json'},body:'{}'});return r.status}",f"/api/v1/workspaces/{ws}/index/reindex")
        while time.time()-t<100:
            time.sleep(.5); k=c()
            for n in a: peak[n]=max(peak[n],ru(p1[n])[2])
            if not (k.get("PENDING") or k.get("INDEXING") or k.get("none")): break
        b={n:ru(p1[n]) for n in a}; R["index_prepare"]=dict(seconds=round(time.time()-t,1),status=c(),chunks=q("select count(*) from workspace_chunk")[0][0],chunk_chars=q("select sum(length(content)) from workspace_chunk")[0][0],**{n:dict(cpu_s=round(b[n][0]-a[n][0],1),written_mb=round(b[n][1]-a[n][1]),rss_peak_mb=round(peak[n])) for n in a}); R["page_errors"]=errs
        R["embedding"]=[tuple(x) for x in q("select * from workspace_meta where key like '%embed%' or key like '%index%'")][:5]
except Exception as e: R["error"]=repr(e)[:700]
finally: R["stop"]=run("stop").returncode; (S/"t24/exact.json").write_text(json.dumps(R,ensure_ascii=False,indent=1)); print(json.dumps(R,ensure_ascii=False,indent=1))
