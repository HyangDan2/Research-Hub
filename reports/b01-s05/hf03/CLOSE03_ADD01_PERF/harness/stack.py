"""Start/stop the E2E stack from candidate source: stub DTA, AGTools (worktree), AGCore (boot_agcore)."""
import json, os, secrets, subprocess, sys, time, urllib.request, urllib.error
from pathlib import Path

E2E = Path(__file__).resolve().parent
PY = "/Volumes/Storage/CLDWS/.venv-agcore/bin/python"
AGCORE = os.environ.get("E2E_AGCORE_SRC", "/Volumes/Storage/CLDWS/AGPilot0005")
AGTOOLS = os.environ.get("E2E_AGTOOLS_SRC", "/Volumes/Storage/CLDWS/AGPilot0006-wt")
PORTS = {"stub": 18901, "agtools": 18902, "agcore": 18903}
SERVICE = "hd2ai-beta"
HEADERS = {"X-HD2Lab-User": "po", "X-HD2Lab-Tenant": "tenant-e2e", "X-HD2Lab-Service": SERVICE, "X-HD2Lab-Role": "user"}
NO_PROXY_ENV = {"NO_PROXY": "127.0.0.1,localhost", "no_proxy": "127.0.0.1,localhost"}


def http(method, url, body=None, timeout=None, headers=None, raw=False):
    timeout = timeout or float(os.environ.get("PHASE0_HTTP_TIMEOUT", "60"))
    data = json.dumps(body).encode() if body is not None and not raw else body
    h = dict(HEADERS)
    if body is not None and not raw:
        h["Content-Type"] = "application/json"
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=timeout) as r:
            payload, status = r.read(), r.status
    except urllib.error.HTTPError as e:
        payload, status = e.read(), e.code
    try:
        return status, json.loads(payload or b"null")
    except ValueError:
        return status, payload.decode("utf-8", "replace")[:2000]


def wait(url, codes=(200,), timeout=60, proc=None):
    end = time.time() + timeout
    while time.time() < end:
        if proc is not None and proc.poll() is not None:
            raise RuntimeError(f"process exited {proc.returncode} before {url}")
        try:
            s, _ = http("GET", url, timeout=3)
            if s in codes:
                return
        except Exception:
            pass
        time.sleep(0.4)
    raise TimeoutError(url)


