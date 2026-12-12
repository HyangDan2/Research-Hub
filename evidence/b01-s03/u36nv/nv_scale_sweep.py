"""C-6 diagnostic only (report, no default change): evidence-gate sweep for the NVIDIA index on its own
cosine scale (top-1 answerable p50 0.336, max 0.51 -> the U3.6 grid 0.45..0.65 never admits it).
Same calibration / held-out split as U3.6. 0 provider calls (nv8b-v1 replay).

    python nv_scale_sweep.py <corpus_root> <nv_snapshot_root> <out.json>
"""
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "u30"))
sys.path.insert(0, str(HERE.parent / "u36"))
import retrieval_eval as RE  # noqa: E402
from final_eval import metrics, run_gate, split_of  # noqa: E402
from nv_lock_snapshot import CONFIG, VERSION  # noqa: E402
from snapshot import Snapshot, SnapshotEmbedder  # noqa: E402

COVERAGE = [0.0, 0.25, 0.5, 0.75]
SIMILARITY = [-1.0, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4]


def main(root: Path, nv_root: Path, out: Path):
    man = json.loads((root / "gold/manifest.json").read_text())
    questions = [json.loads(l) for l in (root / "gold/questions.jsonl").read_text().splitlines() if l]
    snap = Snapshot(nv_root, VERSION, CONFIG)
    assert snap.locked
    nv = SnapshotEmbedder(snap, dta=None, query_template="")
    nv.input_types = frozenset({"query", "passage"})
    res = {}
    for bucket in ("SMALL", "MEDIUM", "LARGE_SINGLE", "MULTI_FILE"):
        files = [f for f in man["files"] if f["bucket"] == bucket and "revision" not in f]
        qs = [q for q in questions if q["bucket"] == bucket and not q["agent_only"]]
        with tempfile.TemporaryDirectory() as t:
            env = RE.make_env(Path(t), nv)
            ws, ids, _ = RE.index_bucket(env, bucket, files, root)
            gold, rev, _ = RE.gold_chunks(env, ids, qs)
            nv.prefetch_queries([q["query"] for q in qs])
            for mode in ("hybrid", "vector"):
                grid = {}
                for cov in COVERAGE:
                    for sim in SIMILARITY:
                        rows = run_gate(env, ws, ids, qs, gold, rev, mode, cov, sim)
                        grid[f"cov={cov}|sim={sim}"] = {"all": metrics(rows)} | {
                            sp: metrics([r for r in rows if split_of(r["id"]) == sp]) for sp in ("calibration", "held_out")}
                res[f"{bucket}|nv_{mode}"] = grid
    out.write_text(json.dumps({"calls": nv.calls, "grid": res}, ensure_ascii=False, indent=1))
    print("calls", nv.calls)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
