"""WO-B01-S03 U3.0 — retrieval baselines on the fixed corpus (keyword / Local Hash hybrid / semantic hybrid)
plus the structural Direct Reading cost. Test-bench only: it drives AGCore fcf831e's production
ingestor, chunker, indexer and WorkspaceRetriever in a temporary workspace and adds nothing to any runtime.

Builds on tests/bench/r34_rag_eval.py (same production objects, same gating semantics) and adds what
U3.0 needs: chunk-level gold anchors, Recall/Precision@5/@10, size buckets, stale-revision check,
no-answer accuracy, retrieval context tokens, the embedding snapshot (U3.0-C) and the call ledger.

    python retrieval_eval.py <corpus_root> <snapshot_root> <out_dir> [--build]
"""
from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
AGCORE = Path("/Users/jaehyukshim/AGWS/HDAI-R36-PRE/AGPilot0005")
sys.path.insert(0, str(AGCORE))
sys.path.insert(0, str(AGCORE / "tests/bench"))
sys.path.insert(0, str(HERE))

from call_ledger import CallLedger  # noqa: E402
from snapshot import Snapshot, SnapshotEmbedder, fsha  # noqa: E402

QWEN_QUERY_TEMPLATE = "Instruct: Given a question, retrieve passages from the documents that answer it\nQuery:{query}"
SNAPSHOT_VERSION = "v1"
SNAPSHOT_CONFIG = {
    "provider": "DTA d3838bb (isolated, :18867) route embedding -> model config qwen-embedding",
    "transport": "AGCore-bench -> DTA /internal/provider-adapter/embeddings -> Ollama native /api/embed",
    "node": "http://192.168.219.110:11434 (LAN, private boundary)", "boundary": "lan",
    "model_id": "qwen3-embedding:0.6b",
    "model_revision": "ollama digest ac6da0dfba84a81fdbfbaf330198c33cd77c4cdfc53e8bc50eb581914a15621d",
    "dimension": 1024, "normalization": "l2 (measured: every norm 1.0)", "distance_metric": "cosine",
    "request": {"input_type": None, "truncate": False, "num_ctx": 8192, "keep_alive": "5m", "batch": 8},
    "passage_prefix": None,
    "query_templates": {"raw": None, "instruct": QWEN_QUERY_TEMPLATE},
    "chunking": "AGCore r2w-chunker-v1, target 768 / max 1024 / overlap 96 (AGCore token estimate units)",
}
TOPK = 10
CTX_TOPK = 8   # workspace.retrieve default top_k


def norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def pct(values, q):
    if not values:
        return None
    s = sorted(values)
    return round(s[min(len(s) - 1, max(0, math.ceil(q * len(s)) - 1))], 2)


def make_env(tmp: Path, embedder):
    from app.workspace.config import WorkspaceSettings
    from app.workspace.indexer import WorkspaceIndexer
    from app.workspace.ingest import CompositeIngestor
    from app.workspace.manager import WorkspaceManager
    from app.workspace.retrieval import WorkspaceRetriever
    from app.workspace.storage import WorkspaceStorage
    from app.workspace.store import WorkspaceStore
    from app.workspace.embedding import build_embedder
    from r34_baseline_local import Scope

    settings = WorkspaceSettings.for_testing(tmp)
    settings.embedding_provider = "local"
    settings.max_files_per_workspace, settings.max_workspace_bytes = 1_000_000, 10 ** 12
    settings.max_file_bytes = 20 * 1024 * 1024
    store = WorkspaceStore(settings.resolved_db_path())
    storage = WorkspaceStorage(settings.resolved_storage_root(), max_file_bytes=settings.max_file_bytes)
    manager = WorkspaceManager(store, storage, settings)
    emb = embedder if embedder is not None else build_embedder(settings)
    indexer = WorkspaceIndexer(manager, settings, CompositeIngestor(settings), embedder=emb)
    retriever = WorkspaceRetriever(store, settings, emb)
    return SimpleNamespace(settings=settings, store=store, manager=manager, indexer=indexer, retriever=retriever,
                           embedder=emb, scope=Scope())


