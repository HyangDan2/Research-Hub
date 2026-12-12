"""WO-B01-S03 U3.6 — final retrieval KPI + evidence-gate diagnostic sweep (snapshot v1 replay, 0 calls).

Runs the U3.0 bench (same corpus v1, gold, rubric, snapshot v1) on the FINAL AGCore head, i.e. with
the U3.1 role encoding and the U3.2 fingerprinted index, and adds:
  * cross-fingerprint comparison count (every vector read is checked against the active key);
  * stale hit count, false no-answer rate, missing-information accuracy / false acceptance;
  * cached retrieval latency (query vector from the snapshot = cached; retrieval only);
  * C-6 diagnostic sweep: default, ungated, coverage x similarity grid per mode and bucket, on a fixed
    calibration / held-out split (question-id hash). Report only — product defaults are unchanged.

    python final_eval.py <corpus_root> <snapshot_root> <out_dir>
"""
from __future__ import annotations

import hashlib
import json
import statistics
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "u30"))
import retrieval_eval as RE  # noqa: E402
from call_ledger import CallLedger  # noqa: E402
from snapshot import Snapshot, SnapshotEmbedder, fsha  # noqa: E402

COVERAGE = [0.0, 0.25, 0.5, 0.75]
SIMILARITY = [-1.0, 0.45, 0.5, 0.55, 0.6, 0.65]
DEFAULT = (0.5, 0.55)


def split_of(qid: str) -> str:
    return "calibration" if int(hashlib.sha1(qid.encode()).hexdigest(), 16) % 2 == 0 else "held_out"


class CrossFingerprintProbe:
    """Counts vector reads whose index key differs from the embedder's active key."""

    def __init__(self, env):
        self.env, self.reads, self.cross = env, 0, 0
        store = env.store
        for name in ("load_vectors", "vector_rows_by_ids", "vector_token", "count_vectors"):
            orig = getattr(store, name)

            def wrapped(workspace_id, index_key, *a, _orig=orig, **k):
                self.reads += 1
                active = getattr(env.embedder, "index_key", None)
                if index_key != active:
                    self.cross += 1
                return _orig(workspace_id, index_key, *a, **k)
            setattr(store, name, wrapped)


def metrics(rows):
    ans = [r for r in rows if "recall@10" in r]
    miss = [r for r in rows if r["kind"] == "missing"]
    m = lambda k, xs: round(statistics.mean(r[k] for r in xs), 4) if xs else None
    return {"n": len(ans), "recall@10": m("recall@10", ans), "precision@10": m("precision@10", ans),
            "mrr@10": m("rr@10", ans),
            "false_no_answer": sum(r["no_answer"] for r in ans),
            "false_no_answer_rate": round(sum(r["no_answer"] for r in ans) / len(ans), 4) if ans else None,
            "missing_n": len(miss), "missing_correct_no_answer": sum(r["no_answer"] for r in miss),
            "missing_false_acceptance": sum(not r["no_answer"] for r in miss),
            "stale_hits": sum(r["stale_hit10"] for r in rows)}


def run_gate(env, ws, ids, qs, gold, rev, mode, cov, sim):
    s = env.settings
    keep = (s.search_evidence_min_coverage, s.search_evidence_min_similarity)
    s.search_evidence_min_coverage, s.search_evidence_min_similarity = cov, sim
    try:
        return RE.run_config(env, ws, ids, qs, gold, rev, mode, True)
    finally:
        s.search_evidence_min_coverage, s.search_evidence_min_similarity = keep


