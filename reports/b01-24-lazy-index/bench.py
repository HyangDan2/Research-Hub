# 1,000-file registration measured on the product page. usage: bench.py <label> <rep> <ui> <state-dir> [settle_seconds]
import sys,json,time,pathlib,threading,sqlite3,ctypes,subprocess,re
from playwright.sync_api import sync_playwright
import os; CLICK=os.environ.get("CLICK","1")=="1"
LB,REP,UI,ST=sys.argv[1:5]; SETTLE=float(sys.argv[5]) if len(sys.argv)>5 else 45; H=pathlib.Path(__file__).parent; F=pathlib.Path.home()/"HDAI-UAT-24/files1000"; O=H/"ev"/LB; O.mkdir(parents=True,exist_ok=True); DB=f"{ST}/agcore-state/workspace.db"
APP=pathlib.Path(ST).resolve().parent/"appB"
pid=next(int(l.split()[0]) for l in subprocess.run(["ps","-axo","pid=,command="],capture_output=True,text=True).stdout.splitlines() if "t23/appB" in l and "--port" in l and subprocess.run(["lsof","-a","-p",l.split()[0],"-d","cwd","-Fn"],capture_output=True,text=True).stdout.rstrip().endswith("agcore"))
class RU(ctypes.Structure): _fields_=[("uuid",ctypes.c_uint8*16)]+[(n,ctypes.c_uint64) for n in "utime stime pkg_wk int_wk pageins wired resident phys start exit cu cs cpk cint cpg cel dr dw".split()]
lib=ctypes.CDLL("/usr/lib/libproc.dylib"); tb=(ctypes.c_uint32*2)(); ctypes.CDLL(None).mach_timebase_info(tb)
def ru(): r=RU(); assert lib.proc_pid_rusage(pid,2,ctypes.byref(r))==0; k=tb[0]/tb[1]/1e9; return dict(cpu=(r.utime+r.stime)*k,rss=r.resident,dr=r.dr,dw=r.dw)
def q(sql,*a):
    c=sqlite3.connect(f"file:{DB}?mode=ro",uri=True,timeout=5)
    try: return c.execute(sql,a).fetchall()
    finally: c.close()
def counts(ws): 
    st=dict(q("select ifnull(index_status,'none'),count(*) from workspace_file where workspace_id=? and kind='file' and deleted_at is null group by 1",ws)); h=q("select count(*),ifnull(sum(size_bytes),0) from workspace_file_revision where workspace_id=?",ws)[0]
    return dict(files=sum(st.values()),status=st,hashed_files=h[0],hashed_bytes=h[1],jobs=dict(q("select state,count(*) from workspace_index_job where workspace_id=? group by 1",ws)),parsed_files=q("select count(distinct file_id) from workspace_chunk where workspace_id=?",ws)[0][0],chunks=q("select count(*) from workspace_chunk where workspace_id=?",ws)[0][0],embed_refused_files=q("select count(*) from workspace_file where workspace_id=? and index_error like 'embedding%'",ws)[0][0])
R={"label":LB,"rep":REP}; peak=[0]; stop=[False]
def mon():
    while not stop[0]: peak[0]=max(peak[0],ru()["rss"]); time.sleep(.1)
def open_file(g,folder,name,marker,t0):
    if not g.get_by_role("button",name=name,exact=True).count(): g.locator(".ax-list .ax-row",has_text=folder).first.click()
    g.locator(".ax-list .ax-row",has_text=name).first.click(timeout=5000); c=time.time(); g.wait_for_function("m=>{const p=document.querySelector('.ax-panel');if(p&&p.innerText.includes(m))return true;for(const f of document.querySelectorAll('.ax-panel iframe')){try{if(f.contentDocument.body.innerText.includes(m))return true}catch(e){}}return false}",arg=marker,timeout=15000,polling=30); e=time.time()
    return dict(since_register=round(e-t0,3),click_to_content=round(e-c,3))
