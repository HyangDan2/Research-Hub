# Scenario B on the product page: register 1,000 files anew, open a needed file, ask a work question, then again warm.
# usage: uat_b.py <rep> <outdir> ; exit 9 on a rate limit
import sys,json,time,pathlib,threading,sqlite3,ctypes,re,random,shutil,subprocess
from playwright.sync_api import sync_playwright
REP=sys.argv[1]; O=pathlib.Path(sys.argv[2]); O.mkdir(parents=True,exist_ok=True)
S=pathlib.Path(__file__).parent.parent; ST=S/"t23/stateB"; SV=json.load(open(ST/"services.json")); UI=SV["urls"]["ui"]; PID=SV["pids"]; DB=ST/"agcore-state/workspace.db"
H=pathlib.Path.home()/"HDAI-UAT-24"; F=H/"jit"/f"files1000-{O.name}-{REP}"
if not F.exists(): F.parent.mkdir(exist_ok=True); subprocess.run(["cp","-cR",str(H/"files1000"),str(F)],check=True)
def item(k,i,j):
    r=random.Random(f"{k}{i}"); 
    for n in range(j+1): x=(r.randint(1,99),r.randint(100,99999),r.choice(["open","closed","hold"]))
    return x
x=item("docx",211,37); w=item("docx",211,12); p42=item("pdf",42,20); p43=item("pdf",42,33); m=item("md",33,31); m2=item("md",33,8)
sl=lambda n:[(j,*item("pptx",88,j)) for j in range((n-1)*6,n*6)]
PG=lambda n: rf"(?:{n}\s*(?:쪽|페이지)|(?:페이지|쪽|page)\W*{n}\b)"
Q={"0":("xlsx","synthetic_xlsx_0009 엑셀에서 item 번호가 50인 행의 text와 value를 확인해서 알려줘. 셀 위치도 알려줘.",[str(50*7+9),"53"],"같은 파일에서 item 번호가 51인 행도 알려줘.",[str(51*7+9)]),
"1":("xlsx","synthetic_xlsx_0137 엑셀에서 item 번호가 64인 행의 text와 value를 확인해서 알려줘. 셀 위치도 알려줘.",[str(64*7+137),"67"],"같은 파일에서 item 번호가 100인 행도 알려줘.",[str(100*7+137),"103"]),
"2":("pdf","MARK-PDF-0042 표식이 적힌 문서를 찾아서 그 문서의 Item 20 값과 상태, 그리고 몇 쪽에 있는지 알려줘.",[str(p42[1]),p42[2],PG(2)],"같은 문서의 Item 33도 알려줘. 몇 쪽인지도.",[str(p43[1]),p43[2],PG(3)]),
"3":("md","제목이 'Synthetic 33'인 메모에서 Item 31의 site와 value를 알려줘.",[str(m[0]),str(m[1])],"같은 메모의 Item 8도 알려줘.",[str(m2[0]),str(m2[1])]),
"4":("pptx","제목이 'Synthetic 88 slide 3'인 슬라이드를 찾아서 항목별 value와 status를 모두 알려줘.",[str(a[2]) for a in sl(3)],"바로 다음 슬라이드의 항목도 알려줘.",[str(a[2]) for a in sl(4)]),
"5":("docx",f"value가 {x[1]}인 항목이 어느 파일에 있는지 찾아서 파일 이름, Item 번호, site, status를 알려줘.",["0211","37",str(x[0]),x[2]],"그 파일의 Item 12도 알려줘.",[str(w[1]),w[2]])}
KIND,ASK,WANT,ASK2,WANT2=Q[REP]
class RU(ctypes.Structure): _fields_=[("uuid",ctypes.c_uint8*16)]+[(n,ctypes.c_uint64) for n in "utime stime pkg_wk int_wk pageins wired resident phys start exit cu cs cpk cint cpg cel dr dw".split()]
lib=ctypes.CDLL("/usr/lib/libproc.dylib"); tb=(ctypes.c_uint32*2)(); ctypes.CDLL(None).mach_timebase_info(tb); K=tb[0]/tb[1]/1e9
def ru(n):
    r=RU(); assert lib.proc_pid_rusage(PID[n],2,ctypes.byref(r))==0; return dict(cpu=(r.utime+r.stime)*K,rss=r.resident,dr=r.dr,dw=r.dw)
peak={}; stop=[False]
def mon():
    while not stop[0]:
        for n in ("agcore","agtools"): peak[n]=max(peak.get(n,0),ru(n)["rss"])
        time.sleep(.1)
