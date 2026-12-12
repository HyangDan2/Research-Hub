"""WO-B01-S03 U3.6 — real latency KPIs on the final heads (LAN only, one request at a time).

Path: AGCore final head (WorkspaceIndexer / WorkspaceRetriever, build_embedder auto with the Desktop
supervisor's model-gateway variables) -> isolated DTA final head (:18867) -> Nano (CPU, co-resident chat).
Measured separately: index build (SMALL bucket, real embedding), query embedding, retrieval with the
query vector cached, and end-to-end search (cold = first search of a fresh retriever, warm = later
searches with new questions). No LLM. Every provider request goes through the call ledger.

    python live_latency.py <dta_archive_dir> <state_dir> <out.json>
"""
from __future__ import annotations

import json
import os
import secrets
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx

WS = Path("/Users/jaehyukshim/AGWS/HDAI-R36-PRE")
U30 = WS / "Research-Hub/evidence/b01-s03/u30"
sys.path.insert(0, str(WS / "AGPilot0005"))
sys.path.insert(0, str(WS / "AGPilot0005/tests/bench"))
sys.path.insert(0, str(U30))
sys.path.insert(0, str(WS / "Research-Hub/evidence/b01-s03/u31"))
import retrieval_eval as RE  # noqa: E402
from call_ledger import CallLedger  # noqa: E402
from u31_live_parity import NANO_MODEL  # noqa: E402

N_QUERIES = 6


