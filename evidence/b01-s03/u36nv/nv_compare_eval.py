"""WO-B01-S03 U3.6 comparison: Nano qwen3-embedding:0.6b vs NVIDIA nemotron-3.5-embed-8b (0 provider calls).

Both models are replayed from their OWN locked snapshots (Nano: u30 snapshot v1, NVIDIA: nv8b-v1) through
the final AGCore head, in one run, on the same corpus v1, gold, rubric and evidence-gate defaults.
Each model has its own embedder, fingerprint and index (never shared); every vector read is checked
against the reading embedder's active key.

  Nano : C-1 default -> instruct query template, passages raw, no input_type.
  NVIDIA: input_type query / passage (the model requires it), no text template.

    python nv_compare_eval.py <corpus_root> <nano_snapshot_root> <nv_snapshot_root> <out_dir>
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "u30"))
sys.path.insert(0, str(HERE.parent / "u36"))
import retrieval_eval as RE  # noqa: E402
from call_ledger import CallLedger  # noqa: E402
from final_eval import COVERAGE, SIMILARITY, CrossFingerprintProbe, metrics, run_gate, split_of  # noqa: E402
from nv_lock_snapshot import CONFIG as NV_CONFIG, VERSION as NV_VERSION  # noqa: E402
from snapshot import Snapshot, SnapshotEmbedder, fsha  # noqa: E402


def main():
    root, nano_root, nv_root, out = (Path(a) for a in sys.argv[1:5])
    out.mkdir(parents=True, exist_ok=True)
    man = json.loads((root / "gold/manifest.json").read_text())
    for f in man["files"]:
        assert fsha(root / f["path"]) == f["sha256"], f["path"]
    questions = [json.loads(l) for l in (root / "gold/questions.jsonl").read_text().splitlines() if l]
    nano_snap = Snapshot(nano_root, RE.SNAPSHOT_VERSION, RE.SNAPSHOT_CONFIG)
    nv_snap = Snapshot(nv_root, NV_VERSION, NV_CONFIG)
    assert nano_snap.locked and nv_snap.locked, "replay only"
    ledger = CallLedger(out / "calls.jsonl")
    from app.workspace.embedding import apply_query_template

    nano = SnapshotEmbedder(nano_snap, dta=None, ledger=ledger, query_template=RE.SNAPSHOT_CONFIG["query_templates"]["instruct"])
    nano.query_text = lambda text: apply_query_template(nano.query_template, text)
    nv = SnapshotEmbedder(nv_snap, dta=None, ledger=ledger, query_template="")
    nv.input_types = frozenset({"query", "passage"})   # declared role encoding -> part of its fingerprint
    models = {"nano": nano, "nv": nv}

    import subprocess
    head = subprocess.run(["git", "-C", str(RE.AGCORE), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    results = {"agcore": head, "corpus_sha256": man["corpus_sha256"], "query_set_sha256": man["query_set_sha256"],
               "snapshots": {"nano": {"version": RE.SNAPSHOT_VERSION, "files": nano_snap.manifest["files"]},
                             "nv": {"version": NV_VERSION, "files": nv_snap.manifest["files"]}},
               "buckets": {}, "sweep": {}, "paired": {}}
    per_q = {}
    for bucket in ("SMALL", "MEDIUM", "LARGE_SINGLE", "MULTI_FILE"):
        files = [f for f in man["files"] if f["bucket"] == bucket and "revision" not in f]
        qs = [q for q in questions if q["bucket"] == bucket and not q["agent_only"]]
        B = {"questions": len(qs), "configs": {}, "index": {}}
        with tempfile.TemporaryDirectory() as t0, tempfile.TemporaryDirectory() as t1, tempfile.TemporaryDirectory() as t2:
            lenv = RE.make_env(Path(t0), None)
            lws, lids, _ = RE.index_bucket(lenv, bucket, files, root)
            lgold, lrev, _ = RE.gold_chunks(lenv, lids, qs)
            envs, probes = {}, {}
            for name, tdir in (("nano", t1), ("nv", t2)):
                env = RE.make_env(Path(tdir), models[name])
                probes[name] = CrossFingerprintProbe(env)
                ws, ids, idx_s = RE.index_bucket(env, bucket, files, root)
                gold, rev, _ = RE.gold_chunks(env, ids, qs)
                models[name].prefetch_queries([q["query"] for q in qs])
                envs[name] = (env, ws, ids, gold, rev)
                st = env.indexer.index_identity_status(ws)
                B["index"][name] = {"key": st["index_key"], "fingerprint_sha256": st["fingerprint_sha256"], "state": st["state"],
                                    "chunks": st["chunks"], "missing_vectors": st["missing_vectors"], "replay_index_s": idx_s}
            assert B["index"]["nano"]["key"] != B["index"]["nv"]["key"]
            assert B["index"]["nano"]["fingerprint_sha256"] != B["index"]["nv"]["fingerprint_sha256"]
            configs = [("keyword", lenv, lws, lids, lgold, lrev, "keyword")]
            for name in ("nano", "nv"):
                env, ws, ids, gold, rev = envs[name]
                configs += [(f"{name}_hybrid", env, ws, ids, gold, rev, "hybrid"), (f"{name}_vector", env, ws, ids, gold, rev, "vector")]
            for cname, env, ws, ids, gold, rev, mode in configs:
                for gated in (True, False):
                    RE.run_config(env, ws, ids, qs[:3], gold, rev, mode, gated)   # warm-up
                    rows = RE.run_config(env, ws, ids, qs, gold, rev, mode, gated)
                    key = f"{cname}|{'gated' if gated else 'ungated'}"
                    mm = metrics(rows)
                    B["configs"][key] = RE.summarize(rows) | {k: mm[k] for k in ("false_no_answer_rate", "missing_false_acceptance",
                                                                                 "missing_correct_no_answer")}
                    per_q[f"{bucket}|{key}"] = rows
                if cname.startswith("nv_"):
                    grid = {}
                    for cov in COVERAGE:
                        for sim in SIMILARITY:
                            rows = run_gate(env, ws, ids, qs, gold, rev, mode, cov, sim)
                            grid[f"cov={cov}|sim={sim}"] = {sp: metrics([r for r in rows if split_of(r["id"]) == sp])
                                                            for sp in ("calibration", "held_out")}
                    results["sweep"][f"{bucket}|{cname}"] = grid
            B["cross_fingerprint"] = {n: {"vector_reads": p.reads, "cross_fingerprint_reads": p.cross} for n, p in probes.items()}
        # paired, per question (same questions, same gold, gated hybrid)
        a = {r["id"]: r for r in per_q[f"{bucket}|nano_hybrid|gated"] if "recall@10" in r}
        b = {r["id"]: r for r in per_q[f"{bucket}|nv_hybrid|gated"] if "recall@10" in r}
        diffs = {qid: round(b[qid]["recall@10"] - a[qid]["recall@10"], 4) for qid in a}
        results["paired"][bucket] = {"n": len(diffs), "nv_better": sum(d > 0 for d in diffs.values()),
                                     "nano_better": sum(d < 0 for d in diffs.values()), "tied": sum(d == 0 for d in diffs.values()),
                                     "per_question": diffs}
        results["buckets"][bucket] = B
        c = B["configs"]
        print(bucket, "nano", c["nano_hybrid|gated"]["recall@10"], "nv", c["nv_hybrid|gated"]["recall@10"],
              "kw", c["keyword|gated"]["recall@10"], json.dumps(B["cross_fingerprint"]), flush=True)
    results["provider_calls_this_run"] = nano.calls + nv.calls
    results["ledger"] = ledger.counts()
    (out / "summary.json").write_text(json.dumps(results, ensure_ascii=False, indent=1) + "\n")
    (out / "per_question.json").write_text(json.dumps(per_q, ensure_ascii=False) + "\n")
    print(json.dumps({"provider_calls_this_run": results["provider_calls_this_run"], "ledger": results["ledger"]}))


if __name__ == "__main__":
    main()
