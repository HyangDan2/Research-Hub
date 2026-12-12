"""WO-B01-S03-HF01 WP-03 — preliminary evidence-gate calibration, stratified group K-fold (0 provider calls).

PRELIMINARY DIAGNOSTIC — NOT FOR PRODUCTION PROMOTION.

Replays the two locked snapshots (Nano u30/snapshot/v1 with the C-1 instruct template; NVIDIA
u36nv/snapshot/nv8b-v1 with input_type roles) through the final AGCore head, records every
question's outcome at every gate point once, then runs K=4 cross-validation over the 70 retrieval
questions (4 agent-only questions excluded, as in U3.0/U3.6):

  * groups: questions sharing a gold anchor sentence are one group (same fact asked twice ->
    same fold, no leakage); missing-information questions have no anchor -> singletons;
  * strata: missing-information (8) vs answerable (62), balanced per fold (2 missing per fold),
    buckets spread by round-robin inside each stratum;
  * selection (declared before running): on the training folds maximise
        U = mean R@10 over answerable questions - missing-information false-acceptance rate,
    ties -> fewer false no-answers -> higher similarity -> higher coverage (conservative);
  * evaluation on the held-out fold only; out-of-fold (OOF) results summed with numerators and
    denominators. Also reported: the product default gate and the fixed NVIDIA candidate 0.30.

No sample is duplicated or altered. Corpus, gold and snapshots are read-only.

    python calibrate_kfold.py <corpus_root> <nano_snapshot_root> <nv_snapshot_root> <out_dir>
"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "u30"))
sys.path.insert(0, str(HERE.parent / "u36"))
sys.path.insert(0, str(HERE.parent / "u36nv"))
import retrieval_eval as RE  # noqa: E402
from final_eval import run_gate  # noqa: E402
from nv_lock_snapshot import CONFIG as NV_CONFIG, VERSION as NV_VERSION  # noqa: E402
from snapshot import Snapshot, SnapshotEmbedder, fsha  # noqa: E402

K = 4
COVERAGE = [0.0, 0.25, 0.5, 0.75]
SIMILARITY = [-1.0, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65]
DEFAULT = (0.5, 0.55)
NV_CANDIDATE = (0.5, 0.3)
BUCKETS = ("SMALL", "MEDIUM", "LARGE_SINGLE", "MULTI_FILE")


def h(s: str) -> int:
    return int(hashlib.sha1(s.encode()).hexdigest(), 16)


def make_folds(qs):
    parent = {q["id"]: q["id"] for q in qs}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    by_anchor = {}
    for q in qs:
        for a in (q.get("gold") or {}).get("anchors") or []:
            by_anchor.setdefault(a["text"], []).append(q["id"])
    for ids in by_anchor.values():
        for other in ids[1:]:
            parent[find(other)] = find(ids[0])
    groups = {}
    for q in qs:
        groups.setdefault(find(q["id"]), []).append(q)
    folds = {k: [] for k in range(K)}
    for stratum in (True, False):   # missing first, then answerable
        gs = [g for g in groups.values() if (g[0]["kind"] == "missing") == stratum]
        gs.sort(key=lambda g: (-len(g), BUCKETS.index(g[0]["bucket"]), h(g[0]["id"])))
        for g in gs:
            load = lambda k: (sum(1 for q in folds[k] if (q["kind"] == "missing") == stratum), len(folds[k]),
                              sum(1 for q in folds[k] if q["bucket"] == g[0]["bucket"]), k)
            target = min(range(K), key=load)
            folds[target].extend(g)
    return {q["id"]: k for k, members in folds.items() for q in members}, \
        {k: sorted({q["id"] for q in members}) for k, members in folds.items()}, \
        sorted(len(g) for g in groups.values() if len(g) > 1)


def agg(rows):
    ans = [r for r in rows if r["kind"] != "missing"]
    miss = [r for r in rows if r["kind"] == "missing"]
    s = lambda key: sum(r[key] for r in ans)
    return {"answerable_n": len(ans), "recall_sum": round(s("recall@10"), 4),
            "recall@10": round(s("recall@10") / len(ans), 4) if ans else None,
            "precision@10": round(s("precision@10") / len(ans), 4) if ans else None,
            "mrr@10": round(s("rr@10") / len(ans), 4) if ans else None,
            "false_no_answer": sum(r["no_answer"] for r in ans), "false_no_answer_den": len(ans),
            "missing_false_acceptance": sum(not r["no_answer"] for r in miss), "missing_den": len(miss),
            "stale_hits": sum(r["stale_hit10"] for r in rows)}


def utility(a):
    fa_rate = a["missing_false_acceptance"] / a["missing_den"] if a["missing_den"] else 0.0
    return (round((a["recall@10"] or 0.0) - fa_rate, 9), -a["false_no_answer"])


def main():
    root, nano_root, nv_root, out = (Path(a) for a in sys.argv[1:5])
    out.mkdir(parents=True, exist_ok=True)
    man = json.loads((root / "gold/manifest.json").read_text())
    for f in man["files"]:
        assert fsha(root / f["path"]) == f["sha256"], f["path"]
    questions = [json.loads(l) for l in (root / "gold/questions.jsonl").read_text().splitlines() if l]
    qs_all = [q for q in questions if not q["agent_only"]]
    fold_of, fold_ids, linked = make_folds(qs_all)
    nano_snap = Snapshot(nano_root, RE.SNAPSHOT_VERSION, RE.SNAPSHOT_CONFIG)
    nv_snap = Snapshot(nv_root, NV_VERSION, NV_CONFIG)
    assert nano_snap.locked and nv_snap.locked
    from app.workspace.embedding import apply_query_template
    nano = SnapshotEmbedder(nano_snap, dta=None, query_template=RE.SNAPSHOT_CONFIG["query_templates"]["instruct"])
    nano.query_text = lambda text: apply_query_template(nano.query_template, text)
    nv = SnapshotEmbedder(nv_snap, dta=None, query_template="")
    nv.input_types = frozenset({"query", "passage"})
    # outcomes[model|mode][point] -> {qid: row}
    outcomes = {}
    for bucket in BUCKETS:
        files = [f for f in man["files"] if f["bucket"] == bucket and "revision" not in f]
        qs = [q for q in qs_all if q["bucket"] == bucket]
        for mname, emb in (("nano", nano), ("nv", nv)):
            with tempfile.TemporaryDirectory() as t:
                env = RE.make_env(Path(t), emb)
                ws, ids, _ = RE.index_bucket(env, bucket, files, root)
                gold, rev, _ = RE.gold_chunks(env, ids, qs)
                emb.prefetch_queries([q["query"] for q in qs])
                for mode in ("hybrid", "vector"):
                    table = outcomes.setdefault(f"{mname}|{mode}", {})
                    for cov in COVERAGE:
                        for sim in SIMILARITY:
                            rows = run_gate(env, ws, ids, qs, gold, rev, mode, cov, sim)
                            table.setdefault(f"{cov}|{sim}", {}).update({r["id"]: r for r in rows})
        print(bucket, "done", flush=True)
    assert nano.calls == 0 and nv.calls == 0
    result = {"status": "PRELIMINARY DIAGNOSTIC — NOT FOR PRODUCTION PROMOTION",
              "k": K, "questions": len(qs_all), "provider_calls": nano.calls + nv.calls,
              "selection_rule": "maximise mean R@10(answerable) - missing false-acceptance rate on training folds; "
                                "ties: fewer false no-answers, higher similarity, higher coverage",
              "folds": {k: {"n": len(v), "missing": sum(1 for q in qs_all if q["id"] in v and q["kind"] == "missing"),
                            "by_bucket": {b: sum(1 for q in qs_all if q["id"] in v and q["bucket"] == b) for b in BUCKETS},
                            "ids": v} for k, v in fold_ids.items()},
              "linked_groups_sizes": linked, "models": {}}
    points = [(c, s) for c in COVERAGE for s in SIMILARITY]
    for key, table in outcomes.items():
        per_fold, oof_rows = [], []
        for k in range(K):
            train = [q["id"] for q in qs_all if fold_of[q["id"]] != k]
            test = [q["id"] for q in qs_all if fold_of[q["id"]] == k]

            def score(p, ids):
                return agg([table[f"{p[0]}|{p[1]}"][i] for i in ids])
            best = max(points, key=lambda p: (*utility(score(p, train)), p[1], p[0]))
            held = score(best, test)
            per_fold.append({"fold": k, "train_n": len(train), "test_n": len(test), "chosen": {"coverage": best[0], "similarity": best[1]},
                             "train": score(best, train), "held_out": held,
                             "held_out_default": score(DEFAULT, test)})
            oof_rows += [table[f"{best[0]}|{best[1]}"][i] for i in test]
        full = lambda p: agg([table[f"{p[0]}|{p[1]}"][q["id"]] for q in qs_all])
        by_bucket = lambda p: {b: agg([table[f"{p[0]}|{p[1]}"][q["id"]] for q in qs_all if q["bucket"] == b]) for b in BUCKETS}
        chosen = [f["chosen"] for f in per_fold]
        result["models"][key] = {
            "per_fold": per_fold,
            "oof": agg(oof_rows), "oof_by_bucket": {b: agg([r for r in oof_rows if r["id"] in {q["id"] for q in qs_all if q["bucket"] == b}]) for b in BUCKETS},
            "default_full": full(DEFAULT), "default_by_bucket": by_bucket(DEFAULT),
            "nv_candidate_full": full(NV_CANDIDATE), "nv_candidate_by_bucket": by_bucket(NV_CANDIDATE),
            "ungated_full": full((0.0, -1.0)),
            "chosen_similarity_range": [min(c["similarity"] for c in chosen), max(c["similarity"] for c in chosen)],
            "chosen_coverage_range": [min(c["coverage"] for c in chosen), max(c["coverage"] for c in chosen)],
            "sweep_full": {f"cov={c}|sim={s}": full((c, s)) for c, s in points},
        }
    (out / "kfold_calibration.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps({k: {"oof": v["oof"], "chosen_sim": v["chosen_similarity_range"], "chosen_cov": v["chosen_coverage_range"]}
                      for k, v in result["models"].items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