def index_bucket(env, bucket, files, root):
    from app.workspace.contracts import WorkspaceWriteRequest
    ws = env.manager.create_workspace(env.scope, f"s03-u30-{bucket.lower()}").workspace_id
    ids, t0 = {}, time.perf_counter()
    rev1 = [f for f in files if f.get("has_rev1")]
    for f in rev1:   # older revision first
        text = (root / "corpus" / "_rev1" / bucket / f["rel"]).read_text(encoding="utf-8")
        ids[f["rel"]] = env.manager.write_file(ws, env.scope, WorkspaceWriteRequest(path=f["rel"], content=text)).file.file_id
    while env.indexer.run_pending(limit=50, workspace_id=ws):
        pass
    for f in files:
        text = (root / f["path"]).read_text(encoding="utf-8")
        res = env.manager.write_file(ws, env.scope, WorkspaceWriteRequest(path=f["rel"], content=text, overwrite=f["rel"] in ids))
        ids[f["rel"]] = res.file.file_id
    while env.indexer.run_pending(limit=50, workspace_id=ws):
        pass
    return ws, ids, round(time.perf_counter() - t0, 2)


def gold_chunks(env, ids, questions):
    """anchor -> chunk ids of the *current* revision whose text holds the anchor (or its head/tail)."""
    cur = {}
    for rel, fid in ids.items():
        chunks = env.store.chunks_for_file(fid)
        rev = max(c["file_revision"] for c in chunks)   # the current revision (older chunks, if kept, are lower)
        cur[rel] = (rev, [c for c in chunks if c["file_revision"] == rev])
    out, unmapped = {}, []
    for q in questions:
        rows = []
        for a in q["gold"]["anchors"]:
            rev, chunks = cur[a["file"]]
            t = norm_ws(a["text"])
            hit = {c["chunk_id"] for c in chunks if t in norm_ws(c["content"])}
            if not hit:
                hit = {c["chunk_id"] for c in chunks if t[:25] in norm_ws(c["content"]) or t[-25:] in norm_ws(c["content"])}
            if not hit:
                unmapped.append((q["id"], a["text"][:40]))
            rows.append(hit)
        out[q["id"]] = rows
    return out, {rel: v[0] for rel, v in cur.items()}, unmapped


def run_config(env, ws, ids, questions, gold, cur_rev, mode, gated):
    from app.workspace.contracts import SearchMode
    from app.workspace.textutil import estimate_tokens
    s = env.settings
    keep = (s.search_evidence_min_coverage, s.search_evidence_min_similarity)
    if not gated:
        s.search_evidence_min_coverage, s.search_evidence_min_similarity = 0.0, -1.0
    rel_of = {fid: rel for rel, fid in ids.items()}
    rows = []
    try:
        for q in questions:
            t = time.perf_counter()
            resp = env.retriever.search(ws, q["query"], mode=SearchMode(mode), top_k=TOPK)
            ms = (time.perf_counter() - t) * 1000
            res = list(resp.results)
            ranked = [r.chunk_id for r in res]
            row = {"id": q["id"], "kind": q["kind"], "ms": round(ms, 2), "n": len(res), "no_answer": bool(resp.no_answer),
                   "mode_effective": resp.mode_effective.value, "degraded": resp.degraded,
                   "ctx_tokens_top8": sum(estimate_tokens(r.excerpt) for r in res[:CTX_TOPK]),
                   "stale_hit10": any(r.file_revision < cur_rev.get(rel_of.get(r.file_id), 0) for r in res)}
            anchors = gold[q["id"]]
            if anchors:
                allg = set().union(*anchors)
                for k in (5, 10):
                    top = ranked[:k]
                    row[f"recall@{k}"] = round(sum(1 for g in anchors if g & set(top)) / len(anchors), 4)
                    row[f"precision@{k}"] = round(sum(1 for c in top if c in allg) / k, 4)
                gf = set(q["gold"]["files"])
                row["file_hit@10"] = any(rel_of.get(r.file_id) in gf for r in res)
                rank = next((i + 1 for i, c in enumerate(ranked) if c in allg), None)
                row["rr@10"] = round(1 / rank, 4) if rank else 0.0
            rows.append(row)
    finally:
        s.search_evidence_min_coverage, s.search_evidence_min_similarity = keep
    return rows


