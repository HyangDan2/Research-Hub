"""RC2 corrections on the unpacked macOS package, through the shell and the browser. Mock model; everything else is the product."""
import os, sqlite3, subprocess, sys, threading, traceback
import psutil
from lib_a import *
from playwright.sync_api import sync_playwright
T=time.strftime("%H%M%S"); TOOL="mcp.text-sample.draft_text_report"; PKG=S/"fin/설치 본/HDAI-B0.1-macos-arm64"
def ps(): return subprocess.run(["ps","-axo","pid=,command="],capture_output=True,text=True).stdout.splitlines()
def children(): return [l for l in ps() if "text_report_server.py" in l]
args=lambda path:{"title":"T","points":["a","b"],"output_path":path}
res=[]
def case(name):
    def deco(f):
        try: f(); res.append((name,"PASS"))
        except Exception: res.append((name,"FAIL")); globals().get("g") and g.screenshot(path=str(S/f"rc2/shots/fail_{len(res)}.png")); print("---",name); traceback.print_exc(limit=-3)
        print(res[-1][1],name,flush=True)
    return deco
W=ok(c.post(B+"/workspaces/new",json={"name":f"RC2-{T}","root_id":"test"})).json(); ws=W["workspace_id"]; d=ST/"folders"/W["name"]
db=ST/"agcore-state/workspace.db"
def sync(): c.post(f"{B}/workspaces/{ws}/sync"); time.sleep(3)
def files(): r=ok(c.get(f"{B}/workspaces/{ws}/files",params={"recursive":True})).json(); return {i["name"]:i for i in (r["items"] if isinstance(r,dict) else r)}
def content(fid,**kw): return f"{B}/workspaces/{ws}/files/{fid}/content"
BIG=160*1024*1024+123
@case("F-01 the child is gone when the folder connection returns; calls stay closed while it is connected")
def _():
    run(ws,f"r1-{T}",(TOOL,args("one.md"))); assert children()
    r=ok(c.post(B+"/workspaces/open-folder",json={"path":str(PKG/"app/components")})).json(); left=children(); print("children right after the response:",left); assert not left
    n=len([x for x in d.rglob("*.md")]); run(ws,f"r2-{T}",(TOOL,args("two.md")),expect=("completed","partial","failed")); assert len(list(d.rglob("*.md")))==n and items(f"r2-{T}")==[] and not children()
    ok(c.delete(f"{B}/workspaces/{r['workspace_id']}"),200,204); run(ws,f"r3-{T}",(TOOL,args("three.md"))); assert (d/"three.md").exists() and children()
@case("F-01 an unrelated folder leaves the running child alone")
def _():
    a=children(); assert a; (ST/"folders"/f"o-{T}").mkdir(); ok(c.post(B+"/workspaces/open-folder",json={"path":str(ST/"folders"/f"o-{T}")})); assert a==children()
big=d/"큰 자료.bin"; big.write_bytes(b"small")
(d/"처음부터 큰 자료.bin").write_bytes(os.urandom(1024)*(60*1024)); sync()
known=files(); print("listed:",sorted(known)); fid=known["큰 자료.bin"]["file_id"]
block=os.urandom(1024*1024)
with open(big,"wb") as h:
    for i in range(160): h.write(i.to_bytes(4,"big")+block[4:])
    h.write(b"z"*123)
H=hashlib.sha256()
with open(big,"rb") as h:
    while x:=h.read(1<<20): H.update(x)
want="sha256:"+H.hexdigest(); assert big.stat().st_size==BIG
procs={n:psutil.Process(p) for n,p in ((n,next(int(l.split()[0]) for l in ps() if f"--port {q}" in l and "uvicorn" in l)) for n,q in (("agcore",18782),("shell",18780)))}
def pull(out,limit=None):
    h=hashlib.sha256(); n=0
    with httpx.stream("GET",content(fid),timeout=120,trust_env=False) as r:
        out["status"]=r.status_code; out["header"]=r.headers.get("x-content-hash"); out["length"]=r.headers.get("content-length")
        for x in r.iter_bytes(1<<20):
            h.update(x); n+=len(x)
            if limit and n>=limit: out["left"]=n; return
    out["sha"]="sha256:"+h.hexdigest(); out["bytes"]=n
