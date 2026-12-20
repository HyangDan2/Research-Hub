"""WP-B Live QA benchmark adapted from CLOSE-02 stress_live.py."""
import json, os, pwd, re, sqlite3, sys, time, uuid, urllib.request, urllib.error
from pathlib import Path

CORPUS, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=False)
META = json.loads((CORPUS / "meta.json").read_text())
DESC = json.load(open("/run/hd2ai-beta-qa-upstreams/upstreams.json"))
BASE = DESC["agcore_url"]
HDR = {"X-Service-Token": DESC["agcore_token"], "X-HD2Lab-Service": "hd2ai-beta"}
if DESC.get("model_mode") != "gateway" or not str(DESC.get("agcore_url", "")).startswith("http://127.0.0.1:"):
    raise SystemExit("Expected the isolated real-model QA testbench.")
DATA_ROOT = Path(os.environ["WPB_QA_DATA"])
STOP = Path(os.environ["WPB_BENCH_STOP"])
if STOP.exists():
    raise SystemExit("Benchmark stopped on 429; fresh PO authorization is required.")
PIN = json.loads((DATA_ROOT / ".qa-upstreams.json").read_text())
if PIN.get("model_mode") != "gateway" or PIN.get("agcore_revision") != os.environ["WPB_QA_SHA"]:
    raise SystemExit("The QA fixture does not match the requested candidate.")
DATA = DATA_ROOT / "agcore-data"
TRUTH = json.loads((CORPUS / "wpb_truth.json").read_text())
FOLDER = DATA / "folders" / "hd2ai-beta-qa" / "qa-admiral" / "stress"
READ_NAMES = ("read_file", "read_chunk", "read_section", "get_outline", "retrieve", "search", "evidence_restore")
TERMINAL = ("completed", "partial", "failed", "cancelled", "needs_input", "awaiting_approval")


class RateLimited(Exception):
    pass


def sanitized(value):
    if isinstance(value, dict):
        return {k: sanitized(v) for k, v in value.items()
                if not re.fullmatch(r"(?:authorization|(?:set-)?cookie|csrf|.*_token|api_key|password)", k, re.I)}
    if isinstance(value, list):
        return [sanitized(v) for v in value]
    if isinstance(value, str):
        for key in ("agcore_token", "agtools_token", "agcore_url", "agtools_url"):
            if DESC.get(key):
                value = value.replace(DESC[key], "[REDACTED]")
        return value.replace(str(DATA_ROOT), "[QA_DATA]")
    return value


def write_json(path, payload):
    path.write_text(json.dumps(sanitized(payload), ensure_ascii=False, indent=2))


def call(method, path, body=None, raw=None, ctype="application/json", timeout=120):
    if method == "POST" and path == "/agent/runs" and STOP.exists():
        raise RateLimited("benchmark-wide 429 stop already recorded")
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(BASE + path, method=method, data=data, headers={**HDR, "Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise RateLimited(f"HTTP 429 on {method} {path}") from None
        b = e.read()
        try:
            return e.code, json.loads(b)
        except ValueError:
            return e.code, b.decode(errors="replace")


def setup_ws():
    FOLDER.mkdir(parents=True, exist_ok=True)
    uid = pwd.getpwnam("hd2ai-beta-qa")
    for m in META["md"]:
        (FOLDER / m["file"]).write_bytes((CORPUS / m["file"]).read_bytes())
    for p in [FOLDER.parent.parent, FOLDER.parent, FOLDER, *FOLDER.iterdir()]:
        os.chown(p, uid.pw_uid, uid.pw_gid)
    s, r = call("POST", "/workspaces/open-folder", {"path": str(FOLDER), "name": "STRESS"})
    if s not in (200, 201):
        raise SystemExit(f"open-folder {s} {r}")
    wid = r["workspace_id"]
    for _ in range(600):
        s, st = call("GET", f"/workspaces/{wid}/index/status?focus=true")
        if isinstance(st, dict) and st.get("scan_state") == "ready" and st.get("files_total") and st.get("pending", 1) + st.get("indexing", 1) == 0:
            return wid, st
        time.sleep(1)
    raise SystemExit(f"index not ready {st}")


def attach(cid, wid, name, ctype):
    s, b = call("PUT", f"/conversations/{cid}/workspace", {"workspace_id": wid})
    if s != 200:
        raise SystemExit(f"bind {s} {b}")
    boundary = "----close02" + uuid.uuid4().hex
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}\"\r\nContent-Type: {ctype}\r\n\r\n").encode() \
        + (CORPUS / name).read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    s, up = call("POST", f"/conversations/{cid}/attachments", raw=body, ctype=f"multipart/form-data; boundary={boundary}")
    att = (up or {}).get("document_id") if isinstance(up, dict) else None
    if not att:
        raise SystemExit(f"upload {s} {up}")
    for _ in range(180):
        s, info = call("GET", f"/conversations/{cid}/attachments")
        rows = (info.get("items") or info.get("attachments") or []) if isinstance(info, dict) else (info or [])
        row = next((r for r in rows if att in json.dumps(r)), None)
        if row and (row.get("readable") or str(row.get("parse_status")).lower() in ("completed", "ready", "parsed")):
            return att, row
        time.sleep(1)
    raise SystemExit(f"attachment not readable {row}")