def meter():
    peak.clear(); a={n:ru(n) for n in ("agcore","agtools")}; t=time.time()
    def end():
        b={n:ru(n) for n in a}; return dict(seconds=round(time.time()-t,2),**{n:dict(cpu_s=round(b[n]["cpu"]-a[n]["cpu"],2),read_mb=round((b[n]["dr"]-a[n]["dr"])/1e6,1),written_mb=round((b[n]["dw"]-a[n]["dw"])/1e6,1),rss_start_mb=round(a[n]["rss"]/1e6),rss_peak_mb=round(peak.get(n,b[n]["rss"])/1e6)) for n in a})
    return end
def q(sql,*a):
    c=sqlite3.connect(f"file:{DB}?mode=ro",uri=True,timeout=5)
    try: return c.execute(sql,a).fetchall()
    finally: c.close()
def counts(ws):
    st=dict(q("select ifnull(index_status,'none'),count(*) from workspace_file where workspace_id=? and kind='file' and deleted_at is null group by 1",ws)); one=lambda s:q(s,ws)[0][0]
    return dict(files=sum(st.values()),index_status=st,hashed=one("select count(*) from workspace_file_revision where workspace_id=?"),jobs=one("select count(*) from workspace_index_job where workspace_id=?"),chunks=one("select count(*) from workspace_chunk where workspace_id=?"))
R={"rep":REP,"kind":KIND}; END=("completed","partial","failed","cancelled"); ids=[]; known=set()
def limited(o): return bool(re.search(r'rate_limit|"upstream_status": 429|HTTP 429|too_many_requests',json.dumps(o,ensure_ascii=False)))
def ask(g,text,want):
    known.update(ids); posts=[]; h=lambda r: posts.append(r) if r.request.method=="POST" and r.url.endswith("/agent/runs") else None
    g.on("response",h); g.locator("textarea").first.fill(text); end=meter()
    g.evaluate("""()=>{const q=()=>document.querySelectorAll('.message-list article.message-assistant');const n=q().length;const t0=performance.now();const o=window.__t={first_text:null};const i=setInterval(()=>{const a=q();if(a.length>n){const m=a[a.length-1].querySelector('.assistant-markdown');if(m&&m.innerText.trim()){o.first_text=performance.now()-t0;clearInterval(i)}}},40)}""")
    t=time.time(); g.keyboard.press("Enter")
    while not posts and time.time()-t<40: g.wait_for_timeout(100)
    conv=posts[0].request.post_data_json.get("conversation_id"); rid=None
    while not rid and time.time()-t<60: g.wait_for_timeout(200); rid=next((i for i in ids if i not in known),None)
    known.add(rid); get=lambda u: g.evaluate("async u=>{const r=await fetch(u);return await r.json().catch(()=>null)}",u); r={}
    while time.time()-t<400:
        g.wait_for_timeout(500); r=get(f"/api/v1/agent/runs/{rid}?conversation_id={conv}") or {}
        if r.get("status") in END: break
    cost=end(); g.wait_for_timeout(1200); g.remove_listener("response",h); a=r.get("answer") or ""; plain=a.replace(",","")
    u=r.get("model_usage") or []
    return dict(request=text,run_id=rid,conversation=conv,status=r.get("status"),error=r.get("error"),seconds=cost["seconds"],first_text_ms=round(g.evaluate("window.__t").get("first_text") or -1),want=want,found=[v for v in want if re.search(v if v.startswith("(?:") else re.escape(v),plain)],answer=a,
        model_calls=len(u),tokens_in=sum(z.get("provider_prompt_tokens") or 0 for z in u),tokens_out=sum(z.get("provider_completion_tokens") or 0 for z in u),model_ms=[z.get("generation_ms") for z in u],model_errors=[z.get("error") for z in u if z.get("error")],
        tools=[dict(name=t["tool_name"],status=t["status"],ms=t["duration_ms"],arguments={k:v for k,v in (t["arguments"] or {}).items() if k!="workspace_id"}) for t in r.get("traces") or []],cost=cost,limited=limited(r))
