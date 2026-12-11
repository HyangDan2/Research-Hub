"""U3.0-A — Nano embedding route verification (WO-B01-S03 REV.01). Test-bench only.

Starts an *isolated* DTA d3838bb (git archive, own registry and token, port 18867) — the S02 UAT DTA
(18767) and the user's HDAI.app DTA (8767) are not touched. Registers the Nano route exactly as the
U2.6 candidate registry had it (``qwen-embedding`` → ``qwen3-embedding:0.6b`` at the LAN Ollama node,
``ollama_native``, private boundary, no credential), assigns it to the embedding route and checks:

  route identity, model revision (Ollama digest), dimension, query/passage role support,
  prefix and normalization, LAN reachability, and real embedding answers through DTA,
  plus transport parity DTA vs. the node's own /api/embed for the same text.

Every send goes through the U3.0 call ledger (boundary ``lan``). No external provider is called.
    python nano_route_verify.py <state_dir> <out.json>
"""
from __future__ import annotations

import json
import math
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from call_ledger import CallLedger  # noqa: E402

WS = Path("/Users/jaehyukshim/AGWS/HDAI-R36-PRE")
DTA_SRC = WS / ".s03/u30/dta-d3838bb"
PY = WS / ".venv/bin/python"
NODE = "http://192.168.219.110:11434"
MODEL = "qwen3-embedding:0.6b"
PORT = 18867
# Qwen3-Embedding model card: queries carry a one-line task instruction, documents are raw.
QWEN_QUERY_TEMPLATE = "Instruct: Given a question, retrieve passages from the documents that answer it\nQuery:{query}"


def cos(a, b):
    return sum(x * y for x, y in zip(a, b)) / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def norm(a):
    return math.sqrt(sum(x * x for x in a))


