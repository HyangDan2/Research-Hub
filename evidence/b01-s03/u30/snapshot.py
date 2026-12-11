"""U3.0-C Embedding Snapshot Lock (WO-B01-S03 REV.01). Test-bench only; never a product response cache.

A snapshot is an immutable directory ``<root>/<version>/``:
  vectors.f32      float32 rows, concatenated in index order
  index.jsonl      one row per vector: {"i", "role", "text_sha256", "chars"}
  manifest.json    configuration, provider/route/model identity, counts, call usage, SHA256 of both files
Once ``manifest.json`` exists the directory is LOCKED: no row may be added or changed. A change of model,
configuration or text set needs a new version directory; the old one is never overwritten.

``SnapshotEmbedder`` implements AGCore's EmbeddingProvider protocol for the bench. In BUILD mode a miss
is fetched through the isolated DTA route (every send in the U3.0 call ledger); in LOCKED mode a miss
raises — so a re-evaluation on the same snapshot makes zero provider calls by construction.
"""
from __future__ import annotations

import array
import hashlib
import json
import time
from pathlib import Path

import httpx


def tsha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def fsha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


class SnapshotMiss(RuntimeError):
    pass


class Snapshot:
    def __init__(self, root: Path, version: str, config: dict):
        self.dir = Path(root) / version
        self.config = config
        self.rows: dict[tuple[str, str], list[float]] = {}
        self.order: list[tuple[str, str, int]] = []
        self.locked = (self.dir / "manifest.json").exists()
        if self.locked:
            man = json.loads((self.dir / "manifest.json").read_text())
            if man["config"] != config:
                raise SystemExit(f"snapshot {self.dir} was built with another configuration; use a new version")
            for name in ("vectors.f32", "index.jsonl"):
                if fsha(self.dir / name) != man["files"][name]:
                    raise SystemExit(f"snapshot {self.dir}/{name} does not match its manifest SHA256")
            dim = config["dimension"]
            data = array.array("f")
            data.frombytes((self.dir / "vectors.f32").read_bytes())
            for line in (self.dir / "index.jsonl").read_text().splitlines():
                r = json.loads(line)
                self.rows[(r["role"], r["text_sha256"])] = list(data[r["i"] * dim:(r["i"] + 1) * dim])
            self.manifest = man

    def get(self, role, text):
        return self.rows.get((role, tsha(text)))

    def put(self, role, text, vec):
        assert not self.locked
        key = (role, tsha(text))
        if key not in self.rows:
            self.rows[key] = vec
            self.order.append((role, key[1], len(text)))

    def write(self, extra: dict):
        assert not self.locked
        self.dir.mkdir(parents=True, exist_ok=False)
        dim = self.config["dimension"]
        vec = array.array("f")
        with open(self.dir / "index.jsonl", "w") as fh:
            for i, (role, sha, chars) in enumerate(self.order):
                v = self.rows[(role, sha)]
                assert len(v) == dim
                vec.extend(v)
                fh.write(json.dumps({"i": i, "role": role, "text_sha256": sha, "chars": chars}) + "\n")
        (self.dir / "vectors.f32").write_bytes(vec.tobytes())
        man = {"schema": "b01-s03-embedding-snapshot/v1", "config": self.config, "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
               "rows": len(self.order), "by_role": {r: sum(1 for o in self.order if o[0] == r) for r in ("passage", "query")},
               "files": {n: fsha(self.dir / n) for n in ("vectors.f32", "index.jsonl")}, **extra}
        payload = json.dumps(man, ensure_ascii=False, indent=1, sort_keys=True)
        (self.dir / "manifest.json").write_text(payload + "\n")
        (self.dir / "SNAPSHOT.sha256").write_text(hashlib.sha256(payload.encode()).hexdigest() + "  manifest.json\n")
        self.locked = True
        return man


class SnapshotEmbedder:
    """AGCore EmbeddingProvider for the bench: vectors come only from the snapshot (or, in BUILD mode, DTA)."""

    semantic = True
    available = True

    def __init__(self, snap: Snapshot, *, dta=None, ledger=None, query_template: str = "", batch: int = 8):
        self.snap, self.dta, self.ledger, self.batch = snap, dta, ledger, batch
        cfg = snap.config
        self.model_id, self.dimension = cfg["model_id"], cfg["dimension"]
        self.index_key = f"{self.model_id}:{self.dimension}"   # AGCore's current key format (unchanged)
        self.query_template = query_template
        self.calls = 0
        self.provider_latency_ms: list[float] = []
        self.client = httpx.Client(timeout=900, trust_env=False) if dta else None

    def _fetch(self, role, texts):
        if self.snap.locked or not self.dta:
            raise SnapshotMiss(f"{len(texts)} {role} text(s) not in locked snapshot")
        if self.dta == "FAKE":   # pipeline dry run only: deterministic pseudo-vectors, no network, never written to RH
            import random
            for text in texts:
                rng = random.Random(text)
                v = [rng.gauss(0, 1) for _ in range(self.dimension)]
                n = sum(x * x for x in v) ** 0.5
                self.snap.put(role, text, [x / n for x in v])
            self.calls += 1
            return
        for s in range(0, len(texts), self.batch):
            part = texts[s:s + self.batch]
            done = self.ledger.send(boundary="lan", target="dta:18867/internal/provider-adapter/embeddings -> nano",
                                    purpose=f"snapshot_{role}", n_inputs=len(part))
            t = time.perf_counter()
            r = self.client.post(self.dta.base + "/internal/provider-adapter/embeddings", json={"input": part},
                                 headers=self.dta.headers)
            ms = round((time.perf_counter() - t) * 1000, 1)
            done(r.status_code, ms)
            self.calls += 1
            self.provider_latency_ms.append(ms)
            if r.status_code != 200:
                raise RuntimeError(f"DTA embedding failed {r.status_code}: {r.text[:300]}")
            body = r.json()
            assert body["dimension"] == self.dimension and body["model"] == self.model_id
            self.last_identity = body.get("embedding_identity")
            for text, row in zip(part, body["data"]):
                self.snap.put(role, text, row["embedding"])

    def embed_documents(self, texts):
        texts = list(texts)
        missing = list(dict.fromkeys(t for t in texts if self.snap.get("passage", t) is None))
        if missing:
            self._fetch("passage", missing)
        return [self.snap.get("passage", t) for t in texts]

    def query_text(self, text):
        return self.query_template.replace("{query}", text) if self.query_template else text

    def prefetch_queries(self, texts):
        missing = list(dict.fromkeys(self.query_text(t) for t in texts if self.snap.get("query", self.query_text(t)) is None))
        if missing:
            self._fetch("query", missing)

    def embed_query(self, text):
        q = self.query_text(text)
        v = self.snap.get("query", q)
        if v is None:
            self._fetch("query", [q])
            v = self.snap.get("query", q)
        return v
