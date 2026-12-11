"""Isolated DTA d3838bb instance for the U3.0 bench (own registry, own token, port 18867). Test-bench only."""
from __future__ import annotations

import os
import secrets
import subprocess
import time
from pathlib import Path

import httpx

WS = Path("/Users/jaehyukshim/AGWS/HDAI-R36-PRE")
DTA_SRC = WS / ".s03/u30/dta-d3838bb"   # git archive of CDXPilot0007 d3838bb
PY = WS / ".venv/bin/python"
NODE = "http://192.168.219.110:11434"
MODEL = "qwen3-embedding:0.6b"
PORT = 18867
# Registration used by the U3.0 semantic baseline. context_window is sent by DTA as Ollama num_ctx so
# a full 1,024-token chunk is never truncated (DTA sends truncate=false).
EMBED_MODEL = {"id": "qwen-embedding", "name": "Qwen embedding", "type": "local", "base_url": NODE, "model_id": MODEL,
               "capabilities": ["embedding"], "enabled": True, "private_network_authorized": True,
               "protocol": "ollama_native", "timeout_seconds": 600, "context_window": 8192}


class DTA:
    def __init__(self, state: Path):
        self.state = Path(state)
        self.reg = self.state / "dta-state" / "provider-registry.json"
        self.reg.parent.mkdir(parents=True, exist_ok=True)
        self.token = secrets.token_urlsafe(32)  # memory/env only
        self.base = f"http://127.0.0.1:{PORT}"
        self.headers = {"Authorization": f"Bearer {self.token}"}
        self.proc = None

    def __enter__(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("AGCORE_", "PROVIDER_", "OPENAI", "NVIDIA"))}
        env.update(PYTHONPATH=str(DTA_SRC), PROVIDER_ADAPTER_TOKEN=self.token, PROVIDER_ADAPTER_REGISTRY_PATH=str(self.reg))
        self.log = open(self.state / "dta.log", "ab")
        self.proc = subprocess.Popen([str(PY), "-m", "provider_adapter.cli", "--host", "127.0.0.1", "--port", str(PORT),
                                      "--registry", str(self.reg)], cwd=str(DTA_SRC), env=env,
                                     stdout=self.log, stderr=subprocess.STDOUT)
        c = httpx.Client(timeout=30, trust_env=False)
        for _ in range(80):
            try:
                if c.get(self.base + "/health").status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(0.25)
        models = c.get(self.base + "/api/models", headers=self.headers).json()
        ids = {m["id"] for m in (models.get("models", models) if isinstance(models, dict) else models)}
        if "qwen-embedding" not in ids:
            r = c.post(self.base + "/api/models", json=EMBED_MODEL, headers=self.headers)
            r.raise_for_status()
        c.put(self.base + "/api/routing/embedding", json={"model_id": "qwen-embedding"}, headers=self.headers).raise_for_status()
        return self

    def __exit__(self, *exc):
        if self.proc:
            self.proc.terminate()
            self.proc.wait(timeout=15)
        self.log.close()