def main(dta_src: Path, state: Path, out: Path):
    state.mkdir(parents=True, exist_ok=True)
    ledger = CallLedger(state / "calls.jsonl")
    token = secrets.token_urlsafe(32)
    reg = state / "provider-registry.json"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("AGCORE_", "PROVIDER_"))}
    env.update(PYTHONPATH=str(dta_src), PROVIDER_ADAPTER_TOKEN=token, PROVIDER_ADAPTER_REGISTRY_PATH=str(reg))
    log = open(state / "dta.log", "wb")
    proc = subprocess.Popen([str(WS / ".venv/bin/python"), "-m", "provider_adapter.cli", "--host", "127.0.0.1",
                             "--port", "18867", "--registry", str(reg)], cwd=str(dta_src), env=env, stdout=log,
                            stderr=subprocess.STDOUT)
    base, H = "http://127.0.0.1:18867", {"Authorization": f"Bearer {token}"}
    rec = {"path": "AGCore -> DTA :18867 -> Nano", "serial": True}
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
        provider_ms = []

        def hook(request):
            if request.url.path.endswith("/embeddings"):
                n = len(json.loads(request.content)["input"])
                request.extensions["u36"] = (ledger.send(boundary="lan", target="agcore->dta:18867->nano",
                                                         purpose="u36_live_latency", n_inputs=n), time.perf_counter(), n)

        def rhook(response):
            meta = response.request.extensions.get("u36")
            if meta:
                done, t0, n = meta
                ms = round((time.perf_counter() - t0) * 1000, 1)
                done(response.status_code, ms)
                provider_ms.append({"n_inputs": n, "ms": ms, "status": response.status_code})
                if response.status_code == 429:
                    raise SystemExit("HTTP 429: stop")

        os.environ.update(AGCORE_GATEWAY_URL=base, AGCORE_GATEWAY_ROUTE="provider-adapter", AGCORE_GATEWAY_TOKEN=token)
        man = json.loads((U30 / "eval/gold/manifest.json").read_text())
        questions = [json.loads(l) for l in (U30 / "eval/gold/questions.jsonl").read_text().splitlines() if l]
        files = [f for f in man["files"] if f["bucket"] == "SMALL" and "revision" not in f]
        qs = [q for q in questions if q["bucket"] == "SMALL" and not q["agent_only"] and q["kind"] != "missing"][:N_QUERIES]
        from app.workspace.contracts import SearchMode
        from app.workspace.embedding import build_embedder
        from app.workspace.retrieval import WorkspaceRetriever
        with tempfile.TemporaryDirectory() as tmp:
            envx = RE.make_env(Path(tmp), None)
            envx.settings.embedding_provider = "auto"
            emb = build_embedder(envx.settings)
            emb._client = httpx.Client(timeout=900, trust_env=False, event_hooks={"request": [hook], "response": [rhook]})
            envx.indexer.embedder = emb
            envx.retriever = WorkspaceRetriever(envx.store, envx.settings, emb)
            envx.embedder = emb
            rec["embedder"] = {"class": type(emb).__name__, "model": emb.model_id, "batch_size": emb.batch_size,
                               "query_template": bool(emb.query_template), "input_types": sorted(emb.input_types)}
            # 1. index build (real embedding of every SMALL chunk)
            t0 = time.perf_counter()
            ws, ids, _ = RE.index_bucket(envx, "SMALL", files, U30 / "eval")
            build_s = time.perf_counter() - t0
            st = envx.indexer.index_identity_status(ws)
            rec["index_build"] = {"bucket": "SMALL", "files": len(files), "chunks": st["chunks"],
                                  "wall_s": round(build_s, 1), "provider_requests": len(provider_ms),
                                  "provider_ms": [p["ms"] for p in provider_ms], "index_state": st["state"],
                                  "index_key": st["index_key"]}
            n_index = len(provider_ms)
            # 2. end-to-end searches: a fresh retriever (cold caches), new question each time. Every query vector
            #    is computed for real here; the exact text the product embeds is remembered for step 3.
            cache, use_cache = {}, {"on": False}
            real = emb.embed_query

            def recording(text):
                if use_cache["on"] and text in cache:
                    return cache[text]
                cache[text] = real(text)
                return cache[text]
            emb.embed_query = recording
            fresh = WorkspaceRetriever(envx.store, envx.settings, emb)
            e2e = []
            for q in qs:
                t = time.perf_counter()
                resp = fresh.search(ws, q["query"], mode=SearchMode.HYBRID, top_k=RE.TOPK)
                e2e.append({"id": q["id"], "ms": round((time.perf_counter() - t) * 1000, 1),
                            "mode": resp.mode_effective.value, "degraded": resp.degraded, "n": len(resp.results)})
            query_ms = [p["ms"] for p in provider_ms[n_index:]]
            # 3. retrieval with the query vector cached (same questions again; no provider call allowed)
            use_cache["on"] = True
            n_before = len(provider_ms)
            cached = []
            for q in qs:
                t = time.perf_counter()
                fresh.search(ws, q["query"], mode=SearchMode.HYBRID, top_k=RE.TOPK)
                cached.append(round((time.perf_counter() - t) * 1000, 2))
            assert len(provider_ms) == n_before, "cached pass must not call the provider"
            emb.embed_query = real
        med = lambda xs: round(statistics.median(xs), 1) if xs else None
        rec["query_embedding_ms"] = {"samples": query_ms, "p50": med(query_ms), "max": max(query_ms) if query_ms else None}
        rec["e2e_search_ms"] = {"cold_first": e2e[0]["ms"], "warm_p50": med([r["ms"] for r in e2e[1:]]), "rows": e2e}
        rec["cached_retrieval_ms"] = {"p50": med(cached), "max": max(cached), "samples": cached}
        rec["note"] = ("cold = first search of a new retriever (vector cache build + query embedding); the Nano model "
                       "load state is not controlled (it was just used for indexing, so the model was resident)")
    finally:
        proc.terminate()
        proc.wait(timeout=15)
        log.close()
    rec["ledger"] = ledger.counts()
    out.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    print(json.dumps({k: rec[k] for k in ("index_build", "query_embedding_ms", "e2e_search_ms", "cached_retrieval_ms", "ledger")},
                     ensure_ascii=False)[:2500])


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
