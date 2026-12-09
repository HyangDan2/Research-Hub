"""FIX-04 e2e (macOS host): start the candidate from several external working directories with the
launcher's environment and command line, and prove every service runs from the candidate."""
import json, os, shutil, subprocess, sys, time, urllib.request
from pathlib import Path
import psutil

app = Path(sys.argv[1]).resolve(); py = sys.argv[2]; repo = Path(sys.argv[3]).resolve(); work = Path(sys.argv[4]).resolve()
ports = ["--no-open", "--ui-port", "18800", "--dta-port", "18807", "--agtools-port", "18801", "--agcore-port", "18802"]
decoy = work / "외부 decoy dir"; (decoy / "hdai").mkdir(parents=True, exist_ok=True)
(decoy / "hdai" / "__init__.py").write_text(""); (decoy / "hdai" / "cli.py").write_text("print('DECOY'); raise SystemExit(99)\n")
for n, rel in (("CDXPilot0007", "provider_adapter"), ("AGPilot0005", "app"), ("AGPilot0006", "app")):
    (decoy.parent / n / rel).mkdir(parents=True, exist_ok=True)
results = []
def check(name, ok, detail=None):
    results.append({"check": name, "pass": bool(ok), "detail": detail}); print(("PASS " if ok else "FAIL ") + name, "" if ok else detail); return bool(ok)
def under(p): 
    try: Path(p).resolve().relative_to(app); return True
    except ValueError: return False
env = {k: v for k, v in os.environ.items() if not k.startswith(("HDAI_", "PYTHON"))}
env.update(PYTHONPATH=str(app), PYTHONUTF8="1", HDAI_APP_DIR=str(app), HDAI_STRICT_COMPONENTS="1")
def cli(cwd, *a, P=True):
    return subprocess.run([py, *(["-P"] if P else []), "-m", "hdai.cli", "--state-dir", str(work / "상태 state"), *a],
                          cwd=str(cwd), env=env, capture_output=True, text=True, encoding="utf-8", timeout=240)
for label, cwd in (("repo root (PO scenario)", repo), ("decoy dir with hdai/ + sibling repos", decoy), ("home dir", Path.home())):
    r = cli(cwd, "start", *ports)
    if not check(f"[{label}] start exit 0", r.returncode == 0, r.stderr[-800:]): continue
    info = json.loads(r.stdout); comps = info["components"]
    check(f"[{label}] hdai package + components inside candidate", all(under(v) for k, v in comps.items() if k != "python"), comps)
    procs = {}
    for name, rec in info["processes"].items():
        p = psutil.Process(rec["pid"]); procs[name] = {"cwd": p.cwd(), "cmdline": p.cmdline()[1:4]}
    check(f"[{label}] all 4 service processes run with cwd inside candidate", len(procs) == 4 and all(under(v["cwd"]) for v in procs.values()), procs)
    h = json.loads(urllib.request.build_opener(urllib.request.ProxyHandler({})).open("http://127.0.0.1:18800/health", timeout=10).read())
    check(f"[{label}] /health shell+agcore+dta+agtools ok", all(h.get(k) == "ok" for k in ("shell", "agcore", "dta", "agtools")), h)
    dta_log = (work / "상태 state" / "logs" / "dta.log").read_text("utf-8", "replace")
    check(f"[{label}] dta.log has no --gateway-root error", "--gateway-root" not in dta_log, dta_log[-300:])
    s = cli(cwd, "stop"); check(f"[{label}] stop exit 0, 4 pids", s.returncode == 0 and len(json.loads(s.stdout)["stopped_pids"]) == 4, s.stdout[-300:])
    time.sleep(1)
r = cli(decoy, "status", P=False)
check("[control] pre-FIX-04 command line (no -P) from decoy dir runs the decoy hdai", r.returncode == 99 and "DECOY" in r.stdout, r.stdout)
shadow = work / "repo-copy AGPilot0017"; shutil.copytree(Path(app) / "hdai", shadow / "hdai", dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
r = cli(shadow, "start", *ports, P=False)
check("[guard] repo hdai shadowing the candidate -> start refused (exit 3), nothing started", r.returncode == 3 and "hdai_package" in r.stderr, r.stderr[-400:])
import socket
def listening(port):
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", port)) == 0
busy = [p for p in (18800, 18801, 18802, 18807) if listening(p)]
check("ports 18800-18807 released at end", not busy, busy)
out = work / "launcher_isolation_e2e.json"
out.write_text(json.dumps({"app": str(app), "python": py, "passed": sum(r["pass"] for r in results), "total": len(results), "results": results}, ensure_ascii=False, indent=2))
print(f"{sum(r['pass'] for r in results)}/{len(results)} -> {out}")
sys.exit(0 if all(r["pass"] for r in results) else 1)
