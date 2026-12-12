"""WO-B01-S03 U3.1 live connection check (minimum LAN calls, test-bench only).

AGCore GatewayEmbeddingProvider (feat/b01-s03) -> isolated DTA (git archive of the U3.1 DTA commit, :18867)
-> Nano. The DTA registration declares the C-1 identity (dimension, revision = Ollama digest, l2, cosine,
query template). Checks: profile served and consumed, no input_type sent, the passage vector and the
templated query vector equal snapshot v1 (same text -> same vector), template applied once.

    python u31_live_parity.py <dta_archive_dir> <state_dir> <out.json>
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

WS = Path("/Users/jaehyukshim/AGWS/HDAI-R36-PRE")
U30 = WS / "Research-Hub/evidence/b01-s03/u30"
sys.path.insert(0, str(WS / "AGPilot0005"))
sys.path.insert(0, str(U30))
from call_ledger import CallLedger  # noqa: E402
from snapshot import Snapshot  # noqa: E402
from retrieval_eval import SNAPSHOT_CONFIG, SNAPSHOT_VERSION, QWEN_QUERY_TEMPLATE  # noqa: E402

NANO_MODEL = {"id": "qwen-embedding", "name": "Qwen embedding", "type": "local", "base_url": "http://192.168.219.110:11434",
              "model_id": "qwen3-embedding:0.6b", "capabilities": ["embedding"], "enabled": True,
              "private_network_authorized": True, "protocol": "ollama_native", "timeout_seconds": 600,
              "context_window": 8192, "embedding_dimension": 1024,
              "embedding_model_revision": "ac6da0dfba84a81fdbfbaf330198c33cd77c4cdfc53e8bc50eb581914a15621d",
              "embedding_normalization": "l2", "embedding_distance_metric": "cosine",
              "embedding_query_template": QWEN_QUERY_TEMPLATE}


def main(dta_src: Path, state: Path, out: Path):
    state.mkdir(parents=True, exist_ok=True)
    ledger = CallLedger(state / "calls.jsonl")
    token = secrets.token_urlsafe(32)
    reg = state / "provider-registry.json"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("AGCORE_", "PROVIDER_"))}
    env.update(PYTHONPATH=str(dta_src), PROVIDER_ADAPTER_TOKEN=token, PROVIDER_ADAPTER_REGISTRY_PATH=str(reg))
    log = open(state / "dta.log", "wb")
    proc = subprocess.Popen([str(WS / ".venv/bin/python"), "-m", "provider_adapter.cli", "--host", "127.0.0.1", "--port", "18867",
                             "--registry", str(reg)], cwd=str(dta_src), env=env, stdout=log, stderr=subprocess.STDOUT)
    base, H = "http://127.0.0.1:18867", {"Authorization": f"Bearer {token}"}
    rec = {}
    try:
        c = httpx.Client(timeout=60, trust_env=False)
        for _ in range(80):
            try:
                if c.get(base + "/health").status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(0.25)
        assert c.post(base + "/api/models", json=NANO_MODEL, headers=H).status_code == 201
        c.put(base + "/api/routing/embedding", json={"model_id": "qwen-embedding"}, headers=H).raise_for_status()
        rec["profile"] = c.get(base + "/internal/provider-adapter/embedding-profile", headers=H).json()

        # AGCore embedder, configured exactly as the Desktop supervisor configures AGCore's model gateway
        from app.workspace.config import WorkspaceSettings
        from app.workspace.embedding import build_embedder
        seen = []

        def hook(request):
            if request.url.path.endswith("/embeddings"):
                done = ledger.send(boundary="lan", target="agcore->dta:18867/embeddings->nano", purpose="u31_live_parity",
                                   n_inputs=len(json.loads(request.content)["input"]))
                seen.append((json.loads(request.content), done, time.perf_counter()))

        def rhook(response):
            if response.request.url.path.endswith("/embeddings"):
                body, done, t = seen[-1]
                done(response.status_code, round((time.perf_counter() - t) * 1000, 1))

        os.environ.update(AGCORE_GATEWAY_URL=base, AGCORE_GATEWAY_ROUTE="provider-adapter", AGCORE_GATEWAY_TOKEN=token)
        settings = WorkspaceSettings.for_testing(state / "ws", embedding_provider="auto")
        emb = build_embedder(settings)
        emb._client = httpx.Client(timeout=900, trust_env=False, event_hooks={"request": [hook], "response": [rhook]})
        rec["embedder"] = {"class": type(emb).__name__, "available": emb.available, "model_id": emb.model_id,
                           "dimension": emb.dimension, "index_key": emb.index_key, "input_types": sorted(emb.input_types),
                           "query_template": emb.query_template, "profile_facts": emb.profile_facts}
        snap = Snapshot(U30 / "snapshot", SNAPSHOT_VERSION, SNAPSHOT_CONFIG)
        assert snap.locked
        # one passage and one question that are in snapshot v1
        corpus = U30 / "eval/corpus/SMALL/policy/출장비_정산_규정.md"
        q = json.loads((U30 / "eval/gold/questions.jsonl").read_text().splitlines()[0])["query"]
        # the same chunk text the U3.0 bench embedded: index the file with the production ingestor
        from retrieval_eval import make_env
        from app.workspace.contracts import WorkspaceWriteRequest
        lenv = make_env(state / "chunkenv", None)
        ws = lenv.manager.create_workspace(lenv.scope, "u31").workspace_id
        fid = lenv.manager.write_file(ws, lenv.scope, WorkspaceWriteRequest(path="policy/출장비_정산_규정.md",
                                      content=corpus.read_text(encoding="utf-8"))).file.file_id
        while lenv.indexer.run_pending(limit=10, workspace_id=ws):
            pass
        passage = lenv.store.chunks_for_file(fid)[0]["content"]
        pv = emb.embed_documents([passage])[0]
        qv = emb.embed_query(q)
        sp, sq = snap.get("passage", passage), snap.get("query", QWEN_QUERY_TEMPLATE.replace("{query}", q))
        cos = lambda a, b: sum(x * y for x, y in zip(a, b)) / math.sqrt(sum(x * x for x in a) * sum(y * y for y in b))
        rec["parity"] = {"passage_in_snapshot": sp is not None, "query_in_snapshot": sq is not None,
                         "passage_cos": round(cos(pv, sp), 8) if sp else None, "query_cos": round(cos(qv, sq), 8) if sq else None}
        rec["wire"] = [{"input_type": b.get("input_type"), "model": b["model"],
                        "prefix_applied_once": b["input"][0].count("Instruct:") <= 1,
                        "starts_with_instruct": b["input"][0].startswith("Instruct:")} for b, _, _ in seen]
    finally:
        proc.terminate()
        proc.wait(timeout=15)
        log.close()
    rec["ledger"] = ledger.counts()
    out.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    print(json.dumps(rec, ensure_ascii=False, indent=1)[:3500])


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
