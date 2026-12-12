"""WO-B01-S03 U3.6 NVIDIA comparison, step 3: lock the NVIDIA vectors as their own immutable snapshot.

Separate from the Nano snapshot v1 (other model, dimension, role encoding => other configuration and
other version directory). The snapshot format and lock rules are the U3.0 ones (snapshot.py).

    python nv_lock_snapshot.py <texts.jsonl> <pi_out_dir> <snapshot_root>
"""
import array
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "u30"))
from snapshot import Snapshot, tsha  # noqa: E402

VERSION = "nv8b-v1"
CONFIG = {
    "boundary": "external (NVIDIA free endpoint), called from the Pi with the shared Gateway's deployed adapter",
    "chunking": "AGCore r2w-chunker-v1, target 768 / max 1024 / overlap 96 (AGCore token estimate units)",
    "corpus": "U3.0 corpus v1 (same passages as snapshot v1, verified by text SHA-256)",
    "dimension": 4096,
    "distance_metric": "cosine",
    "model_id": "nvidia/nemotron-3.5-embed-8b",
    "model_ref": "custom/nv43ba082fdf81 (shared Gateway registry, key_ref nvidia)",
    "model_revision": "REVISION_UNKNOWN (GET /v1/models/{id} exposes no revision)",
    "normalization": "l2 (measured: norms 0.99996..1.00002)",
    "passage_prefix": None,
    "provider": "Gateway 70eb0c3 embeddings.embed (deployed release b01-70eb0c3), not the HTTP route (no profile granted)",
    "query_templates": {"raw": None},
    "request": {"batch": 32, "input_type": {"passage": "passage", "query": "query"}, "gap_s": 2.0},
}


def main(texts: Path, pi_out: Path, root: Path):
    text_of = {(r["role"], r["text_sha256"]): r["text"] for r in map(json.loads, texts.read_text().splitlines())}
    meta = json.loads((pi_out / "meta.json").read_text())
    assert meta["complete"] and not meta["http429"] and meta["dimensions"] == [CONFIG["dimension"]]
    dim = CONFIG["dimension"]
    data = array.array("f")
    data.frombytes((pi_out / "vectors.f32").read_bytes())
    snap = Snapshot(root, VERSION, CONFIG)
    assert not snap.locked
    for line in (pi_out / "index.jsonl").read_text().splitlines():
        r = json.loads(line)
        snap.put(r["role"], text_of[(r["role"], r["text_sha256"])], list(data[r["i"] * dim:(r["i"] + 1) * dim]))
    lat = meta["latency_ms"]
    man = snap.write({
        "provider_calls": meta["requests"], "http429": meta["http429"],
        "provider_latency_ms": {r: {"n": len(v), "p50": statistics.median(v), "max": max(v), "total_s": round(sum(v) / 1000, 1)}
                                for r, v in lat.items()},
        "usage_prompt_tokens": sum((u or {}).get("prompt_tokens", 0) for u in meta.get("usage", [])),
        "model_metadata": meta.get("model_metadata"),
        "asymmetry_probe_cosine_query_vs_passage_same_text": meta.get("asymmetry_probe_cosine_query_vs_passage_same_text"),
    })
    print(VERSION, man["rows"], man["by_role"], man["files"])


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
