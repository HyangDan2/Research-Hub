"""WO-B01-S03 U3.6 NVIDIA comparison, step 1: collect the exact texts the bench embeds (0 calls).

Runs the U3.0 indexing pipeline on the final AGCore head for all four buckets with a collecting
embedder, so the NVIDIA snapshot holds exactly the passages AGCore produces (same chunker, same
corpus v1) plus every bench query, raw (no text template: this model takes input_type).

    python nv_collect.py <corpus_root> <out_texts.jsonl>
"""
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "u30"))
import retrieval_eval as RE  # noqa: E402
from snapshot import Snapshot, SnapshotEmbedder, tsha  # noqa: E402


class Collect(SnapshotEmbedder):
    def __init__(self):
        snap = Snapshot(Path(tempfile.mkdtemp()), "collect", {"model_id": "collect", "dimension": 8})
        super().__init__(snap, dta="FAKE")
        self.seen = []

    def _fetch(self, role, texts):
        self.seen += [(role, t) for t in texts]
        super()._fetch(role, texts)


def main(root: Path, out: Path):
    man = json.loads((root / "gold/manifest.json").read_text())
    questions = [json.loads(l) for l in (root / "gold/questions.jsonl").read_text().splitlines() if l]
    col = Collect()
    for bucket in ("SMALL", "MEDIUM", "LARGE_SINGLE", "MULTI_FILE"):
        files = [f for f in man["files"] if f["bucket"] == bucket and "revision" not in f]
        qs = [q for q in questions if q["bucket"] == bucket and not q["agent_only"]]
        with tempfile.TemporaryDirectory() as t:
            env = RE.make_env(Path(t), col)
            RE.index_bucket(env, bucket, files, root)
            col.prefetch_queries([q["query"] for q in qs])
    rows, seen = [], set()
    for role, text in col.seen:
        if (role, text) not in seen:
            seen.add((role, text))
            rows.append({"role": role, "text_sha256": tsha(text), "chars": len(text), "text": text})
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    print({r: sum(1 for x in rows if x["role"] == r) for r in ("passage", "query")}, "max_chars", max(r["chars"] for r in rows))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