def held(): return [f for f in subprocess.run(["lsof","-nP","-p",str(procs["agcore"].pid)],capture_output=True,text=True).stdout.splitlines() if "download-temp" in f]
@case("F-03 160 MiB: hash equal, header equal, exact length (the limit is 50 MiB)")
def _(): o={}; pull(o); print(o); assert o=={"status":200,"header":want,"length":str(BIG),"sha":want,"bytes":BIG}
@case("F-03 four at once: hashes equal, peak memory growth small, no temporary file left")
def _():
    base={n:p.memory_info().rss for n,p in procs.items()}; peak=dict(base); stop=[False]; tmp=[0]
    def watch():
        while not stop[0]:
            for n,p in procs.items(): peak[n]=max(peak[n],p.memory_info().rss)
            time.sleep(.01)
    outs=[{} for _ in range(4)]; w=threading.Thread(target=watch); w.start(); ts=[threading.Thread(target=pull,args=(o,)) for o in outs]
    [t.start() for t in ts]; [t.join() for t in ts]; stop[0]=True; w.join(); time.sleep(.5)
    grow={n:round((peak[n]-base[n])/2**20,1) for n in base}; print("RSS MiB before",{n:round(v/2**20,1) for n,v in base.items()},"growth at peak",grow,"for 4 x 160 MiB")
    assert all(o.get("sha")==want for o in outs) and all(v<160 for v in grow.values()) and held()==[] and os.listdir(db.parent/"download-temp")==[]
@case("F-03 clients that leave free their place (12 in a row, limit 8)")
def _():
    for _ in range(12): o={}; pull(o,limit=3<<20); assert o["status"]==200
    time.sleep(1); assert held()==[]; o={}; pull(o); assert o["sha"]==want
@case("F-03 preview limit stays")
def _(): r=c.get(content(fid),params={"preview":"text"}); print(r.status_code,r.text[:120]); assert r.status_code==413
with sync_playwright() as p:
    b=p.chromium.launch(); g=b.new_context(viewport={"width":1440,"height":900},accept_downloads=True).new_page(); errs=[]; g.set_default_timeout(20000); g.on("pageerror",lambda e:errs.append(str(e)))
    g.goto(U); g.wait_for_load_state("networkidle"); g.wait_for_timeout(800); panel=g.locator(".ax-panel")
    if not panel.count(): g.get_by_label("탐색기 펼치기").click()
    panel.locator(".ax-switch-btn").click(); panel.get_by_role("menuitem",name=W["name"]).click(); g.wait_for_function("n=>document.querySelector('.ax-switch-btn .ax-name')?.textContent===n",arg=W["name"])
    def ask(path): g.locator("textarea").first.fill(msg("보고서를 저장해 줘.",("workspace.create_file",{"path":path,"content":"# 가\n"}))); g.keyboard.press("Enter"); g.get_by_role("button",name="이번 작업 승인",exact=True).last.click()
    @case("F-02 the list cannot be written: file kept, warning shown, no chip; the warning survives a reload")
    def _():
        x=sqlite3.connect(db,timeout=10); x.execute("CREATE TRIGGER uat_fail BEFORE INSERT ON conversation_deliverable BEGIN SELECT RAISE(ABORT,'test'); END"); x.commit()
        try: ask("경고.md"); w=g.locator(".ax-unlisted"); w.wait_for(); print(w.inner_text()); g.screenshot(path=str(S/"rc2/shots/f02_warning.png"))
        finally: x.execute("DROP TRIGGER uat_fail"); x.commit(); x.close()
        assert "산출물 목록에 올리지 못했습니다" in w.inner_text() and "경고.md" in w.inner_text() and g.locator(".ax-chip").count()==0 and (d/"경고.md").read_text()=="# 가\n"
        g.wait_for_timeout(1500); g.reload(); g.wait_for_load_state("networkidle"); g.locator(".ax-unlisted").wait_for(); assert g.locator(".ax-chip").count()==0
    @case("F-02 the next normal save is listed and has no warning of its own")
    def _(): ask("정상.md"); g.locator(".ax-chip").wait_for(); assert g.locator(".ax-chip").count()==1 and g.locator(".ax-unlisted").count()==1
    @case("F-03 browser download of the 160 MiB file")
    def _():
        if not panel.count(): g.get_by_label("탐색기 펼치기").click()
        panel.get_by_role("tab",name="파일",exact=True).click(); panel.get_by_text("큰 자료.bin",exact=True).first.click(); 
        with g.expect_download(timeout=90000) as dl: panel.locator(".ax-viewer").get_by_label("다운로드").click()
        h=hashlib.sha256(); f=Path(dl.value.path()); h.update(f.read_bytes()); assert "sha256:"+h.hexdigest()==want and dl.value.suggested_filename=="큰 자료.bin"
    @case("no page error")
    def _(): assert not errs,errs
    b.close()
print(); [print(s,n) for n,s in res]; sys.exit(any(s!="PASS" for _,s in res))
