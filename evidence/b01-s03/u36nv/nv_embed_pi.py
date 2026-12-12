"""WO-B01-S03 U3.6 NVIDIA comparison, step 2: embed the bench texts with nvidia/nemotron-3.5-embed-8b.

Runs ON THE PI with the deployed shared-Gateway release as the working directory, and calls that
release's own embedding adapter (``embeddings.embed``) for the registered model ``custom/nv43ba082fdf81``.
That is the same code `/internal/{route}/embeddings` runs, minus the route grant, so:
  * the existing NVIDIA credential is reused in place (key_ref nvidia -> config.json); it never leaves
    the Pi and is never printed or written;
  * the shared Gateway's state, routes, profiles and process are not touched (read-only policy load).
Policy: free NVIDIA endpoint only, one request at a time with a gap, hard request cap, STOP on the
first HTTP 429 (no retry). Every request is written to the ledger.

    cd /opt/hd2lab-ai-gateway/current && sudo <runtime>/python nv_embed_pi.py <texts.jsonl> <out_dir> <max_requests>
"""
import array
import asyncio
import hashlib
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, ".")
import embeddings  # noqa: E402  (deployed release)
from engine import EngineError  # noqa: E402

STATE = Path("/home/pi/webserver/HD2chatbot/gateway/gateway.json")
CREDENTIAL = "/home/pi/webserver/HD2chatbot/config.json"
MODEL_REF = "custom/nv43ba082fdf81"
BATCH, GAP_S = 32, 2.0


class Stop(Exception):
    pass


def main(texts_path: Path, out: Path, max_requests: int):
    out.mkdir(parents=True, exist_ok=False)
    policy = json.loads(STATE.read_text())
    engines = policy["custom_engines"]
    engine = next(e for e in engines if e["id"] == MODEL_REF.split("/")[1])
    rows = [json.loads(l) for l in texts_path.read_text().splitlines() if l]
    probe_text = next(r["text"] for r in rows if r["role"] == "query")
    ledger = open(out / "calls.jsonl", "w")
    state = {"requests": 0, "http429": False}
    vecs: dict[tuple[str, str], list[float]] = {}
    meta = {"model_ref": MODEL_REF, "engine": {k: engine[k] for k in ("id", "name", "base_url", "model", "key_ref")},
            "batch": BATCH, "gap_s": GAP_S, "max_requests": max_requests, "release": str(Path(".").resolve())}

    def log(**k):
        ledger.write(json.dumps({"ts": round(time.time(), 3), **k}, ensure_ascii=False) + "\n")
        ledger.flush()

    async def call(texts, input_type, purpose):
        if state["requests"] >= max_requests:
            raise Stop(f"request cap {max_requests} reached")
        state["requests"] += 1
        seq = state["requests"]
        log(event="send", seq=seq, boundary="external", target="nvidia integrate.api.nvidia.com/v1/embeddings",
            purpose=purpose, n_inputs=len(texts), input_type=input_type)
        t = time.perf_counter()
        try:
            res = await embeddings.embed(texts, model_ref=MODEL_REF, credential_path=CREDENTIAL, custom_engines=engines,
                                         dynamic_keys=None, timeout=120.0, input_type=input_type)
            ms = round((time.perf_counter() - t) * 1000, 1)
            log(event="result", seq=seq, status=200, latency_ms=ms)
            return res, ms
        except EngineError as exc:
            ms = round((time.perf_counter() - t) * 1000, 1)
            status = getattr(exc, "provider_status", None)
            payload = json.dumps(getattr(exc, "provider_payload", None), ensure_ascii=False)[:300]
            log(event="result", seq=seq, status=status, latency_ms=ms, code=getattr(exc, "code", str(exc)), detail=payload)
            if status == 429:
                state["http429"] = True
                raise Stop("HTTP 429: stop, no retry")
            raise

    async def run():
        lat = {"passage": [], "query": []}
        for role in ("passage", "query"):
            todo = [r["text"] for r in rows if r["role"] == role]
            if role == "passage":
                todo.append(probe_text)          # asymmetry probe: the first query also as a passage (no extra call)
            for s in range(0, len(todo), BATCH):
                part = todo[s:s + BATCH]
                res, ms = await call(part, role, f"nv_snapshot_{role}")
                data = res.get("embeddings") or []        # adapter output: vectors in request order
                assert len(data) == len(part), (len(data), len(part))
                for text, vec in zip(part, data):
                    vecs[(role, hashlib.sha256(text.encode()).hexdigest())] = vec
                meta.setdefault("usage", []).append(res.get("usage"))
                lat[role].append(ms)
                meta.setdefault("response_model", res.get("model"))
                meta.setdefault("response_keys", sorted(k for k in res.keys() if k != "data"))
                await asyncio.sleep(GAP_S)
        meta["latency_ms"] = lat
        # revision evidence: one catalog lookup for this model (counted; the response is stored, no headers)
        import httpx
        target = embeddings._endpoint_for(MODEL_REF, credential_path=CREDENTIAL, custom_engines=engines, dynamic_keys=None)
        if state["requests"] >= max_requests:
            raise Stop(f"request cap {max_requests} reached")
        state["requests"] += 1
        url = target["url"].rsplit("/embeddings", 1)[0] + "/models/" + engine["model"]
        log(event="send", seq=state["requests"], boundary="external", target="nvidia GET /v1/models/{model}", purpose="nv_revision_metadata", n_inputs=0)
        async with httpx.AsyncClient(timeout=30, trust_env=False, follow_redirects=False) as c:
            r = await c.get(url, headers={"authorization": target["headers"]["authorization"]})
        log(event="result", seq=state["requests"], status=r.status_code)
        meta["model_metadata"] = {"status": r.status_code, "body": r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text[:300]}
        if r.status_code == 429:
            state["http429"] = True
            raise Stop("HTTP 429: stop, no retry")

    try:
        asyncio.run(run())
        meta["complete"] = True
    except Stop as exc:
        meta["complete"], meta["stopped"] = False, str(exc)
    meta["requests"], meta["http429"] = state["requests"], state["http429"]
    dims = sorted({len(v) for v in vecs.values()})
    norms = [math.sqrt(sum(x * x for x in v)) for v in vecs.values()]
    meta["dimensions"] = dims
    meta["norm_min_max"] = [round(min(norms), 6), round(max(norms), 6)] if norms else None
    qsha = hashlib.sha256(probe_text.encode()).hexdigest()
    if ("query", qsha) in vecs and ("passage", qsha) in vecs:
        a, b = vecs[("query", qsha)], vecs[("passage", qsha)]
        meta["asymmetry_probe_cosine_query_vs_passage_same_text"] = round(
            sum(x * y for x, y in zip(a, b)) / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))), 6)
    order = [(r["role"], r["text_sha256"]) for r in rows if (r["role"], r["text_sha256"]) in vecs]
    buf = array.array("f")
    with open(out / "index.jsonl", "w") as fh:
        for i, key in enumerate(order):
            buf.extend(vecs[key])
            fh.write(json.dumps({"i": i, "role": key[0], "text_sha256": key[1]}) + "\n")
    (out / "vectors.f32").write_bytes(buf.tobytes())
    meta["rows_written"] = len(order)
    (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(json.dumps({k: meta[k] for k in ("complete", "requests", "http429", "dimensions", "norm_min_max", "rows_written")
                      if k in meta} | {"stopped": meta.get("stopped"),
                                        "asym": meta.get("asymmetry_probe_cosine_query_vs_passage_same_text")}))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]))
