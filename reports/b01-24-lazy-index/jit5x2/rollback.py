# Q-01: the S06 app opens a COPY of the state the candidate wrote. No key is entered, so no model or embedding call is possible.
import json,pathlib,shutil,sqlite3,subprocess,time,re,sys
from playwright.sync_api import sync_playwright
S=pathlib.Path(__file__).parent.parent; SRC=S/"t23/stateB"; W=S/"t24/rb"; ST=W/"state"; PK=W/"pkg"; OUT=S/"t24/rollback.json"; R={}
if W.exists(): shutil.rmtree(W)   # made by an earlier run of this script
W.mkdir(); subprocess.run(["cp","-cRp",str(S/"u19/app11/HDAI-B0.1-macos-arm64"),str(PK)],check=True)
shutil.copytree(SRC,ST,ignore=shutil.ignore_patterns("control","services.json","start.lock","logs","*.db","*.sqlite3","*-wal","*-shm"))
for d in [*SRC.rglob("*.db"),*SRC.rglob("*.sqlite3")]:
    a=sqlite3.connect(f"file:{d}?mode=ro",uri=True); b=sqlite3.connect(ST/d.relative_to(SRC)); a.backup(b); a.close(); b.close()
DB=ST/"agcore-state/workspace.db"
def q(sql,*a):
    c=sqlite3.connect(f"file:{DB}?mode=ro",uri=True,timeout=5)
    try: return c.execute(sql,a).fetchall()
    finally: c.close()
def counts(): 
    return dict(files=dict(q("select ifnull(f.index_status,'none'),count(*) from workspace_file f join workspace w using(workspace_id) where f.kind='file' and f.deleted_at is null and w.status!='deleted' group by 1")),no_hash=q("select count(*) from workspace_file f join workspace w using(workspace_id) where f.kind='file' and f.deleted_at is null and w.status!='deleted' and f.content_hash is null")[0][0],revisions=q("select count(*) from workspace_file_revision")[0][0],max_revision=q("select max(revision) from workspace_file")[0][0],jobs=dict(q("select state,count(*) from workspace_index_job group by 1")))