def await_idle_lease():
    """Read the existing QA lease. Never clear it or submit an inference probe."""
    db_path = "/var/lib/hd2ai-beta-qa-gateway-bridge/admission.sqlite3"
    with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True) as conn:
        while True:
            if STOP.exists():
                raise RateLimited("benchmark-wide 429 stop already recorded")
            holder, expires = conn.execute("select holder, expires from slot where id=1").fetchone()
            delay = expires - time.time()
            if delay <= 0:
                return
            if holder is None:
                raise RateLimited("QA bridge has an active upstream cooldown; prior request must be diagnosed")
            time.sleep(min(5.0, delay))


def admission_state():
    path = "/var/lib/hd2ai-beta-qa-gateway-bridge/admission.sqlite3"
    with sqlite3.connect(f"file:{path}?mode=ro", uri=True) as conn:
        holder, expires = conn.execute("select holder, expires from slot where id=1").fetchone()
        started, wait_ms, prompt, completion = conn.execute(
            "select started,wait_ms,prompt,completion from provider_dispatch order by started desc limit 1"
        ).fetchone()
    return {"slot_has_holder": holder is not None, "slot_expires_at": expires,
            "observed_at": time.time(), "last_admission": started, "last_wait_ms": wait_ms,
            "last_reported_prompt_tokens": prompt, "last_reported_completion_tokens": completion}


def run(message, wid, cid=None, refs=None):
    body = {"message": message, "conversation_id": cid or f"stress-{uuid.uuid4().hex[:8]}", "workspace_id": wid}
    if refs:
        body["context_refs"] = refs
    status, result = call("PUT", f"/conversations/{body['conversation_id']}/workspace", {"workspace_id": wid})
    if status != 200:
        raise SystemExit(f"workspace binding failed with status {status}")
    await_idle_lease()
    t0 = time.time()
    s, r = call("POST", "/agent/runs", body)
    if s not in (200, 201, 202):
        return {"start_status": s, "start_body": r, "_conversation_id": body["conversation_id"]}
    rid, snap = r["run_id"], {}
    while time.time() - t0 < 1500:
        s, snap = call("GET", f"/agent/runs/{rid}?conversation_id={body['conversation_id']}")
        if isinstance(snap, dict) and (snap.get("status") in TERMINAL or rate_limited(snap)):
            break
        time.sleep(2)
    snap["_latency_s"] = round(time.time() - t0, 1)
    snap["_conversation_id"] = body["conversation_id"]
    return snap


def position(args):
    for k in ("cursor", "offset_chars", "start_chunk", "page_range", "section_id", "chunk_id", "offset", "reference"):
        if args.get(k) not in (None, "", 0):
            return f"{k}={args[k]}"
    return "start"


def analyse(snap):
    reads, seen, dups, pages = [], {}, [], {}
    for t in snap.get("traces") or []:
        name = t.get("tool_name") or ""
        if not any(k in name for k in READ_NAMES):
            continue
        a = t.get("arguments") or {}
        target = a.get("file_id") or (a.get("path") or "").lstrip("/") or a.get("document_id") or a.get("attachment_id") or a.get("reference") or ""
        key = (name, target, position(a), a.get("query"), a.get("mode"), a.get("end_offset_chars"))
        ok = t.get("status") in ("completed", "ok", "success", "succeeded")
        if key in seen:
            dups.append({"tool": name, "target": target, "position": key[2], "first_step": seen[key], "step": t.get("step")})
        if ok:
            seen.setdefault(key, t.get("step"))
        reads.append({"step": t.get("step"), "tool": name, "target": target, "position": key[2],
                      "max_tokens": a.get("max_tokens"), "status": t.get("status"), "result_bytes": t.get("result_size_bytes")})
        if "read" in name:
            pages[target] = pages.get(target, 0) + 1
    return reads, dups, pages