def summarize(rows):
    ans = [r for r in rows if "recall@10" in r]
    miss = [r for r in rows if r["kind"] == "missing"]
    stale = [r for r in rows if r["kind"] == "stale"]
    avg = lambda key, xs: round(statistics.mean(r[key] for r in xs), 4) if xs else None
    out = {"n_answerable": len(ans), "recall@5": avg("recall@5", ans), "recall@10": avg("recall@10", ans),
           "precision@5": avg("precision@5", ans), "precision@10": avg("precision@10", ans),
           "mrr@10": avg("rr@10", ans), "file_hit@10": avg("file_hit@10", ans),
           "false_no_answer": sum(r["no_answer"] for r in ans),
           "missing_n": len(miss), "missing_no_answer_correct": sum(r["no_answer"] for r in miss),
           "stale_n": len(stale), "stale_hits": sum(r["stale_hit10"] for r in rows),
           "latency_ms_p50": pct([r["ms"] for r in rows], 0.5), "latency_ms_p95": pct([r["ms"] for r in rows], 0.95),
           "ctx_tokens_top8_mean": round(statistics.mean(r["ctx_tokens_top8"] for r in rows), 1)}
    kinds = sorted({r["kind"] for r in ans})
    out["by_kind_recall@10"] = {k: avg("recall@10", [r for r in ans if r["kind"] == k]) for k in kinds}
    return out


