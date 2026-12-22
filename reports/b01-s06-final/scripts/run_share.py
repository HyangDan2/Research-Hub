"""X-01: CMD and Native on one state directory, both ways, started together, attached, stopped (synthetic state)."""
from drive import *
B=sys.argv[1]; shutil.rmtree(ST,ignore_errors=True); instrument(); (FE/"probe-config.json").write_text('{"stages":[]}'); F=N/"folder 한글"
start=("start","--no-open"); c=httpx.Client(timeout=60,trust_env=False)
def ui(): return services()["urls"]["ui"]
def spaces(): return sorted(w["name"] for w in c.get(ui()+"/api/v1/workspaces").json()["items"])
def models(): 
    r=json.loads((ST/"provider-registry.json").read_text()) if (ST/"provider-registry.json").exists() else None; return hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest()[:12] if r else None
def alive(): return sorted(services() and [p for p in services()["pids"].values() if psutil.pid_exists(p)] or [])
r=cli(*start); assert r.returncode==0,r.stderr; c.post(ui()+"/api/v1/workspaces/open-folder",json={"path":str(F),"name":"from-cmd"}); print("CMD adds a folder:",spaces())
# a model with a LAN address, through the DTA's own API as the settings page does it
import subprocess as sp; d=services()["urls"]["dta"]; print("model/LAN registration:",sp.run([sys.executable,str(N/"add_lan.py"),d],capture_output=True,text=True).stdout.strip()[-300:]); m=models()
pids=alive(); got.clear(); a=native(B); stage("idle"); print("Native attaches to it:",alive()==pids,"folders",spaces())
a.send_signal(signal.SIGTERM); a.wait(20); time.sleep(2); print("Native closed, CMD runtime still running:",alive()==pids)
print("CMD stop:",cli("stop").returncode); time.sleep(1); print("left:",[p for p in pids if psutil.pid_exists(p)])
got.clear(); a=native(B); stage("idle"); print("Native starts alone: folders",spaces(),"models same",models()==m and m is not None)
c.post(ui()+"/api/v1/workspaces",json={"name":"from-native"}); pids=alive(); r=cli(*start); print("CMD start while Native runs:",r.returncode,"same runtime",alive()==pids)
a.send_signal(signal.SIGTERM); a.wait(20); time.sleep(4); print("Native owner closed, left:",[p for p in pids if psutil.pid_exists(p)])
r=cli(*start); print("CMD again: folders",spaces(),"models same",models()==m); cli("stop"); time.sleep(1)
got.clear(); a=native(B); b=native(B); q=threading.Thread(target=cli,args=start); q.start(); until(lambda:sum(g[1]["stage"]=="idle" for g in got)>=2,150); q.join()
n=[p.pid for p in psutil.process_iter(["cmdline"]) if str(N/"pkg/runtime") in " ".join(p.info["cmdline"] or []) and "uvicorn" in " ".join(p.info["cmdline"] or [])]
print("two Native + one CMD at once: uvicorn processes",len(n),"(agtools, agcore, shell = 3) origins",len({ui()}))
for p in (a,b): p.send_signal(signal.SIGTERM)
for p in (a,b): p.wait(25)
cli("stop"); time.sleep(5); print("all closed, left:",[p for p in n if psutil.pid_exists(p)])