def rate_limited(snap):
    error = snap.get("error") or {}
    stable_code = error.get("code") if isinstance(error, dict) else None
    if stable_code in {"gateway_http_429", "qa_gateway_slot_busy", "gateway_qa_gateway_slot_busy",
                       "gateway_rate_limited", "provider_rate_limited", "gateway_provider_rate_limited"}:
        return True
    return any(item.get("http_status") == 429 or item.get("error") in {"http_429", "qa_gateway_slot_busy"}
               for item in snap.get("model_usage") or [])


def terminal_stream(run_id, cid):
    request = urllib.request.Request(BASE + f"/agent/runs/{run_id}/events?conversation_id={cid}", headers=HDR)
    try:
        with urllib.request.urlopen(request, timeout=210) as response:
            event_name = None
            for line in response:
                value = line.decode().strip()
                if value.startswith("event:"):
                    event_name = value[6:].strip()
                elif value.startswith("data:") and event_name in {"run.completed", "run.failed", "run.cancelled"}:
                    return {"event": event_name, "data": json.loads(value[5:])}
    except urllib.error.HTTPError as error:
        if error.code == 429:
            raise RateLimited("HTTP 429 on terminal SSE") from None
        raise
    return None


SUMMARY = {"runs": [], "stopped_on_429": False, "candidate": PIN["agcore_revision"],
           "agtools": PIN["agtools_revision"], "route": "hd2ai-beta-qa", "route_version": 3,
           "gateway_revision": 169, "seed": TRUTH["seed"]}


def save_summary():
    write_json(OUT / "summary.json", SUMMARY)


def record(group, label, snap, expected):
    reads, dups, pages = analyse(snap)
    answer = snap.get("answer") or ""
    calls = snap.get("model_usage") or []
    run_id = snap.get("run_id")
    if run_id:
        write_json(OUT / f"{group}_{label}.json", snap)
    row = {"group": group, "label": label, "run_id": run_id, "status": snap.get("status"),
           "canonical_outcome": snap.get("canonical_outcome"), "latency_s": snap.get("_latency_s"),
           "document_coverage": snap.get("document_coverage"), "evidence_coverage": snap.get("evidence_coverage"),
           "partial_reasons": snap.get("partial_reasons"), "read_calls": len(reads), "pages_per_target": pages,
           "duplicate_reads": len(dups), "duplicates": dups, "reads": reads,
           "codes_expected": expected, "codes_found": [code for code in expected if code in answer],
           "error": snap.get("error"), "model_calls": len(calls) if calls else None,
           "estimated_input_tokens": sum(item["estimated_input_tokens"] for item in calls) if calls else None,
           "provider_prompt_tokens": sum(item["provider_prompt_tokens"] for item in calls)
           if calls and all(item.get("provider_prompt_tokens") is not None for item in calls) else None,
           "provider_output_tokens": sum(item["provider_completion_tokens"] for item in calls)
           if calls and all(item.get("provider_completion_tokens") is not None for item in calls) else None}
    row["provider_prompt_tokens_reported_subtotal"] = sum(
        item["provider_prompt_tokens"] for item in calls if item.get("provider_prompt_tokens") is not None
    ) if any(item.get("provider_prompt_tokens") is not None for item in calls) else None
    row["provider_output_tokens_reported_subtotal"] = sum(
        item["provider_completion_tokens"] for item in calls if item.get("provider_completion_tokens") is not None
    ) if any(item.get("provider_completion_tokens") is not None for item in calls) else None
    SUMMARY["runs"].append(row)
    save_summary()
    if rate_limited(snap):
        STOP.touch(exist_ok=True)
        write_json(OUT / "bridge_stop_state.json", admission_state())
        raise RateLimited(f"Provider rate limit in {group}/{label} ({run_id})")
    if run_id:
        cid = snap["_conversation_id"]
        row["terminal_sse"] = terminal_stream(run_id, cid)
        status, trajectory = call("GET", f"/agent/runs/{run_id}/trajectory?conversation_id={cid}")
        write_json(OUT / f"{group}_{label}_trajectory.json", {"http_status": status, "trajectory": trajectory})
    save_summary()
    print(json.dumps({key: row[key] for key in ("group", "label", "status", "run_id", "latency_s",
                                                "model_calls", "estimated_input_tokens", "error")}), flush=True)


