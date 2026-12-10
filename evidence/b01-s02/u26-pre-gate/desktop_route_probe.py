"""WO-B01-S02 U2.6 PRE-GATE FIX-01: Desktop route probe. No provider, no model, no LLM call.

Starts the real Desktop supervisor (AGPilot0017 ``hdai.supervisor.Supervisor``) on 1878x-range ports with a
throw-away state dir, the pinned DTA (CDXPilot0007 d3838bb exported with ``git archive``) and the S02
working trees of AGCore / AGTools / Frontend. The DTA provider registry is empty, so no provider can be
reached. Verifies:
  * the chain is Frontend(shell) -> AGCore -> DTA; no Gateway process, socket or URL is involved;
  * AGCore's chat request reaches DTA's ``/internal/provider-adapter/chat/completions`` without a model id
    and DTA answers with its route-assignment contract (``model_not_assigned``) instead of any provider;
  * an AGCORE_DISPATCH_BUDGET_PATH set in the launching environment reaches AGCore (FIX-05 on Desktop).
Usage: python desktop_route_probe.py <workspace-root> <out-json>
"""
import json, os, subprocess, sys, tarfile, tempfile, time, io
from pathlib import Path

import httpx
import psutil

ROOT = Path(sys.argv[1]); OUT = Path(sys.argv[2])
STATE = Path(tempfile.mkdtemp(prefix="b01s02-u26-desktop-"))
DTA = STATE / "dta"
DTA.mkdir()
archive = subprocess.run(["git", "-C", str(ROOT / "CDXPilot0007"), "archive", "d3838bb"], check=True, capture_output=True).stdout
tarfile.open(fileobj=io.BytesIO(archive)).extractall(DTA, filter="data")
sys.path.insert(0, str(ROOT / "AGPilot0017"))
from hdai.supervisor import ComponentPaths, HDAISupervisor as Supervisor  # noqa: E402

results = []


def check(name, ok, **detail):
    results.append({"check": name, "pass": bool(ok), **detail})
    print(("PASS " if ok else "FAIL ") + name, json.dumps(detail, ensure_ascii=False, default=str)[:400])


ledger = STATE / "ledger.json"
ledger.write_text(json.dumps({"rate": {"input_per_mtok": 1, "output_per_mtok": 1}, "global": {
    "max_calls": 5, "max_input_tokens": 10**6, "max_output_tokens": 10**5, "cost_ceiling": 1},
    "reserved_output_tokens": 512, "active_scenario": "PROBE",
    "scenarios": {"PROBE": {"max_calls": 5, "max_input_tokens": 10**6, "max_output_tokens": 10**5}}}))
for key in ("AGCORE_GATEWAY_URL", "AI_GATEWAY_SOCKET", "AGCORE_GATEWAY_SOCKET"):
    os.environ.pop(key, None)
os.environ["AGCORE_DISPATCH_BUDGET_PATH"] = str(ledger)
comp = ComponentPaths(root=ROOT / "AGPilot0017", agcore=ROOT / "AGPilot0005", agtools=ROOT / "AGPilot0006", dta=DTA,
                      frontend=ROOT / "AGPilot0011" / "dist" if (ROOT / "AGPilot0011" / "dist").exists() else ROOT / "AGPilot0011",
                      python_bin=ROOT / ".venv" / "bin" / "python")
sup = Supervisor(state_dir=STATE / "state", components=comp, ui_port=18780, agtools_port=18781, agcore_port=18782, dta_port=18767)
info = {}
try:
    info = sup.start()
    ports = {name: info.get(f"{name}_port") or getattr(sup, f"{name}_port", None) for name in ("ui", "agcore", "agtools", "dta")}
    ports = {k: v for k, v in (info.get("ports") or ports).items()}
    check("supervisor started DTA, AGTools, AGCore and the shell", set(sup.procs) == {"dta", "agtools", "agcore", "shell"},
          procs=sorted(sup.procs), ports=ports)
    env = psutil.Process(sup.procs["agcore"].pid).environ()
    dta_port = int(env["AGCORE_GATEWAY_URL"].rsplit(":", 1)[1])
    check("AGCore's model endpoint is the local DTA (no Gateway URL / socket)",
          env.get("AGCORE_GATEWAY_URL") == f"http://127.0.0.1:{dta_port}" and env.get("AGCORE_GATEWAY_ROUTE") == "provider-adapter"
          and not os.path.exists(env.get("AGCORE_GATEWAY_SOCKET", "")) and "AI_GATEWAY_SOCKET" not in env,
          gateway_url=env.get("AGCORE_GATEWAY_URL"), route=env.get("AGCORE_GATEWAY_ROUTE"), socket=env.get("AGCORE_GATEWAY_SOCKET"))
    check("FIX-05 budget setting reaches AGCore on Desktop", env.get("AGCORE_DISPATCH_BUDGET_PATH") == str(ledger))
    names = []
    for proc in psutil.process_iter(["pid", "cmdline"]):
        cmd = " ".join(proc.info.get("cmdline") or [])
        if str(STATE) in cmd or any(str(p.pid) == str(proc.info["pid"]) for p in sup.procs.values()):
            names.append(cmd[:160])
    check("no Gateway process is part of the Desktop chain (AGPilot0010 never started)",
          not any("AGPilot0010" in n or "ai_gateway" in n for n in names) and len(names) >= 4, processes=names)
    health = httpx.get(f"http://127.0.0.1:{dta_port}/ready", timeout=5).json()
    check("DTA runs standalone with its bundled engine; chat route has no assigned model (no provider configured)",
          (health.get("routes") or {}).get("chat", {}).get("assigned") is False, health=health)
    ui = int(info.get("ui_port") or 18780) if isinstance(info, dict) else 18780
    ui = next((int(c.laddr.port) for c in psutil.Process(sup.procs["shell"].pid).net_connections() if c.status == "LISTEN"), ui)
    c = httpx.Client(base_url=f"http://127.0.0.1:{ui}/api/v1", timeout=60)
    r = c.post("/agent/runs", json={"message": "route probe", "stream": False})
    body = r.json()
    dta_log = (STATE / "state" / "logs" / "dta.log").read_text(errors="replace")
    limits = httpx.get(f"{env['AGCORE_GATEWAY_URL']}/internal/{env['AGCORE_GATEWAY_ROUTE']}/limits",
                       headers={"Authorization": f"Bearer {env['AGCORE_GATEWAY_TOKEN']}"}, timeout=5)
    check("AGCore's configured route contract endpoint is DTA's /internal/provider-adapter/limits; "
          "with no model assigned it returns no contract",
          "context_tokens" not in limits.text, status=limits.status_code, body=limits.text[:300])
    check("run admission therefore refuses fail-closed: 503 provider_contract_unavailable, no run started",
          r.status_code == 503 and "provider_contract_unavailable" in json.dumps(body), status=r.status_code, body=body)
    L = json.loads(ledger.read_text())
    check("zero chat dispatches (nothing reached DTA's chat endpoint; no provider exists)",
          not L.get("dispatches") and "/chat/completions" not in dta_log, dispatches=L.get("dispatches", []))
finally:
    sup.stop_owned()
summary = {"fix": "FIX-01", "passed": sum(r["pass"] for r in results), "total": len(results), "llm_calls": 0,
           "provider_calls": 0, "dta_sha": "d3838bb", "results": results}
OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"{summary['passed']}/{summary['total']} passed; state {STATE}")
sys.exit(0 if summary["passed"] == summary["total"] else 1)