class Stack:
    def __init__(self, run_dir: Path, roots: Path):
        self.dir = run_dir
        self.dir.mkdir(parents=True, exist_ok=True)
        self.roots = roots
        self.procs = {}
        self.token = secrets.token_hex(24)
        self.dta_token = secrets.token_hex(24)
        self.control_path = self.dir / "control.json"
        if not self.control_path.exists():
            self.control({"revision": "REVISION_UNKNOWN", "dim": 32, "embed_delay": 0, "embed_mode": "ok", "ids": {}})

    # --------------------------------------------------------------------------- control
    def control(self, update=None, **kw):
        cur = json.loads(self.control_path.read_text()) if self.control_path.exists() else {}
        cur.update(update or {})
        cur.update(kw)
        self.control_path.write_text(json.dumps(cur, ensure_ascii=False))
        return cur

    def ids(self, **kw):
        c = self.control()
        c["ids"] = {**c.get("ids", {}), **kw}
        self.control(c)

    def _spawn(self, name, cmd, cwd, env, log_name=None):
        log = open(self.dir / f"{log_name or name}.log", "ab")
        p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT)
        log.close()
        self.procs[name] = p
        return p

    def start_stub(self):
        env = dict(os.environ, STUB_DIR=str(self.dir), **NO_PROXY_ENV)
        p = self._spawn("stub", [PY, "-W", "ignore", str(E2E / "stub_dta.py"), str(PORTS["stub"])], str(E2E), env)
        wait(f"http://127.0.0.1:{PORTS['stub']}/health", proc=p)

    def start_agtools(self):
        env = dict(os.environ, PYTHONPATH=AGTOOLS, HD2_DATA_DIR=str(self.dir / "agtools-data"),
                   AGTOOLS_SERVICE_TOKEN=self.token, DOCUMENT_SERVICE_TOKEN=self.token, **NO_PROXY_ENV)
        p = self._spawn("agtools", [PY, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(PORTS["agtools"])],
                        AGTOOLS, env)
        wait(f"http://127.0.0.1:{PORTS['agtools']}/api/v1/tools/manifest", codes=(200, 401, 403), proc=p)

    def start_agcore(self, extra=None, tag="agcore"):
        state = self.dir / "agcore-state"
        env = dict(os.environ, PYTHONPATH=AGCORE, **NO_PROXY_ENV)
        env.update({
            "AGCORE_ENVIRONMENT": "development", "AGCORE_STATE_DIR": str(state),
            "AGCORE_GATEWAY_URL": f"http://127.0.0.1:{PORTS['stub']}", "AGCORE_GATEWAY_SOCKET": "__no_provider_adapter_socket__",
            "AGCORE_GATEWAY_ROUTE": "provider-adapter", "AGCORE_GATEWAY_TOKEN": self.dta_token,
            "AGCORE_DEFAULT_SERVICE": SERVICE, "AGCORE_TOOL_POLICY_SERVICE_BINDINGS": f"{SERVICE}=admin-full",
            "AGCORE_AGTOOLS_ENABLED": "true", "AGCORE_AGTOOLS_URL": f"http://127.0.0.1:{PORTS['agtools']}/api/v1",
            "AGCORE_AGTOOLS_TOKEN": self.token, "AGCORE_WORKSPACE_ENABLED": "true",
            "AGCORE_WORKSPACE_ALLOWED_SERVICES": SERVICE, "AGCORE_SESSION_ATTACHMENT_SERVICES": SERVICE,
            "AGCORE_WORKSPACE_STORAGE_ROOT": str(state / "workspace-storage"),
            "AGCORE_WORKSPACE_ALLOWED_ROOTS": f"e2e:{self.roots}:global:rw",
            "AGCORE_WORKSPACE_EMBEDDING_GATEWAY_URL": f"http://127.0.0.1:{PORTS['stub']}",
            "AGCORE_WORKSPACE_EMBEDDING_GATEWAY_ROUTE": "provider-adapter",
            "AGCORE_WORKSPACE_EMBEDDING_GATEWAY_TOKEN": self.dta_token,
            "AGCORE_S05_ADAPTIVE_ENABLED": "1", "AGCORE_R3_LEDGER_BACKEND": "sqlite",
            "AGCORE_R3_LEDGER_PATH": str(self.dir / "workflow_ledger.db"), "AGCORE_ALLOW_MOCK_FALLBACK": "false",
            "E2E_PROBE_LOG": str(self.dir / "probe_calls.jsonl"), "E2E_PROBE_TOOL": "1",
        })
        env.update(extra or {})
        p = self._spawn("agcore", [PY, "-W", "ignore", str(E2E / "boot_agcore.py"), str(PORTS["agcore"])], AGCORE, env, log_name=tag)
        wait(f"http://127.0.0.1:{PORTS['agcore']}/api/v1/health", proc=p, timeout=120)
        # as the FE does on load: read the catalogue, which syncs the AGTools manifest
        for _ in range(40):
            self.ag("GET", "/api/v1/commands")
            s, snap = self.ag("GET", "/api/v1/config/tools/snapshot")
            if isinstance(snap, dict) and ((snap.get("providers") or {}).get("agtools") or {}).get("last_sync_ok"):
                break
            time.sleep(0.5)

    def stop(self, name):
        p = self.procs.pop(name, None)
        if p and p.poll() is None:
            p.terminate()
            try:
                p.wait(timeout=20)
            except subprocess.TimeoutExpired:
                p.kill()

    def stop_all(self):
        for name in list(self.procs)[::-1]:
            self.stop(name)

    # --------------------------------------------------------------------------- AGCore API
    def ag(self, method, path, body=None, **kw):
        return http(method, f"http://127.0.0.1:{PORTS['agcore']}{path}", body, **kw)


def jsonl(path):
    p = Path(path)
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []
