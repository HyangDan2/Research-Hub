"""WO-B01-S03-HF01 WP-05 — product-path E2E on the micro fixture (test bench only).

    python hf01_e2e.py <agcore|agtools> <gw|dta> <base_url> <route> <token_file> <state_dir> <out.json>

agcore : AGCore workspace product code (build_embedder -> GatewayEmbeddingProvider, CompositeIngestor,
         WorkspaceIndexer, WorkspaceRetriever, explicit reindex) over real HTTP.
agtools: AGTools attachment product code (vector_index.gateway_embed, semantic_index worker / search /
         status, admin reindex endpoint via the FastAPI app) over real HTTP.
gw     : isolated HF01 Gateway candidate on the Pi (forwarded), NVIDIA nemotron-3.5-embed-8b -> external.
dta    : isolated DTA (git archive of the HF01 commit) on this Mac -> Nano (LAN).

Every embedding request is reserved in the cumulative S03 ledger *before* it is sent (CallLedger:
cap 100 external, never raised; HTTP 429 -> marker, the run stops, no retry). A per-run cap is also
enforced. Tokens are read from a 0600 file and never written to the output.
"""
from __future__ import annotations

import json
import os
import sys
import time
import uuid
from pathlib import Path

WS = Path("/Users/jaehyukshim/AGWS/HDAI-R36-PRE")
EV = WS / "Research-Hub/evidence/b01-s03"
sys.path.insert(0, str(EV / "u30"))
from call_ledger import CallLedger, CallRefused  # noqa: E402

LEDGER = EV / "u36nv/pi_run/calls.jsonl"            # the existing cumulative S03 external ledger
RUN_CAP = 6                                          # expected 4 sends per component run

# Micro fixture: 5 unique passages in total (3 workspace, 2 attachment), reused by every run.
WS_FILE = ("hf01/출장_규정.md",
           "출장 숙박비 상한은 1박 12만원이다.\n\n"
           "출장비 정산은 귀임 후 30일 이내에 신청한다.\n\n"
           "해외 출장 항공권은 이코노미석을 원칙으로 한다.\n")
WS_PASSAGES = [p for p in WS_FILE[1].split("\n\n") if p.strip()]
ATT_PASSAGES = ["열 회수 환기 장치의 필터는 여섯 달에 한 번 교체한다.",
                "보일러 배관 동파 방지 밸브는 영하 5도 이하에서 연다."]
WS_QUERY, WS_EXPECT = "숙박비는 하루에 얼마까지 쓸 수 있나요?", "12만원"
ATT_QUERY, ATT_EXPECT = "환기 장치 필터 교체 주기", "필터"


class Wire:
    def __init__(self, boundary, target, purpose_ref):
        self.ledger, self.boundary, self.target, self.purpose = CallLedger(LEDGER), boundary, target, purpose_ref
        self.sent, self._pending = [], {}

    def counts(self):
        return self.ledger.counts()

    def request(self, request):
        if request.method == "POST" and request.url.path.endswith("/embeddings"):
            if len(self.sent) >= RUN_CAP:
                raise CallRefused("run_cap_reached")
            body = json.loads(request.content)
            done = self.ledger.send(boundary=self.boundary, target=self.target, purpose=self.purpose[0],
                                    n_inputs=len(body["input"]))
            self.sent.append({"purpose": self.purpose[0], "input_type": body.get("input_type"),
                              "n_inputs": len(body["input"]), "model": body.get("model"), "status": None})
            self._pending[id(request)] = (done, time.perf_counter(), self.sent[-1])

    def response(self, request, response):
        item = self._pending.pop(id(request), None)
        if item:
            done, t0, rec = item
            rec["status"] = response.status_code
            rec["latency_ms"] = round((time.perf_counter() - t0) * 1000, 1)
            done(response.status_code, rec["latency_ms"])
            if response.status_code == 429:
                raise SystemExit("HTTP 429 — run stopped (no retry)")


def hook_httpx(wire):
    import httpx
    orig = httpx.HTTPTransport.handle_request

    def handle(self, request):
        wire.request(request)
        response = orig(self, request)
        wire.response(request, response)
        return response
    httpx.HTTPTransport.handle_request = handle