with sync_playwright() as p:
    c=p.chromium.launch_persistent_context(str(H/"browser"),viewport={"width":1440,"height":950}); c.set_default_timeout(15000); g=c.pages[0]; L=[]; has=[False]; g.on("dialog",lambda d:d.accept())
    def onr(r):
        if re.search(r"/workspaces/[^/]+/files(\?|$)",r.url) and r.request.method=="GET" and r.ok:
            try: b=r.json(); fs=b if isinstance(b,list) else b.get("files") or b.get("items") or b.get("entries") or []; L.append((time.time(),sum(1 for f in fs if f.get("kind")=="file"))); has[0]=any(f.get("name")=="synthetic_md_0000.md" for f in fs)
            except Exception as e: L.append((time.time(),-1))
    g.on("response",onr); g.goto(UI); g.wait_for_selector("textarea"); g.wait_for_timeout(1500)
    try:
        ex=lambda: g.get_by_label("탐색기 펼치기").count() and g.get_by_label("탐색기 펼치기").first.click()
        ex()
        if g.get_by_label("files1000 새 대화").count():
            g.get_by_label("files1000 새 대화").first.click(); g.wait_for_timeout(1500); ex(); g.locator(".ax-panel .ax-switch-btn").click(); g.get_by_role("menuitem",name="연결 해제").click(); g.wait_for_timeout(4000)
        g.locator(".ax-panel .ax-switch-btn").click(); g.get_by_text("연결 또는 만들기").click(); d=g.get_by_role("dialog",name="워크스페이스 폴더"); d.locator("input:not([type])").first.fill(str(F)); L.clear(); has[0]=False
        a=ru(); threading.Thread(target=mon,daemon=True).start(); t0=time.time(); d.locator("button.ws-btn-primary").last.click()
        rows=lambda: g.locator(".ax-list .ax-row").count()
        while not rows() and time.time()-t0<60: g.wait_for_timeout(20)
        R["first_rows_shown"]=round(time.time()-t0,3); ws=q("select workspace_id from workspace where root_path=? and status!='deleted' order by created_at desc limit 1",str(F))[0][0]
        first=None; full=None; last=time.time()
        while time.time()-t0<(120 if CLICK else 12) and not (first and full):
            if not first and has[0]:
                try: first=open_file(g,"md-00","synthetic_md_0000.md","MARK-MD-0000",t0); g.get_by_role("tab",name="파일",exact=True).click()
                except Exception as e: R.setdefault("open_retry",[]).append(repr(e)[:160]); g.get_by_role("tab",name="파일",exact=True).click()
            if not full:
                full=next((round(t-t0,3) for t,n in L if n>=1000),None)
                if not full and CLICK and time.time()-last>.5: g.get_by_label("새로고침").first.click(); last=time.time()
            g.wait_for_timeout(50)
        R.update(first_file_open=first,ui_list_1000=full,list_growth=[(round(t-t0,2),n) for t,n in L][:40])
        if not CLICK: R["note"]="no manual refresh"; g.screenshot(path=str(O/f"{REP}.png")); g.get_by_label("새로고침").first.click(); g.wait_for_timeout(1500)
        R["open_other_types"]={k:open_file(g,f"{k}-00",f"synthetic_{k}_0000.{k}",f"MARK-{k.upper()}-0000",t0)["click_to_content"] for k in ("txt",) if not g.get_by_role("tab",name="파일",exact=True).click()}
        g.screenshot(path=str(O/f"{REP}.png")); R["at_list_ready"]=counts(ws)
        while time.time()-t0<SETTLE:
            k=counts(ws)
            if k["files"]>=1000 and not any(k["status"].get(s) for s in ("PENDING","INDEXING")) and time.time()-t0>15: break
            g.wait_for_timeout(1000)
        b=ru(); stop[0]=True; R.update(observed_seconds=round(time.time()-t0,1),background_done=not any(counts(ws)["status"].get(s) for s in ("PENDING","INDEXING")),after=counts(ws),cpu_seconds=round(b["cpu"]-a["cpu"],2),disk_read_mb=round((b["dr"]-a["dr"])/1e6,1),disk_written_mb=round((b["dw"]-a["dw"])/1e6,1),rss_start_mb=round(a["rss"]/1e6),rss_peak_mb=round(peak[0]/1e6))
        L.clear(); t1=time.time(); g.reload(); g.wait_for_selector("textarea"); ex()
        while not any(n>=1000 for _,n in L) and time.time()-t1<30: g.wait_for_timeout(20)
        R["warm_reload_list_1000"]=round(time.time()-t1,3); g.wait_for_selector(".ax-list .ax-row"); R["warm_file_open"]=open_file(g,"md-00","synthetic_md_0000.md","MARK-MD-0000",t1)
    except Exception as e: R["error"]=repr(e)[:500]; g.screenshot(path=str(O/f"{REP}_err.png"))
    finally:
        stop[0]=True
        try:
            ex(); g.locator(".ax-panel .ax-switch-btn").click(); g.get_by_role("menuitem",name="연결 해제").click(); g.wait_for_timeout(3000)
        except Exception as e: R["cleanup"]=repr(e)[:200]
        (O/f"{REP}.json").write_text(json.dumps(R,ensure_ascii=False,indent=1)); print(json.dumps(R,ensure_ascii=False)); c.close()
