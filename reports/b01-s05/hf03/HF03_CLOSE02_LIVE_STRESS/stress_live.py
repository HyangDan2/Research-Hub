"""CLOSE-02 live stress run on the pi QA testbench (route hd2ai-beta-qa, product defaults). Inside the unit's netns as root:
  nsenter -t <MainPID> -n python3 stress_live.py <corpus_dir> <out_dir>
L1 long Markdown (60k/150k/300k chars) summary + last-section code, L2 PDF/DOCX attachments, L3 three long files in one run
(context compaction), L4 two turns on one long file. Stops at the first sign of HTTP 429. Self-verification, not independent QA."""
import json, os, pwd, re, sys, time, uuid, urllib.request, urllib.error
from pathlib import Path

CORPUS, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
META = json.loads((CORPUS / "meta.json").read_text())
DESC = json.load(open("/run/hd2ai-beta-qa-upstreams/upstreams.json"))
BASE = DESC["agcore_url"]
HDR = {"X-Service-Token": DESC["agcore_token"], "X-HD2Lab-Service": "hd2ai-beta"}
DATA = Path(os.environ.get("CLOSE02_DATA", "/var/lib/hd2ai-beta-qa/upstreams-close02-r1c")) / "agcore-data"
FOLDER = DATA / "folders" / "hd2ai-beta-qa" / "qa-admiral" / "stress"
READ_NAMES = ("read_file", "read_chunk", "read_section", "get_outline", "retrieve", "search", "evidence_restore")
TERMINAL = ("completed", "partial", "failed", "cancelled", "needs_input", "awaiting_approval")


def call(method, path, body=None, raw=None, ctype="application/json", timeout=120):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(BASE + path, method=method, data=data, headers={**HDR, "Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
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


def run(message, wid, cid=None, refs=None):
    body = {"message": message, "conversation_id": cid or f"stress-{uuid.uuid4().hex[:8]}", "workspace_id": wid}
    if refs:
        body["context_refs"] = refs
    t0 = time.time()
    s, r = call("POST", "/agent/runs", body)
    if s not in (200, 201, 202):
        return {"start_status": s, "start_body": r, "_conversation_id": body["conversation_id"]}
    rid, snap = r["run_id"], {}
    while time.time() - t0 < 1500:
        s, snap = call("GET", f"/agent/runs/{rid}?conversation_id={body['conversation_id']}")
        if isinstance(snap, dict) and snap.get("status") in TERMINAL:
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
        key = (name, target, position(a), a.get("query"))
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
    text = json.dumps({k: snap.get(k) for k in ("status", "error", "termination_reason", "partial_reasons", "start_body", "answer")},
                      ensure_ascii=False, default=str).lower()
    return "429" in text or "rate_limit" in text or "rate limited" in text or "too many requests" in text


SUMMARY = {"runs": [], "stopped_on_429": False}


def record(group, label, snap, codes):
    reads, dups, pages = analyse(snap)
    ans = snap.get("answer") or ""
    row = {"group": group, "label": label, "status": snap.get("status") or snap.get("start_status"), "latency_s": snap.get("_latency_s"),
           "termination": snap.get("termination_reason"), "partial_reasons": snap.get("partial_reasons"),
           "read_calls": len(reads), "pages_per_target": pages, "duplicate_reads": len(dups), "duplicates": dups,
           "codes_expected": codes, "codes_found": [c for c in codes if c in ans], "usage": snap.get("usage"),
           "reads": reads, "answer_head": ans[:400], "error": snap.get("error")}
    SUMMARY["runs"].append(row)
    (OUT / f"{group}_{label}.json").write_text(json.dumps(snap, ensure_ascii=False, indent=1, default=str))
    print(json.dumps({k: row[k] for k in ("group", "label", "status", "latency_s", "read_calls", "pages_per_target",
                                          "duplicate_reads", "codes_found")}, ensure_ascii=False), flush=True)
    (OUT / "summary.json").write_text(json.dumps(SUMMARY, ensure_ascii=False, indent=1, default=str))
    if (snap.get("error") or {}).get("code") == "run_timeout":
        time.sleep(120)  # let the abandoned upstream call release the single QA bridge slot before the next run
    if rate_limited(snap):
        SUMMARY["stopped_on_429"] = True
        (OUT / "summary.json").write_text(json.dumps(SUMMARY, ensure_ascii=False, indent=1, default=str))
        print("STOPPED: rate limited", flush=True)
        raise SystemExit(0)


def main():
    wid, st = setup_ws()
    SUMMARY["workspace"] = {"id": wid, **{k: st.get(k) for k in ("files_total", "ready", "chunks_total")}}
    md = {m["file"]: m for m in META["md"]}
    # L1 long single documents
    for rep in (1, 2):
        for f, m in md.items():
            snap = run(f"{f} 전체를 요약하고, 마지막 장에 있는 최종 확인 코드를 알려줘", wid)
            record("L1", f"{f}_rep{rep}", snap, [m["code"]])
    # L2 attachments
    for rep in (1, 2):
        for key, ctype in (("pdf", "application/pdf"),
                           ("docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")):
            cid = f"stress-att-{uuid.uuid4().hex[:6]}"
            att, row = attach(cid, wid, META[key]["file"], ctype)
            snap = run("첨부한 문서를 요약하고, 마지막 부분에 있는 최종 확인 코드를 알려줘", wid, cid=cid, refs=[att])
            record("L2", f"{key}_rep{rep}", snap, [META[key]["code"]])
    # L3 three long documents in one run (context pressure / compaction)
    for rep in (1, 2):
        snap = run("규정집_60k.md, 규정집_150k.md, 규정집_300k.md 세 파일을 모두 끝까지 읽고, 각 파일의 최종 확인 코드를 알려줘", wid)
        record("L3", f"three_files_rep{rep}", snap, [m["code"] for m in md.values()])
    # L4 two turns on one long document
    cid = f"stress-l4-{uuid.uuid4().hex[:6]}"
    first = run("규정집_150k.md를 요약해줘", wid, cid=cid)
    record("L4", "turn1", first, [])
    second = run("규정집_150k.md에서 512장의 한도와 승인권자를 알려줘", wid, cid=cid)
    record("L4", "turn2", second, ["144만원", "대표"])
    SUMMARY["done"] = True
    (OUT / "summary.json").write_text(json.dumps(SUMMARY, ensure_ascii=False, indent=1, default=str))
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