# ------------------------------------------------------------------------------------------- AGCore
def run_agcore(base, route, token, state, wire, rec):
    sys.path.insert(0, str(WS / "AGPilot0005"))
    os.environ.update(AGCORE_GATEWAY_URL=base, AGCORE_GATEWAY_ROUTE=route, AGCORE_GATEWAY_TOKEN=token)
    from retrieval_eval import make_env
    from app.workspace import index_identity as ii
    from app.workspace.config import WorkspaceSettings
    from app.workspace.contracts import SearchMode, WorkspaceWriteRequest
    from app.workspace.embedding import build_embedder

    def embedder():
        return build_embedder(WorkspaceSettings.for_testing(state / "cfg", embedding_provider="auto"))

    def search(env, ws, q):
        r = env.retriever.search(ws, q, mode=SearchMode.HYBRID, top_k=5)
        return {"mode_effective": r.mode_effective.value, "degraded": r.degraded, "reason": r.degradation_reason,
                "embedding": r.provider_status.embedding,
                "top": (r.results[0].excerpt if r.results else None),
                "hit": bool(r.results) and WS_EXPECT in (r.results[0].excerpt or ""),
                "vector_matched": any("vector" in (x.matched_by or []) for x in r.results),
                "evidence_policy": (getattr(r, "evidence", None) or {}).get("policy") if isinstance(getattr(r, "evidence", None), dict) else None}

    emb = embedder()
    assert emb.available, getattr(emb, "unavailable_reason", None)
    env = make_env(state / "ws", emb)
    ws = env.manager.create_workspace(env.scope, "hf01").workspace_id
    wire.purpose[0] = "agcore.index_workspace"
    env.manager.write_file(ws, env.scope, WorkspaceWriteRequest(path=WS_FILE[0], content=WS_FILE[1]))
    env.indexer.run_pending(limit=10, workspace_id=ws)
    rec["chunks"] = env.store.count_chunks(ws)
    rec["embedder"] = {"class": type(emb).__name__, "available": emb.available, "model_id": emb.model_id,
                       "dimension": emb.dimension, "input_types": sorted(emb.input_types),
                       "input_type_required": getattr(emb, "input_type_required", None),
                       "revision": (getattr(emb, "fingerprint_doc", None) or {}).get("provider", {}).get("model_revision"),
                       "process_local_identity": "unverified_epoch" in (getattr(emb, "fingerprint_doc", None) or {}),
                       "index_key": emb.index_key}
    rec["index_after_build"] = env.indexer.index_identity_status(ws)
    wire.purpose[0] = "agcore.search"
    rec["search_1"] = search(env, ws, WS_QUERY)
    from app.workspace.retrieval_policy import resolve
    rec["policy_resolved"] = resolve(emb.fingerprint_doc, env.settings, semantic=True)
    first_key = emb.index_key

    # restart: new process epoch, new embedder / indexer / retriever over the same store
    ii._PROCESS_EPOCH = uuid.uuid4().hex
    emb2 = embedder()
    env2 = make_env(state / "ws", emb2)
    wire.purpose[0] = "agcore.after_restart"
    n0 = len(wire.sent)
    env2.indexer.run_pending(limit=10)
    env2.indexer.backfill_vectors()
    rec["after_restart"] = {"index_key_changed": emb2.index_key != first_key,
                            "status": env2.indexer.index_identity_status(ws), "search": search(env2, ws, WS_QUERY)}
    rec["after_restart"]["provider_calls"] = len(wire.sent) - n0
    rec["after_restart"]["vector_keys"] = env2.store.vector_keys(ws)
    # explicit reindex (existing API operation)
    wire.purpose[0] = "agcore.explicit_reindex"
    env2.indexer.reindex(ws, env2.scope)
    env2.indexer.run_pending(limit=10, workspace_id=ws)
    wire.purpose[0] = "agcore.search_after_reindex"
    rec["after_reindex"] = {"status": env2.indexer.index_identity_status(ws), "search": search(env2, ws, WS_QUERY)}
    n1 = len(wire.sent)
    env2.indexer.run_pending(limit=10)
    env2.indexer.backfill_vectors()
    rec["after_reindex"]["idle_extra_calls"] = len(wire.sent) - n1