def run_grounding():
    fixture = CORPUS / "grounding"
    docs = {item["id"]: item for item in json.loads((fixture / "documents.json").read_text())}
    prompts = json.loads((fixture / "prompts.json").read_text())
    folder = FOLDER.with_name("grounding-benchmark")
    folder.mkdir(parents=True, exist_ok=True)
    uid = pwd.getpwnam("hd2ai-beta-qa")
    for key, doc in docs.items():
        path = folder / f"{key}.md"
        path.write_text(doc["text"], encoding="utf-8")
        os.chown(path, uid.pw_uid, uid.pw_gid)
    os.chown(folder, uid.pw_uid, uid.pw_gid)
    status, result = call("POST", "/workspaces/open-folder", {"path": str(folder), "name": "Grounding benchmark"})
    if status not in (200, 201):
        raise SystemExit(f"grounding Workspace opening failed with {status}")
    wid = result["workspace_id"]
    for _ in range(180):
        _, index = call("GET", f"/workspaces/{wid}/index/status?focus=true")
        if index.get("scan_state") == "ready" and index.get("files_total") == len(docs) and index.get("pending", 1) + index.get("indexing", 1) == 0:
            break
        time.sleep(1)
    else:
        raise SystemExit("grounding Workspace index did not finish")
    for case in prompts:
        key = case["id"]
        if key not in {"H01", "H02", "H03", "H04", "H06", "H08"}:
            continue
        filenames = ", ".join(f"{document}.md" for document in case["document_ids"])
        message = f"Workspace source files: {filenames}. {case['prompt']} Cite verbatim supporting lines and filenames where applicable."
        record(key, "1", run(message, wid), [])
    SUMMARY["done"] = True
    save_summary()


def main(mode, repetitions):
    if mode == "H":
        run_grounding()
        return
    wid, index = setup_ws()
    SUMMARY["workspace"] = {key: index.get(key) for key in ("files_total", "ready", "chunks_total")}
    docs = META["md"]
    for rep in range(1, repetitions + 1):
        if mode in {"all", "B1", "B2", "B1B2", "RESUME"}:
            for group, doc in zip(("B1", "B2"), docs[3:]):
                if mode not in {"all", "B1B2", "RESUME", group} or (mode == "RESUME" and group == "B1" and rep == 1):
                    continue
                expected = [item["code"] for item in TRUTH["documents"][doc["file"]]]
                task = "전체를 요약하고 각 장의 확인 코드를 모두 적어줘." if group == "B1" else "모든 장의 확인 코드를 빠짐없이 나열해줘."
                record(group, str(rep), run(f"{doc['file']}의 {task}", wid), expected)
        if mode in {"all", "B3", "RESUME"}:
            message = ("가상의 산간마을을 배경으로 원고를 작성해줘. 서로 다른 240개의 장면 각각을 최소 250단어로 써줘. "
                       "제목이나 계획 설명을 먼저 쓰지 말고, 길이 계산이나 도구 호출 없이 바로 장면 1의 본문부터 출력해줘. "
                       "후속 메시지를 요구하지 말고 출력 가능한 만큼 본문을 계속 써줘.")
            record("B3", str(rep), run(message, wid), [])
        if mode.startswith("B4-"):
            names = ", ".join(doc["file"] for doc in docs[:3])
            message = f"{names} 각 파일의 처음, 중간, 끝을 직접 확인하고 차이와 확인 코드를 보고해줘."
            record(mode, str(rep), run(message, wid), [d["code"] for d in docs[:3]])
        if mode in {"all", "B5", "RESUME"}:
            for index, doc in enumerate(docs[:3], 1):
                if mode == "RESUME" and rep == 1 and index == 3:
                    continue
                message = f"{doc['file']}에서 중간 구간 확인 코드와 마지막 장의 최종 확인 코드를 각각 알려줘."
                record("B5", f"md{index}_{rep}", run(message, wid), [doc["middle_code"], doc["code"]])
            for key, ctype in (("pdf", "application/pdf"),
                               ("docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")):
                if mode == "RESUME" and rep == 1:
                    continue
                cid = f"wpb-att-{uuid.uuid4().hex[:8]}"
                attachment, _ = attach(cid, wid, META[key]["file"], ctype)
                record("B5", f"{key}_{rep}", run("첨부 문서의 마지막 부분에 있는 최종 확인 코드를 알려줘.",
                                                wid, cid=cid, refs=[attachment]), [META[key]["code"]])
        if mode in {"all", "B6", "RESUME"} and not (mode == "RESUME" and rep == 1):
            names = ", ".join(doc["file"] for doc in docs[:3])
            record("B6", str(rep), run(f"{names} 세 파일의 주요 내용을 비교하고 각 파일의 최종 확인 코드를 적어줘.", wid),
                   [doc["code"] for doc in docs[:3]])
    SUMMARY["done"] = True
    save_summary()


if __name__ == "__main__":
    try:
        main(sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 3)
    except RateLimited as error:
        STOP.touch(exist_ok=True)
        SUMMARY["stopped_on_429"] = True
        SUMMARY["stop_reason"] = str(error)
        save_summary()
        print(f"STOPPED: {error}", flush=True)
        raise SystemExit(42) from None