def main(state: Path, out: Path):
    state.mkdir(parents=True, exist_ok=True)
    ledger = CallLedger(state / "calls.jsonl")
    reg = state / "dta-state" / "provider-registry.json"
    reg.parent.mkdir(parents=True, exist_ok=True)
    token = secrets.token_urlsafe(32)  # memory/env only
    env = {k: v for k, v in os.environ.items() if not k.startswith(("AGCORE_", "PROVIDER_", "OPENAI", "NVIDIA"))}
    env.update(PYTHONPATH=str(DTA_SRC), PROVIDER_ADAPTER_TOKEN=token, PROVIDER_ADAPTER_REGISTRY_PATH=str(reg))
    log = open(state / "dta.log", "wb")
    proc = subprocess.Popen([str(PY), "-m", "provider_adapter.cli", "--host", "127.0.0.1", "--port", str(PORT),
                             "--registry", str(reg)], cwd=str(DTA_SRC), env=env, stdout=log, stderr=subprocess.STDOUT)
    H = {"Authorization": f"Bearer {token}"}
    base = f"http://127.0.0.1:{PORT}"
    rec = {"dta": {"source": "git archive CDXPilot0007 d3838bb", "port": PORT, "isolated_registry": str(reg)}}
    try:
        c = httpx.Client(timeout=120, trust_env=False)
        for _ in range(60):
            try:
                if c.get(base + "/health").status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(0.5)

        def lan(purpose, method, url, n=1, **kw):
            done = ledger.send(boundary="lan", target=url.replace(base, "dta:" + str(PORT)), purpose=purpose, n_inputs=n)
            t = time.perf_counter()
            r = c.request(method, url, **kw)
            done(r.status_code, round((time.perf_counter() - t) * 1000, 1))
            return r

        # ---- node metadata (read-only GETs on the node; no inference) ----
        node = {}
        node["version"] = lan("node_metadata", "GET", NODE + "/api/version").json()
        tags = lan("node_metadata", "GET", NODE + "/api/tags").json()
        node["tag"] = next((m for m in tags["models"] if m["name"] == MODEL), None)
        show = lan("node_metadata", "POST", NODE + "/api/show", json={"model": MODEL}).json()
        mi = show.get("model_info", {})
        node["model_info"] = {k: mi.get(k) for k in ("general.basename", "general.base_model.0.name", "general.size_label",
                                                       "general.license", "qwen3.embedding_length", "qwen3.pooling_type",
                                                       "qwen3.context_length", "tokenizer.ggml.add_eos_token")}
        node["ps_before"] = [{"name": m["name"], "size": m["size"], "size_vram": m.get("size_vram")}
                             for m in lan("node_metadata", "GET", NODE + "/api/ps").json().get("models", [])]
        rec["node"] = node

        # ---- register the route as U2.6 had it (no identity declarations) ----
        body = {"id": "qwen-embedding", "name": "Qwen embedding", "type": "local", "base_url": NODE, "model_id": MODEL,
                "capabilities": ["embedding"], "enabled": True, "private_network_authorized": True,
                "protocol": "ollama_native", "timeout_seconds": 120}
        r = c.post(base + "/api/models", json=body, headers=H)
        rec["register"] = {"status": r.status_code}
        r = c.put(base + "/api/routing/embedding", json={"model_id": "qwen-embedding"}, headers=H)
        rec["route_assign"] = {"status": r.status_code, "routes": r.json().get("routes") if r.status_code == 200 else r.text[:300]}
        caps = c.get(base + "/internal/provider-adapter/capabilities", headers=H).json()
        rec["capabilities"] = {"ready": caps.get("ready"), "routes": caps.get("routes"),
                               "models": [{k: m[k] for k in ("id", "model_id", "capabilities", "test_status")} for m in caps["models"]]}
        prof = c.get(base + "/internal/provider-adapter/embedding-profile", headers=H)
        rec["embedding_profile_route"] = {"status": prof.status_code, "body": prof.text[:200]}
        lim = c.get(base + "/internal/provider-adapter/limits", headers=H)
        rec["limits_route"] = {"status": lim.status_code}

        # ---- real embeddings through DTA ----
        passages = ["HDAI 문서 검색 계약을 확인하기 위한 한국어 문장입니다.",
                    "The Nano route returns semantic vectors for workspace retrieval."]
        emb = lambda purpose, payload: lan(purpose, "POST", base + "/internal/provider-adapter/embeddings",
                                           n=len(payload["input"]) if isinstance(payload["input"], list) else 1,
                                           json=payload, headers=H)
        r1 = emb("dta_passage", {"input": passages})
        j1 = r1.json()
        v1 = [d["embedding"] for d in j1["data"]]
        rec["dta_passage"] = {"status": r1.status_code, "model": j1.get("model"), "dimension": j1.get("dimension"),
                              "norms": [round(norm(v), 6) for v in v1], "usage": j1.get("usage"),
                              "embedding_identity": j1.get("embedding_identity"), "routing": j1.get("routing"),
                              "latency_ms": j1.get("runtime", {}).get("latency_ms")}
        r2 = emb("dta_passage_repeat", {"input": passages})
        v2 = [d["embedding"] for d in r2.json()["data"]]
        rec["determinism"] = {"max_abs_diff": max(abs(a - b) for x, y in zip(v1, v2) for a, b in zip(x, y))}
        r3 = emb("dta_input_type_query", {"input": ["문서 검색 계약은 무엇인가?"], "input_type": "query"})
        rec["dta_input_type_query"] = {"status": r3.status_code, "body": r3.json() if r3.headers.get("content-type", "").startswith("application/json") else r3.text[:300]}
        q = "What does the Nano route return?"
        r4 = emb("dta_query_raw", {"input": [q]})
        r5 = emb("dta_query_template", {"input": [QWEN_QUERY_TEMPLATE.replace("{query}", q)]})
        qr, qt = r4.json()["data"][0]["embedding"], r5.json()["data"][0]["embedding"]
        rec["query_role"] = {"template": QWEN_QUERY_TEMPLATE, "status": [r4.status_code, r5.status_code],
                             "cos_raw_query_vs_target_passage": round(cos(qr, v1[1]), 4),
                             "cos_template_query_vs_target_passage": round(cos(qt, v1[1]), 4),
                             "cos_raw_query_vs_other_passage": round(cos(qr, v1[0]), 4),
                             "cos_template_query_vs_other_passage": round(cos(qt, v1[0]), 4),
                             "cos_raw_vs_template_query": round(cos(qr, qt), 4)}
        # ---- transport parity: the node's own /api/embed, same text ----
        r6 = lan("node_direct_parity", "POST", NODE + "/api/embed", n=2, json={"model": MODEL, "input": passages, "truncate": False})
        vd = r6.json()["embeddings"]
        rec["transport_parity"] = {"status": r6.status_code, "cos": [round(cos(a, b), 8) for a, b in zip(v1, vd)],
                                   "max_abs_diff": max(abs(a - b) for x, y in zip(v1, vd) for a, b in zip(x, y)),
                                   "direct_norms": [round(norm(v), 6) for v in vd]}
        rec["node"]["ps_after"] = [{"name": m["name"], "size": m["size"], "size_vram": m.get("size_vram"), "expires_at": m.get("expires_at")}
                                   for m in lan("node_metadata", "GET", NODE + "/api/ps").json().get("models", [])]
    finally:
        proc.terminate()
        proc.wait(timeout=15)
        log.close()
    rec["ledger"] = ledger.counts()
    out.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    print(json.dumps({k: rec[k] for k in ("register", "route_assign", "embedding_profile_route", "ledger")}, ensure_ascii=False))
    print(json.dumps({k: rec.get(k) for k in ("dta_passage", "determinism", "dta_input_type_query", "query_role", "transport_parity")},
                     ensure_ascii=False, indent=1)[:4000])


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