with sync_playwright() as p:
    c=p.chromium.launch_persistent_context(str(S/"t24/browser"),viewport={"width":1440,"height":950}); c.set_default_timeout(15000); g=c.pages[0]; L=[]; seen=set(); g.on("dialog",lambda d:d.accept())
    g.on("request",lambda r:[ids.append(m) for m in re.findall(r"/agent/runs/(run-[A-Za-z0-9_-]+)",r.url)])
    def onr(r):
        if re.search(r"/workspaces/[^/]+/files(\?|$)",r.url) and r.request.method=="GET" and r.ok:
            try: b=r.json(); fs=b if isinstance(b,list) else b.get("files") or b.get("items") or b.get("entries") or []; L.append((time.time(),sum(1 for f in fs if f.get("kind")=="file"),re.search(r"/workspaces/([^/]+)/",r.url).group(1))); seen.update(f.get("name") for f in fs)
            except Exception: pass
    def open_file(t0):
        folder,name,mark="md-00","synthetic_md_0000.md","MARK-MD-0000"  # PDF and Office files have no preview in this UI
        if not g.get_by_role("button",name=name,exact=True).count(): g.locator(".ax-list .ax-row",has_text=folder).first.click()
        g.locator(".ax-list .ax-row",has_text=name).first.click(timeout=5000); s=time.time()
        try: g.wait_for_function("m=>{const p=document.querySelector('.ax-panel');if(p&&p.innerText.includes(m))return true;for(const f of document.querySelectorAll('.ax-panel iframe')){try{if(f.contentDocument.body.innerText.includes(m))return true}catch(e){}}return false}",arg=mark,timeout=8000,polling=30); ok=True
        except Exception: ok=False
        return dict(file=name,text_visible=ok,since_start=round(time.time()-t0,3),click_to_content=round(time.time()-s,3))
    g.on("response",onr); g.goto(UI); g.wait_for_selector("textarea"); g.wait_for_timeout(1500); ex=lambda: g.get_by_label("탐색기 펼치기").count() and g.get_by_label("탐색기 펼치기").first.click()
    threading.Thread(target=mon,daemon=True).start(); code=0
    try:
        ex(); g.locator(".ax-panel .ax-switch-btn").click(); g.get_by_text("연결 또는 만들기").click(); d=g.get_by_role("dialog",name="워크스페이스 폴더"); d.locator("input:not([type])").first.fill(str(F)); L.clear(); seen.clear(); old={x[0] for x in q("select workspace_id from workspace")}; end=meter(); t0=time.time(); d.locator("button.ws-btn-primary").last.click()
        # the folder that was open before stays on screen for a moment: count only the new one
        while not (F.name in g.locator(".ax-panel").inner_text() and g.locator(".ax-list .ax-row").count() and any(w not in old for _,_,w in L)) and time.time()-t0<60: g.wait_for_timeout(20)
        R["first_rows_shown"]=round(time.time()-t0,3); ws=q("select workspace_id from workspace where root_path=? and status!='deleted' order by created_at desc limit 1",str(F))[0][0]; assert ws not in old
        while time.time()-t0<60 and not any(n>=1000 and w==ws for _,n,w in L): g.wait_for_timeout(30)
        R["list_1000"]=next((round(t-t0,3) for t,n,w in L if n>=1000 and w==ws),None); R["list_growth"]=[(round(t-t0,2),n) for t,n,w in L if w==ws][:30]; g.wait_for_timeout(5000)
        R["registration_cost"]=end(); R["before_any_open"]=counts(ws); R["observed_before_open_s"]=round(time.time()-t0,1)
        t1=time.time(); R["first_open"]=open_file(t1); g.wait_for_timeout(1000); R["after_one_open"]=counts(ws); g.get_by_role("tab",name="파일",exact=True).click()
        g.get_by_label(f"{F.name} 새 대화").first.click(); g.wait_for_timeout(1200)
        R["cold"]=ask(g,ASK,WANT); R["after_cold"]=counts(ws); g.screenshot(path=str(O/f"{REP}.png"))
        if R["cold"]["limited"]: code=9
        else:
            R["warm"]=ask(g,ASK2,WANT2); code=9 if R["warm"]["limited"] else 0; g.screenshot(path=str(O/f"{REP}w.png"))
            L.clear(); t2=time.time(); g.reload(); g.wait_for_selector("textarea"); ex()
            while not any(n>=1000 and w==ws for _,n,w in L) and time.time()-t2<30: g.wait_for_timeout(20)
            R["warm_list_1000"]=round(time.time()-t2,3) if L else None
            try: g.wait_for_selector(".ax-list .ax-row"); R["warm_open"]=open_file(time.time())
            except Exception as e: R["warm_open"]=repr(e)[:200]
            R["at_end"]=counts(ws)
    except Exception as e: R["error"]=repr(e)[:600]; g.screenshot(path=str(O/f"{REP}_err.png")); code=code or 1
    finally:
        stop[0]=True; (O/f"{REP}.json").write_text(json.dumps(R,ensure_ascii=False,indent=1)); c.close()
b=lambda n:(R.get(n) or {})
print(REP,KIND,"list",R.get("list_1000"),"before",b("before_any_open"),"open",b("first_open"),R.get("error"))
for n in ("cold","warm"):
    z=b(n); print(" ",n,z.get("status"),z.get("seconds"),"s first",z.get("first_text_ms"),"calls",z.get("model_calls"),z.get("tokens_in"),z.get("tokens_out"),"want",z.get("want"),"found",z.get("found"),[(t["name"],t["ms"],t["arguments"]) for t in z.get("tools",[])]); print("    ",(z.get("answer") or "")[:260].replace("\n"," "))
print("  end",b("at_end")); sys.exit(code)
