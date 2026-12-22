import http.server,json,os,sys,threading,time,subprocess,hashlib,signal,psutil,httpx,shutil
from pathlib import Path
N=Path(__file__).parent; A=N/"pkg/app"; FE=A/"components/frontend"; ST=Path(os.environ.get("ST",N/"state")); got=[]; OUT=N/"saved"
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(s):
        got.append((time.time(),json.loads(s.rfile.read(int(s.headers["Content-Length"]))))); s.send_response(200); s.end_headers()
    def log_message(s,*a): pass
threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1",18799),H).serve_forever,daemon=True).start()
def instrument():
    shutil.copy(N/"probe.js",FE/"probe.js"); i=(FE/"index.html").read_text()
    if "probe.js" not in i: (FE/"index.html").write_text(i.replace("</body>",'<script src="/probe.js"></script></body>'))
    (FE/"probe-config.json").unlink(missing_ok=True)
def env(**k): return {**os.environ,"HDAI_HOME":str(N/"pkg"),"HDAI_STATE_DIR":str(ST),"HDAI_PROBE_FOLDER":str(N/"folder 한글"),"HDAI_PROBE_FILE":str(N/"folder 한글/메모.md"),"HDAI_PROBE_SAVE_DIR":str(OUT),"AGCORE_WORKSPACE_ALLOWED_ROOTS":f"workspace:{ST}/workspace:owner:rw,test:{N}:global:rw",**k}
def native(b): return subprocess.Popen([b],env=env(),stdout=open(N/"app.log","ab"),stderr=subprocess.STDOUT)
def cli(*a): return subprocess.run([str(N/"pkg/runtime/bin/python3.12"),"-P","-m","hdai.cli",*a],cwd=A,env={**env(),"PYTHONPATH":str(A),"HDAI_APP_DIR":str(A)},capture_output=True,text=True)
def until(f,t=90):
    end=time.time()+t
    while time.time()<end:
        r=f()
        if r: return r
        time.sleep(.1)
    raise SystemExit(f"TIMEOUT; got={json.dumps([g[1] for g in got],ensure_ascii=False)[-3000:]}")
def stage(n,t=90): return until(lambda:next((g for g in got if g[1]["stage"]==n),None),t)
def services(): 
    try: return json.loads((ST/"services.json").read_text())
    except Exception: return None
def sha(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        while b:=f.read(1<<20): h.update(b)
    return "sha256:"+h.hexdigest()
def watch(root):
    """Peak memory of the host, its services and the page process, sampled 50x/s."""
    names={}; samples=[]; me=psutil.Process(root)
    web0=set(p.pid for p in psutil.process_iter(["name"]) if "WebContent" in (p.info["name"] or ""))-watch.web
    def loop():
        while True:
            row={"host":0,"python":0,"page":0}
            try:
                row["host"]=me.memory_info().rss
                row["python"]=sum(p.memory_info().rss for p in me.children(recursive=True))
            except psutil.Error: pass
            for w in web0:
                try: row["page"]+=psutil.Process(w).memory_info().rss
                except psutil.Error: pass
            samples.append((time.time(),row)); time.sleep(.02)
    threading.Thread(target=loop,daemon=True).start(); return samples
watch.web=set(p.pid for p in psutil.process_iter(["name"]) if "WebContent" in (p.info["name"] or ""))
def peak(s,a,b):
    before=[r for t,r in s if t<=a][-1]; mid=[r for t,r in s if a<=t<=b] or [before]
    return {k:(round(before[k]/2**20),round(max(r[k] for r in mid)/2**20)) for k in before}