# ------------------------------------------------------------------------------------------ AGTools
def run_agtools(base, route, token, state, wire, rec):
    os.environ["HD2_DATA_DIR"] = str(state / "agtools")
    sys.path.insert(0, str(WS / "AGPilot0006"))
    from app.config import settings
    settings.DATA_DIR = state / "agtools"
    settings.DOCUMENTS_DIR = settings.DATA_DIR / "documents"
    settings.DATABASE_PATH = settings.DATA_DIR / "metadata.sqlite3"
    settings.init_directories()
    settings.SERVICE_TOKEN = "hf01-e2e-local-only-service-token-0123456789"
    from app.core.database import DocumentRepository, get_db_connection, init_db
    from app.services import semantic_index, vector_index
    from app.storage.store import DocumentStore
    init_db()
    vector_index.GATEWAY_URL, vector_index.GATEWAY_ROUTE, vector_index.GATEWAY_TOKEN = base, route, token
    vector_index.EMBEDDING_URL = ""
    vector_index._profile_cache.clear()
    with get_db_connection() as conn:
        semantic_index.init_schema(conn)
    semantic_index.set_paused(False)
    semantic_index.save_settings(True, 0.0)
    semantic_index.quiet_hours = lambda: True
    profile = vector_index.gateway_profile() or {}
    rec["profile"] = {k: profile.get(k) for k in ("available", "model", "model_config_id", "dimensions", "input_types",
                                                  "input_type_required", "model_revision", "revision_available",
                                                  "embedding_identity", "capability_source")}
    doc = "doc_hf01_att"
    DocumentRepository.create_document(doc, "hf01.pdf", "hash-hf01", "pdf", "application/pdf", 10)
    DocumentStore(doc).save_parsed_data({}, "", [{"chunk_id": f"{doc}_c{i}", "content": t, "source": {"type": "pdf", "page": 1}}
                                                 for i, t in enumerate(ATT_PASSAGES)])
    DocumentRepository.update_status(doc, "completed")

    def drain():
        idle = 0
        for _ in range(40):
            idle = 0 if semantic_index.index_next_batch() else idle + 1
            if idle >= 3:
                return

    def search():
        hits = semantic_index.search(doc, ATT_QUERY, 3)
        top = hits[0][0] if hits else None
        return {"hits": len(hits), "top_chunk": top, "hit": top == f"{doc}_c0",
                "top_score": round(hits[0][1], 4) if hits else None}

    wire.purpose[0] = "agtools.index_attachment"
    drain()
    rec["status_after_build"] = semantic_index.status()
    first_key = semantic_index.model_key()
    wire.purpose[0] = "agtools.search"
    rec["search_1"] = search()
    # restart
    semantic_index._PROCESS_EPOCH = uuid.uuid4().hex
    semantic_index._REINDEX_AUTHORIZED.clear()
    vector_index._profile_cache.clear()
    wire.purpose[0] = "agtools.after_restart"
    n0 = len(wire.sent)
    drain()
    rec["after_restart"] = {"index_key_changed": semantic_index.model_key() != first_key,
                            "status": semantic_index.status(), "search": search()}
    rec["after_restart"]["provider_calls"] = len(wire.sent) - n0
    # explicit reindex through the admin endpoint
    from fastapi.testclient import TestClient
    from app.main import app
    hdr = {"X-Service-Token": settings.SERVICE_TOKEN, "X-Owner-Id": "hf01-e2e", "X-Tenant-Id": "default_tenant",
           "X-HD2Lab-User": "hf01-e2e", "X-HD2Lab-Role": "admiral"}
    r = TestClient(app).post("/api/v1/settings/embeddings/reindex", headers=hdr)
    rec["reindex_endpoint"] = {"status": r.status_code, "index_state": r.json().get("index_state") if r.status_code == 200 else None}
    wire.purpose[0] = "agtools.explicit_reindex"
    drain()
    wire.purpose[0] = "agtools.search_after_reindex"
    rec["after_reindex"] = {"status": semantic_index.status(), "search": search()}
    n1 = len(wire.sent)
    drain()
    rec["after_reindex"]["idle_extra_calls"] = len(wire.sent) - n1


def main():
    component, target, base, route, token_file, state, out = sys.argv[1:8]
    state, out = Path(state), Path(out)
    state.mkdir(parents=True, exist_ok=True)
    token = Path(token_file).read_text().strip()
    boundary = "external" if target == "gw" else "lan"
    tgt = ("pi-hf01-candidate:hd2ai-beta-qa->nvidia/nemotron-3.5-embed-8b" if target == "gw"
           else "mac-dta-hf01:18867/provider-adapter->nano/qwen3-embedding:0.6b")
    wire = Wire(boundary, tgt, ["init"])
    before = wire.counts()
    assert not before["http429"], "HTTP 429 marker present"
    rec = {"component": component, "target": target, "route": route, "ledger_before": before,
           "expected_sends": 4, "run_cap": RUN_CAP,
           "fixture": {"workspace_passages": len(WS_PASSAGES), "attachment_passages": len(ATT_PASSAGES)}}
    if boundary == "external":
        assert 100 - before["external"] >= RUN_CAP, "not enough external budget"
    hook_httpx(wire)
    try:
        (run_agcore if component == "agcore" else run_agtools)(base, route, token, state, wire, rec)
        rec["completed"] = True
    except (CallRefused, AssertionError, SystemExit) as exc:
        rec["completed"], rec["stopped"] = False, f"{type(exc).__name__}: {exc}"
    rec["wire"] = wire.sent
    rec["ledger_after"] = wire.counts()
    text = json.dumps(rec, ensure_ascii=False, indent=1, default=str)
    assert token not in text
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text + "\n")
    print(text[:6000])


if __name__ == "__main__":
    main()