def direct_reading(questions, files):
    """Structural cost of reading the target documents whole with workspace.read_file (no LLM)."""
    by = {f["rel"]: f for f in files}
    out = []
    for q in questions:
        targets = q["gold"]["files"] or sorted(by)   # missing / invalid: the whole bucket must be read to say "absent"
        chars = sum(by[t]["chars"] for t in targets)
        toks = sum(by[t]["est_tokens"] for t in targets)
        out.append({"id": q["id"], "kind": q["kind"], "files": len(targets), "chars": chars, "est_tokens": toks,
                    "read_calls_default_2000tok": sum(math.ceil(by[t]["chars"] / 6000) for t in targets),
                    "read_calls_max_32000tok": sum(math.ceil(by[t]["chars"] / 96000) for t in targets)})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("corpus_root", type=Path)
    ap.add_argument("snapshot_root", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--build", action="store_true", help="allow fetching snapshot misses through the isolated DTA")
    ap.add_argument("--fake", action="store_true", help="pipeline dry run with pseudo-vectors (scratch only)")
    args = ap.parse_args()
    root, out = args.corpus_root, args.out
    out.mkdir(parents=True, exist_ok=True)
    man = json.loads((root / "gold/manifest.json").read_text())
    for f in man["files"]:
        assert fsha(root / f["path"]) == f["sha256"], f["path"]
    assert fsha(root / "gold/questions.jsonl") == man["query_set_sha256"]
    questions = [json.loads(l) for l in (root / "gold/questions.jsonl").read_text().splitlines() if l]
    ledger = CallLedger(out / "calls.jsonl")
    snap = Snapshot(args.snapshot_root, SNAPSHOT_VERSION, SNAPSHOT_CONFIG)
    if snap.locked and args.build:
        print("snapshot already locked: --build ignored, no provider call will be made")
    dta_ctx = None
    if not snap.locked:
        if not args.build:
            raise SystemExit("snapshot missing; run with --build")
        if args.fake:
            dta_ctx = "FAKE"
        else:
            from dta_instance import DTA
            dta_ctx = DTA(out / "dta").__enter__()
    sem = SnapshotEmbedder(snap, dta=dta_ctx, ledger=ledger)
    results = {"corpus_sha256": man["corpus_sha256"], "query_set_sha256": man["query_set_sha256"],
               "agcore": "fcf831e (AGPilot0005 feat/b01-s03 head, clean)", "snapshot_version": SNAPSHOT_VERSION,
               "snapshot_locked_at_start": snap.locked, "top_k": TOPK, "buckets": {}}
    per_q = {}
    try:
        for bucket in ("SMALL", "MEDIUM", "LARGE_SINGLE", "MULTI_FILE"):
            files = [f for f in man["files"] if f["bucket"] == bucket and "revision" not in f]
            qs = [q for q in questions if q["bucket"] == bucket and not q["agent_only"]]
            B = {"files": len(files), "questions": len(qs), "configs": {}}
            with tempfile.TemporaryDirectory() as t1, tempfile.TemporaryDirectory() as t2:
                lenv = make_env(Path(t1), None)
                lws, lids, l_index_s = index_bucket(lenv, bucket, files, root)
                calls0 = sem.calls
                senv = make_env(Path(t2), sem)
                sws, sids, s_index_s = index_bucket(senv, bucket, files, root)
                B["index"] = {"local_hash_s": l_index_s, "semantic_s": s_index_s, "semantic_embed_calls": sem.calls - calls0,
                              "local_key": lenv.embedder.index_key, "semantic_key": sem.index_key,
                              "chunks_current": sum(len(senv.store.chunks_for_file(fid)) for fid in sids.values())}
                lgold, lrev, lun = gold_chunks(lenv, lids, qs)
                sgold, srev, sun = gold_chunks(senv, sids, qs)
                assert not lun and not sun, (lun, sun)
                calls1 = sem.calls
                for tmpl_name in ("raw", "instruct"):
                    sem.query_template = SNAPSHOT_CONFIG["query_templates"][tmpl_name] or ""
                    sem.prefetch_queries([q["query"] for q in qs])
                B["query_embed_calls"] = sem.calls - calls1
                configs = [("keyword", lenv, lws, lids, lgold, lrev, "keyword", None),
                           ("local_hash_hybrid", lenv, lws, lids, lgold, lrev, "hybrid", None),
                           ("local_hash_vector", lenv, lws, lids, lgold, lrev, "vector", None),
                           ("semantic_hybrid_raw", senv, sws, sids, sgold, srev, "hybrid", "raw"),
                           ("semantic_vector_raw", senv, sws, sids, sgold, srev, "vector", "raw"),
                           ("semantic_hybrid_instruct", senv, sws, sids, sgold, srev, "hybrid", "instruct"),
                           ("semantic_vector_instruct", senv, sws, sids, sgold, srev, "vector", "instruct")]
                for name, env, ws, ids, gold, rev, mode, tmpl in configs:
                    if tmpl:
                        sem.query_template = SNAPSHOT_CONFIG["query_templates"][tmpl] or ""
                    for gated in (True, False):
                        key = f"{name}|{'gated' if gated else 'ungated'}"
                        # warm-up pass (not recorded), then the measured pass
                        run_config(env, ws, ids, qs[:3], gold, rev, mode, gated)
                        rows = run_config(env, ws, ids, qs, gold, rev, mode, gated)
                        B["configs"][key] = summarize(rows)
                        per_q[f"{bucket}|{key}"] = rows
                dr = direct_reading(qs, files)
                B["direct_reading"] = {"est_tokens_mean": round(statistics.mean(r["est_tokens"] for r in dr), 1),
                                       "read_calls_default_mean": round(statistics.mean(r["read_calls_default_2000tok"] for r in dr), 2),
                                       "read_calls_max_mean": round(statistics.mean(r["read_calls_max_32000tok"] for r in dr), 2)}
                per_q[f"{bucket}|direct_reading"] = dr
            results["buckets"][bucket] = B
            print(bucket, json.dumps({k: v for k, v in B.items() if k != "configs"}, ensure_ascii=False), flush=True)
    finally:
        if dta_ctx and dta_ctx != "FAKE":
            dta_ctx.__exit__(None, None, None)
    if not snap.locked and not args.fake:
        man_s = snap.write({"corpus_sha256": man["corpus_sha256"], "query_set_sha256": man["query_set_sha256"],
                            "provider_calls": sem.calls, "provider_latency_ms": {
                                "p50": pct(sem.provider_latency_ms, 0.5), "p95": pct(sem.provider_latency_ms, 0.95),
                                "total_s": round(sum(sem.provider_latency_ms) / 1000, 1)},
                            "embedding_identity_reported_by_dta": getattr(sem, "last_identity", None)})
        results["snapshot_written"] = {"rows": man_s["rows"], "by_role": man_s["by_role"]}
    results["provider_calls_this_run"] = sem.calls
    results["ledger"] = ledger.counts()
    (out / "summary.json").write_text(json.dumps(results, ensure_ascii=False, indent=1) + "\n")
    (out / "per_question.json").write_text(json.dumps(per_q, ensure_ascii=False) + "\n")
    print(json.dumps({"provider_calls_this_run": sem.calls, "ledger": results["ledger"]}))


if __name__ == "__main__":
    main()