def main():
    root, snap_root, out = (Path(a) for a in sys.argv[1:4])
    out.mkdir(parents=True, exist_ok=True)
    man = json.loads((root / "gold/manifest.json").read_text())
    for f in man["files"]:
        assert fsha(root / f["path"]) == f["sha256"], f["path"]
    assert fsha(root / "gold/questions.jsonl") == man["query_set_sha256"]
    questions = [json.loads(l) for l in (root / "gold/questions.jsonl").read_text().splitlines() if l]
    snap = Snapshot(snap_root, RE.SNAPSHOT_VERSION, RE.SNAPSHOT_CONFIG)
    assert snap.locked, "snapshot v1 must be locked: replay only"
    ledger = CallLedger(out / "calls.jsonl")
    from app.workspace.embedding import apply_query_template

    def embedder(template_name):
        # one embedder (one fingerprint, one index) per query template, exactly as the product would
        # have: the template is a fixed property of the route profile and part of the fingerprint (C-1).
        e = SnapshotEmbedder(snap, dta=None, ledger=ledger,
                             query_template=RE.SNAPSHOT_CONFIG["query_templates"][template_name] or "")
        e.query_text = lambda text, _e=e: apply_query_template(_e.query_template, text)  # single-apply rule
        return e
    sems = {"raw": embedder("raw"), "instruct": embedder("instruct")}
    import subprocess
    head = subprocess.run(["git", "-C", str(RE.AGCORE), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(RE.AGCORE), "status", "--porcelain", "app"], capture_output=True, text=True).stdout.strip()
    results = {"agcore": head, "agcore_app_clean": not dirty, "corpus_sha256": man["corpus_sha256"],
               "query_set_sha256": man["query_set_sha256"], "snapshot": RE.SNAPSHOT_VERSION, "buckets": {}, "sweep": {}}
    per_q = {}
    for bucket in ("SMALL", "MEDIUM", "LARGE_SINGLE", "MULTI_FILE"):
        files = [f for f in man["files"] if f["bucket"] == bucket and "revision" not in f]
        qs = [q for q in questions if q["bucket"] == bucket and not q["agent_only"]]
        B = {"questions": len(qs), "configs": {}}
        with tempfile.TemporaryDirectory() as t1, tempfile.TemporaryDirectory() as t2, \
                tempfile.TemporaryDirectory() as t3:
            lenv = RE.make_env(Path(t1), None)
            lws, lids, l_index_s = RE.index_bucket(lenv, bucket, files, root)
            lgold, lrev, _ = RE.gold_chunks(lenv, lids, qs)
            sem_env, probes = {}, {}
            for tname, tdir in (("raw", t2), ("instruct", t3)):
                env = RE.make_env(Path(tdir), sems[tname])
                probes[tname] = CrossFingerprintProbe(env)
                ws, ids, idx_s = RE.index_bucket(env, bucket, files, root)
                gold, rev, _ = RE.gold_chunks(env, ids, qs)
                sems[tname].prefetch_queries([q["query"] for q in qs])
                sem_env[tname] = (env, ws, ids, gold, rev, idx_s)
            senv, sws, sids, sgold, srev, s_index_s = sem_env["instruct"]
            st = senv.indexer.index_identity_status(sws)
            B["index"] = {"local_hash_index_s": l_index_s, "semantic_index_replay_s": s_index_s,
                          "semantic_key": st["index_key"], "fingerprint_sha256": st["fingerprint_sha256"],
                          "index_state": st["state"], "missing_vectors": st["missing_vectors"], "stale_keys": st["stale"],
                          "raw_template_key": sem_env["raw"][0].embedder.index_key,
                          "local_key": lenv.embedder.index_key}
            renv, rws, rids, rgold, rrev, _ = sem_env["raw"]
            configs = [("keyword", lenv, lws, lids, lgold, lrev, "keyword", None),
                       ("local_hash_hybrid", lenv, lws, lids, lgold, lrev, "hybrid", None),
                       ("semantic_hybrid_raw", renv, rws, rids, rgold, rrev, "hybrid", "raw"),
                       ("semantic_hybrid_instruct", senv, sws, sids, sgold, srev, "hybrid", "instruct"),
                       ("semantic_vector_instruct", senv, sws, sids, sgold, srev, "vector", "instruct")]
            for name, env, ws, ids, gold, rev, mode, tmpl in configs:
                for gated in (True, False):
                    RE.run_config(env, ws, ids, qs[:3], gold, rev, mode, gated)   # warm-up
                    rows = RE.run_config(env, ws, ids, qs, gold, rev, mode, gated)
                    key = f"{name}|{'gated' if gated else 'ungated'}"
                    B["configs"][key] = RE.summarize(rows) | {"false_no_answer_rate": metrics(rows)["false_no_answer_rate"],
                                                             "missing_false_acceptance": metrics(rows)["missing_false_acceptance"]}
                    per_q[f"{bucket}|{key}"] = rows
                # C-6 sweep (gated grid), split by calibration / held-out
                if name in ("keyword", "local_hash_hybrid", "semantic_hybrid_instruct", "semantic_vector_instruct"):
                    grid = {}
                    for cov in COVERAGE:
                        for sim in SIMILARITY:
                            rows = run_gate(env, ws, ids, qs, gold, rev, mode, cov, sim)
                            grid[f"cov={cov}|sim={sim}"] = {sp: metrics([r for r in rows if split_of(r["id"]) == sp])
                                                            for sp in ("calibration", "held_out")}
                    results["sweep"][f"{bucket}|{name}"] = grid
            B["cross_fingerprint"] = {"vector_reads": sum(p.reads for p in probes.values()),
                                      "cross_fingerprint_reads": sum(p.cross for p in probes.values())}
            B["index_state_after"] = {t: sem_env[t][0].indexer.index_identity_status(sem_env[t][1])["state"] for t in sem_env}
        results["buckets"][bucket] = B
        print(bucket, json.dumps(B["cross_fingerprint"]), json.dumps(B["configs"]["semantic_hybrid_instruct|gated"]["recall@10"]), flush=True)
    results["provider_calls_this_run"] = sum(e.calls for e in sems.values())
    results["ledger"] = ledger.counts()
    (out / "summary.json").write_text(json.dumps(results, ensure_ascii=False, indent=1) + "\n")
    (out / "per_question.json").write_text(json.dumps(per_q, ensure_ascii=False) + "\n")
    print(json.dumps({"provider_calls_this_run": results["provider_calls_this_run"], "ledger": results["ledger"]}))


if __name__ == "__main__":
    main()