def per(): return {pathlib.Path(n or '-').name:c for n,c in q("select w.root_path,sum(f.content_hash is null) from workspace_file f join workspace w using(workspace_id) where f.kind='file' and f.deleted_at is null and w.status!='deleted' group by 1") if c}
R["before"]=counts(); R["before_unhashed_by_folder"]=per(); R["integrity"]=q("pragma integrity_check")[0][0]
src=lambda t: sqlite3.connect(f"file:{ST/'agcore-state/conversation_archive.sqlite3'}?mode=ro",uri=True).execute(t).fetchall()
R["archive_tables"]={n:src(f'select count(*) from "{n}"')[0][0] for (n,) in src("select name from sqlite_master where type='table' and name not like 'sqlite_%'")}
o=subprocess.run([str(PK/"hdai"),"--state-dir",str(ST),"start","--no-open","--dta-port","8771"],capture_output=True,text=True,timeout=120); R["start_exit"]=o.returncode
if o.returncode: R["start_error"]=(o.stdout+o.stderr)[-800:]
try:
    t0=time.time(); UI=json.load(open(ST/"services.json"))["urls"]["ui"]; R["timeline"]=[]
    with sync_playwright() as p:
        shutil.copytree(S/"t24/browser",W/"browser",ignore=shutil.ignore_patterns("Singleton*")); OLD=json.load(open(SRC/"services.json"))["urls"]["ui"]
        c0=p.chromium.launch_persistent_context(str(W/"browser")); z=c0.pages[0]; z.goto(OLD); z.wait_for_selector("textarea"); z.wait_for_timeout(2500)
        # the same question to the running candidate: runs from before its last restart, and from after it
        R["candidate_reads_runs"]={d:z.evaluate("async u=>(await fetch(u)).status",f"/api/v1/agent/runs/{x['run_id']}?conversation_id={x['conversation']}") for d in ("live","live2") for x in [json.load(open(S/f"t24/uatB/{d}/3.json"))["cold"]]}
        R["candidate_sessions"]=len([l for l in " \n".join(z.locator(".session-group-list").all_inner_texts()).splitlines() if l.strip()]); store=c0.storage_state(indexed_db=True); c0.close()
        for o in store["origins"]: o["origin"]=o["origin"].replace(OLD,UI)
        R["browser_store"]=[(o["origin"]==UI,len(o["localStorage"]),len(o.get("indexedDB") or [])) for o in store["origins"]]
        b=p.chromium.launch(); g=b.new_context(storage_state=store,viewport={"width":1440,"height":950}).new_page(); g.set_default_timeout(10000); bad=[]; g.on("response",lambda r: bad.append((r.status,re.sub(r"^https?://[^/]+","",r.url).split("?")[0])) if r.status>=400 else None)
        g.goto(UI); g.wait_for_selector("textarea"); g.wait_for_timeout(3000); R["sessions_listed"]=len([l for l in " \n".join(g.locator(".session-group-list").all_inner_texts()).splitlines() if l.strip()])
        api=lambda u,m="GET": g.evaluate("async([u,m])=>{const r=await fetch(u,{method:m});let b=null;try{b=await r.json()}catch(e){};return {s:r.status,b}}",[u,m])
        ws=q("select workspace_id,root_path from workspace where status!='deleted' and root_path like '%/files1000-live2-1' limit 1")[0]; fid=q("select file_id,rel_path from workspace_file where workspace_id=? and rel_path like 'md-01/%' and content_hash is null limit 1",ws[0])[0]
        for _ in range(3): R["timeline"].append((round(time.time()-t0,1),counts())); g.wait_for_timeout(2500)
        same=[]
        for f in sorted((S/"t24/uatB/live2").glob("[0-9].json")):
            d=json.load(open(f))
            for n in ("cold","warm"):
                x=api(f"/api/v1/agent/runs/{d[n]['run_id']}?conversation_id={d[n]['conversation']}"); same.append((x["s"],(x["b"] or {}).get("answer")==d[n]["answer"]))
        R["runs_read_by_s06"]=same
        g.locator(".session-group-list").get_by_text("synthetic_xlsx_0137").first.click(); g.wait_for_timeout(2500); R["conversation_text"]=g.inner_text(".message-list")[:300]
        if g.get_by_label("탐색기 펼치기").count(): g.get_by_label("탐색기 펼치기").first.click()
        g.wait_for_timeout(2000); R["rows_shown"]=g.locator(".ax-list .ax-row").count(); g.screenshot(path=str(S/"t24/rollback.png"))
        c=api(f"/api/v1/workspaces/{ws[0]}/files/{fid[0]}/content"); R["read_unhashed_file"]=dict(file=fid[1],status=c["s"],error=(c["b"] or {}).get("detail") if c["s"]>=400 else None)
        g.get_by_label("새로고침").first.click(); t1=time.time()
        while time.time()-t1<70:
            g.wait_for_timeout(3000); k=counts(); R["timeline"].append((round(time.time()-t0,1),k))
            if k["no_hash"]==0 and not k["jobs"].get("PENDING") and not k["jobs"].get("INDEXING"): break
        R["after"]=counts(); R["after_unhashed_by_folder"]=per(); c=api(f"/api/v1/workspaces/{ws[0]}/files/{fid[0]}/content"); R["read_after"]=c["s"]; R["http_errors"]=sorted({str(x) for x in bad})[:20]; b.close()
except Exception as e: R["error"]=repr(e)[:700]
finally:
    R["log_errors"]=sum(l.count("Traceback") for f in (ST/"logs").glob("*") for l in [f.read_text(errors="replace")]); R["stop"]=subprocess.run([str(PK/"hdai"),"--state-dir",str(ST),"stop"],capture_output=True,text=True).returncode
    OUT.write_text(json.dumps(R,ensure_ascii=False,indent=1)); t=R.pop("timeline",[]); print(json.dumps(R,ensure_ascii=False)); [print(x) for x in (t if len(t)<9 else t[:5]+t[-3:])]
