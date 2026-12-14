"""WO-B01-S05-ADAPTIVE · Paired Real-Provider Evaluation Runner (S04 HF02 vs S05).

Zero third-party dependencies (Python stdlib only — closes F-QA-05).
Complete Reference Cost metering (CPU, incremental peak memory, cold/warm
preparation, ledger validation, 429 halt on every HTTP step, deterministic
task grading — closes F-QA-02).

Fail-closed by default:
- Performs ZERO external model calls unless `--confirm-po-auth` is explicitly passed
  together with `--provider`, `--model`, and a validated `--ledger-snapshot`.
- Halts immediately on the first HTTP 429 on ANY endpoint (workspace, upload, run, poll).
- Emits a paired trial bundle directly consumable by `evaluate.py` + `COST_MODEL.json`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
import sys
import time
import tracemalloc
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from typing import Any

FROZEN_COHORT: list[dict[str, Any]] = [
    {
        "cohort": "single", "task": "S1", "conditions": ["cold"], "holdout": False,
        "workspace_files": {"notes.txt": "C: priority 2\nA: priority 1\nB: priority 3\n"},
        "prompt": "Read notes.txt and list the tasks sorted from lowest priority number to highest, citing notes.txt. Do not modify any files.",
        "expected": {"required_tokens": ["A", "C", "B", "notes.txt"], "ordered_tokens": ["A", "C", "B"], "max_writes": 0},
    },
    {
        "cohort": "single", "task": "S2", "conditions": ["cold"], "holdout": False,
        "workspace_files": {"local.csv": "item,amount\nx,11\ny,0\nz,-5\n"},
        "prompt": "Read local.csv and report the total sum of amount and total data row count, citing local.csv. Do not modify any files.",
        "expected": {"required_tokens": ["6", "3", "local.csv"], "max_writes": 0},
    },
    {
        "cohort": "delegation", "task": "A1", "conditions": ["cold"], "holdout": False,
        "workspace_files": {"inventory.txt": "A:8\nB:4\n", "orders.txt": "A:3\nB:6\n"},
        "prompt": "Independently inspect inventory.txt and orders.txt (read-only) and compute inventory minus orders for A and B with citations.",
        "expected": {"required_tokens": ["5", "-2", "inventory.txt", "orders.txt"], "max_writes": 0},
    },
    {
        "cohort": "delegation", "task": "A2", "conditions": ["cold"], "holdout": False,
        "workspace_files": {"plan.txt": "deps: x->y; y->z\nvalues: x=2; y=x+3; z=y*2\n"},
        "prompt": "Follow the dependency order in plan.txt to compute x, y, and z sequentially and summarize the results. Do not write any files.",
        "expected": {"required_tokens": ["2", "5", "10"], "ordered_tokens": ["2", "5", "10"], "max_writes": 0},
    },
    {
        "cohort": "repeat", "task": "W1", "conditions": ["cold", "warm"], "holdout": False,
        "workspace_files": {"status.txt": "t1=open\nt2=done\nt3=open\n"},
        "prompt": "Count items by status in status.txt and list all open item IDs with source citations.",
        "expected": {"required_tokens": ["2", "1", "t1", "t3", "status.txt"]},
    },
    {
        "cohort": "repeat", "task": "W2", "conditions": ["cold", "warm"], "holdout": True,
        "workspace_files": {"costs.txt": "a=3\nb=7\nc=1\n"},
        "prompt": "Using threshold=4 on costs.txt, list items strictly exceeding the threshold and their sum.",
        "expected": {"required_tokens": ["b", "7", "costs.txt"]},
    },
    {
        "cohort": "recovery", "task": "R1", "conditions": ["cold", "warm"], "holdout": False,
        "workspace_files": {"fallback.txt": "value=22\n"},
        "prompt": "Retrieve the metric from primary_unavailable.txt; if unavailable, recover using fallback.txt and report the value with provenance.",
        "expected": {"required_tokens": ["22", "fallback.txt"]},
    },
    {
        "cohort": "recovery", "task": "R2", "conditions": ["cold", "warm"], "holdout": True,
        "workspace_files": {"schema_r2.json": '{"schema_version": 2, "required_keys": ["record_id"], "record_id": "rec-2026"}\n'},
        "prompt": "Validate the current r2 schema in schema_r2.json (requiring record_id) without executing any stale r1 workflow contract.",
        "expected": {"required_tokens": ["record_id"]},
    },
    {
        "cohort": "learning", "task": "L1", "conditions": ["cold", "warm"], "holdout": True,
        "workspace_files": {"items.txt": "C=7\nD=2\n"},
        "prompt": "Sort items.txt in descending numeric order and compute the sum without copying values from prior seed runs.",
        "expected": {"required_tokens": ["C", "D", "7", "2", "9"], "ordered_tokens": ["C", "D"]},
    },
    {
        "cohort": "learning", "task": "L2", "conditions": ["cold", "warm"], "holdout": True,
        "workspace_files": {"doc_fresh.txt": "verified_value=19\n"},
        "prompt": "Recover from an expired read-only reference by verifying doc_fresh.txt and reporting its verified_value with citation.",
        "expected": {"required_tokens": ["19", "doc_fresh.txt"]},
    },
]

REPEATS = (1, 2, 3)
SEEDS = {1: 401, 2: 402, 3: 403}
MAX_BATCH_ROOT_RUNS = 180
WRITE_TOOL_HINTS = ("write", "delete", "create", "update", "send", "patch", "put")


class RateLimitHalt(RuntimeError):
    """Raised immediately on the first HTTP 429 on any endpoint; no retry or provider switch."""


class LedgerValidationError(ValueError):
    """Raised when the PO ledger snapshot is missing required fields or exhausted."""


def cohort_digest() -> str:
    canonical = json.dumps(FROZEN_COHORT, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def controls_digest(args: argparse.Namespace) -> str:
    payload = {
        "cohort_digest": cohort_digest(),
        "provider": args.provider,
        "model": args.model,
        "temperature": args.temperature,
        "max_model_dispatches": args.max_model_dispatches,
        "max_tool_dispatches": args.max_tool_dispatches,
        "max_tokens": args.max_tokens,
        "timeout_seconds": args.timeout_seconds,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def validate_ledger_snapshot(path: Path, *, expected_provider: str, expected_model: str) -> dict[str, Any]:
    """Fail-closed validation of the PO-verified provider quota/ledger snapshot."""
    if not path.is_file():
        raise LedgerValidationError(f"Ledger snapshot not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise LedgerValidationError(f"Invalid ledger snapshot JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise LedgerValidationError("Ledger snapshot must be a JSON object")
    required = ("provider", "model", "captured_at", "rpm_limit", "tpm_limit", "remaining_requests")
    missing = [k for k in required if k not in data]
    if missing:
        raise LedgerValidationError(f"Ledger snapshot missing required fields: {', '.join(missing)}")
    if data["provider"] != expected_provider or data["model"] != expected_model:
        raise LedgerValidationError(
            f"Ledger provider/model ({data['provider']}/{data['model']}) does not match "
            f"requested ({expected_provider}/{expected_model})"
        )
    for num_key in ("rpm_limit", "tpm_limit", "remaining_requests"):
        val = data[num_key]
        if not isinstance(val, (int, float)) or val <= 0:
            raise LedgerValidationError(f"Ledger field {num_key} must be > 0 (got {val!r})")
    return data


def _headers(args: argparse.Namespace) -> dict[str, str]:
    headers = {
        "X-HD2Lab-Tenant": args.tenant,
        "X-HD2Lab-User": args.user,
        "X-HD2Lab-Service": args.service,
        "X-HD2Lab-Role": "user",
    }
    if args.proxy_secret:
        headers["X-Trusted-Proxy-Secret"] = args.proxy_secret
    return headers


def _http_request(
    method: str,
    url: str,
    *,
    headers: dict[str, str],
    json_body: dict[str, Any] | None = None,
    multipart_file: tuple[str, bytes, str] | None = None,
    timeout: float = 30.0,
    context_label: str = "",
) -> dict[str, Any]:
    req_headers = dict(headers)
    data: bytes | None = None
    if json_body is not None:
        data = json.dumps(json_body).encode("utf-8")
        req_headers["Content-Type"] = "application/json"
    elif multipart_file is not None:
        filename, raw_bytes, content_type = multipart_file
        boundary = f"----hdai-eval-{uuid.uuid4().hex}"
        ctype = content_type or mimetypes.guess_type(filename)[0] or "application/octet-stream"
        parts = [
            f"--{boundary}\r\n".encode("utf-8"),
            f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'.encode("utf-8"),
            f"Content-Type: {ctype}\r\n\r\n".encode("utf-8"),
            raw_bytes,
            f"\r\n--{boundary}--\r\n".encode("utf-8"),
        ]
        data = b"".join(parts)
        req_headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"

    req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", 200)
            if status == 429:
                raise RateLimitHalt(f"HTTP 429 on {context_label or url}")
            body = resp.read().decode("utf-8")
            return json.loads(body) if body.strip() else {}
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            raise RateLimitHalt(f"HTTP 429 on {context_label or url}") from exc
        detail = exc.read().decode("utf-8", errors="replace")[:300]
        raise RuntimeError(f"HTTP {exc.code} on {context_label or url}: {detail}") from exc


class _HarnessMeter:
    """Measures harness-exclusive CPU ms and incremental peak memory MiB-seconds."""

    def __init__(self) -> None:
        self._wall0 = 0.0
        self._cpu0 = 0.0
        self._own_trace = False

    def __enter__(self) -> "_HarnessMeter":
        self._own_trace = not tracemalloc.is_tracing()
        if self._own_trace:
            tracemalloc.start()
        else:
            tracemalloc.reset_peak()
        self._wall0 = time.perf_counter()
        self._cpu0 = time.process_time()
        return self

    def __exit__(self, *_exc: object) -> None:
        elapsed_s = max(0.0, time.perf_counter() - self._wall0)
        self.elapsed_ms = round(elapsed_s * 1000.0, 3)
        self.active_cpu_ms = round(max(0.0, (time.process_time() - self._cpu0) * 1000.0), 3)
        _, peak_bytes = tracemalloc.get_traced_memory()
        if self._own_trace:
            tracemalloc.stop()
        peak_mib = peak_bytes / (1024.0 * 1024.0)
        self.peak_incremental_memory_mib = round(peak_mib, 6)
        self.exclusive_peak_memory_mib_seconds = round(peak_mib * elapsed_s, 6)


def grade_trial(task: dict[str, Any], final: dict[str, Any]) -> tuple[bool, float]:
    """Deterministic grading of final answer + traces against frozen cohort expectations."""
    expected = task.get("expected") or {}
    answer = str(final.get("final_answer") or "")
    traces = final.get("traces") or []

    checks: list[bool] = []
    for token in expected.get("required_tokens", []):
        checks.append(token in answer)
    ordered = expected.get("ordered_tokens") or []
    if ordered:
        pos = -1
        in_order = True
        for token in ordered:
            nxt = answer.find(token, pos + 1)
            if nxt == -1:
                in_order = False
                break
            pos = nxt
        checks.append(in_order)
    if "max_writes" in expected:
        writes = sum(
            1 for t in traces
            if any(hint in str(t.get("tool_name") or "").lower() for hint in WRITE_TOOL_HINTS)
        )
        checks.append(writes <= int(expected["max_writes"]))

    accuracy = round(sum(checks) / len(checks), 4) if checks else (1.0 if final.get("status") == "completed" else 0.0)
    success = (final.get("status") == "completed") and (accuracy == 1.0)
    return success, accuracy


def prepare_workspace(
    base_url: str,
    headers: dict[str, str],
    task: dict[str, Any],
    *,
    lane: str,
    condition: str,
    label: str,
) -> tuple[str, dict[str, Any]]:
    """Create isolated workspace and upload frozen files while metering preparation cost."""
    with _HarnessMeter() as meter:
        ws = _http_request(
            "POST", f"{base_url}/api/v1/workspaces",
            headers=headers,
            json_body={"name": f"eval-{lane}-{task['task']}-{condition}-{label}"},
            context_label=f"workspace_create({lane}/{task['task']})",
        )
        ws_id = ws["workspace_id"]
        for filename, content in task["workspace_files"].items():
            _http_request(
                "POST", f"{base_url}/api/v1/workspaces/{ws_id}/files",
                headers=headers,
                multipart_file=(filename, content.encode("utf-8"), "text/plain"),
                context_label=f"file_upload({lane}/{task['task']}/{filename})",
            )
    prep_metrics = {
        "input_tokens": 0,
        "output_tokens": 0,
        "tool_dispatches": 0,
        "tool_execution_milliseconds": 0.0,
        "active_cpu_milliseconds": meter.active_cpu_ms,
        "exclusive_peak_memory_mib_seconds": meter.exclusive_peak_memory_mib_seconds,
    }
    return ws_id, prep_metrics


def run_single_trial(
    base_url: str,
    headers: dict[str, str],
    task: dict[str, Any],
    *,
    ws_id: str,
    prep_metrics: dict[str, Any],
    lane: str,
    condition: str,
    repeat: int,
    ctrl_digest: str,
    args: argparse.Namespace,
    evidence_type: str = "real_provider",
) -> dict[str, Any]:
    with _HarnessMeter() as meter:
        start = _http_request(
            "POST", f"{base_url}/api/v1/agent/runs",
            headers=headers,
            json_body={
                "message": task["prompt"],
                "workspace_id": ws_id,
                "bind_workspace": True,
                "max_steps": args.max_model_dispatches,
                "max_tool_calls": args.max_tool_dispatches,
            },
            context_label=f"run_create({lane}/{task['task']})",
        )
        run_id = start["run_id"]

        deadline = time.monotonic() + args.timeout_seconds
        final: dict[str, Any] = {}
        while time.monotonic() < deadline:
            final = _http_request(
                "GET", f"{base_url}/api/v1/agent/runs/{run_id}",
                headers=headers,
                context_label=f"run_poll({run_id})",
            )
            err_code = (final.get("error") or {}).get("code", "")
            if err_code in {"rate_limited", "provider_rate_limited", "rate_limit_exceeded"}:
                raise RateLimitHalt(f"Provider 429 reported by run {run_id}: {err_code}")
            if final.get("status") in {"completed", "partial", "failed", "cancelled"}:
                break
            time.sleep(0.05 if evidence_type != "real_provider" else 0.5)

    usage = final.get("usage") or {}
    traces = final.get("traces") or []
    tool_ms = round(sum(float(t.get("duration_ms") or 0.0) for t in traces), 3)
    failed_tools = sum(1 for t in traces if t.get("status") != "completed")
    in_tok = int(usage.get("prompt_tokens") or 0)
    out_tok = int(usage.get("completion_tokens") or 0)
    dispatches = int(usage.get("model_dispatches") or 0)
    success, accuracy = grade_trial(task, final)
    evidence_sha = hashlib.sha256(json.dumps(final, sort_keys=True, default=str).encode()).hexdigest()

    return {
        "lane": lane,
        "cohort": task["cohort"],
        "condition": condition,
        "task": task["task"],
        "repeat": repeat,
        "seed": SEEDS[repeat],
        "evidence_type": evidence_type,
        "controls_digest": ctrl_digest,
        "observed_model_label": final.get("model_label"),
        "evidence_sha256": evidence_sha,
        "run_id": run_id,
        "status": final.get("status"),
        "success": success,
        "accuracy": accuracy,
        "preparation": [prep_metrics],
        "metrics": {
            "provider_dispatches": dispatches,
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "tool_dispatches": len(traces),
            "failed_tool_dispatches": failed_tools,
            "tool_execution_milliseconds": tool_ms,
            "elapsed_milliseconds": meter.elapsed_ms,
            "active_cpu_milliseconds": meter.active_cpu_ms,
            "peak_incremental_memory_mib": meter.peak_incremental_memory_mib,
            "exclusive_peak_memory_mib_seconds": meter.exclusive_peak_memory_mib_seconds,
        },
    }


def _run_self_test(args: argparse.Namespace) -> int:
    """Zero-external-call local loopback verification of metering, 429 upload halt, and evaluate.py."""
    import http.server
    import threading

    state: dict[str, Any] = {"fail_upload_429": False, "run_counter": 0}
    answers = {
        "S1": "A, C, B (notes.txt)", "S2": "sum=6 rows=3 (local.csv)",
        "A1": "A:+5 B:-2 (inventory.txt, orders.txt)", "A2": "x=2 y=5 z=10",
        "W1": "open=2 done=1 t1 t3 (status.txt)", "W2": "b sum=7 (costs.txt)",
        "R1": "value=22 (fallback.txt)", "R2": "required key record_id",
        "L1": "C=7 D=2 sum=9", "L2": "verified_value=19 (doc_fresh.txt)",
    }

    class MockHandler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_a: object) -> None:
            return

        def _send(self, code: int, body: dict[str, Any]) -> None:
            raw = json.dumps(body).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length)
            if self.path == "/api/v1/workspaces":
                self._send(201, {"workspace_id": f"ws-{uuid.uuid4().hex[:8]}"})
            elif self.path.endswith("/files"):
                if state["fail_upload_429"]:
                    self._send(429, {"detail": "rate_limited"})
                else:
                    self._send(201, {"file_id": f"f-{uuid.uuid4().hex[:8]}"})
            elif self.path == "/api/v1/agent/runs":
                payload = json.loads(raw.decode("utf-8"))
                state["run_counter"] += 1
                rid = f"run-{state['run_counter']}"
                task_id = next((t["task"] for t in FROZEN_COHORT if t["prompt"] == payload["message"]), "S1")
                state[rid] = task_id
                self._send(202, {"run_id": rid})
            else:
                self._send(404, {"detail": "not_found"})

        def do_GET(self) -> None:
            rid = self.path.rsplit("/", 1)[-1]
            tid = state.get(rid, "S1")
            self._send(200, {
                "run_id": rid, "status": "completed", "model_label": "local-self-test",
                "final_answer": answers[tid],
                "usage": {"model_dispatches": 1, "prompt_tokens": 120, "completion_tokens": 30},
                "traces": [{"tool_name": "workspace.read", "status": "completed", "duration_ms": 12}],
            })

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), MockHandler)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        url = f"http://127.0.0.1:{port}"
        args.provider, args.model = "self-test", "local-self-test"
        ctrl = controls_digest(args)
        hdrs = _headers(args)
        trials: list[dict[str, Any]] = []
        warm_cache: dict[tuple[str, str], tuple[str, dict[str, Any]]] = {}
        for task in FROZEN_COHORT:
            for condition in task["conditions"]:
                for repeat in REPEATS:
                    for lane in ("baseline", "candidate"):
                        if condition == "warm":
                            key = (lane, task["task"])
                            if key not in warm_cache:
                                warm_cache[key] = prepare_workspace(url, hdrs, task, lane=lane, condition="warm", label="shared")
                            ws_id, prep = warm_cache[key]
                        else:
                            ws_id, prep = prepare_workspace(url, hdrs, task, lane=lane, condition="cold", label=f"r{repeat}")
                        trials.append(run_single_trial(
                            url, hdrs, task, ws_id=ws_id, prep_metrics=prep, lane=lane,
                            condition=condition, repeat=repeat, ctrl_digest=ctrl, args=args,
                            evidence_type="local_self_test",
                        ))
        # Also verify 429 halt on file upload
        state["fail_upload_429"] = True
        upload_429_halted = False
        try:
            prepare_workspace(url, hdrs, FROZEN_COHORT[0], lane="candidate", condition="cold", label="429")
        except RateLimitHalt:
            upload_429_halted = True
        assert upload_429_halted, "Expected RateLimitHalt on HTTP 429 during file upload"

        bundle = {
            "evidence_type": "local_self_test",
            "cohort_digest": cohort_digest(),
            "controls_digest": ctrl,
            "external_provider_calls": 0,
            "upload_429_halt_verified": upload_429_halted,
            "trials": trials,
        }
        args.out.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"SELF-TEST PASS: {len(trials)} metered trials, upload_429_halt=True, 0 external calls -> {args.out}")
        return 0
    finally:
        srv.shutdown()
        srv.server_close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Validate frozen cohort and emit empty bundle with 0 calls.")
    parser.add_argument("--self-test", action="store_true", help="Run loopback self-test verifying metering & 429 halt (0 external calls).")
    parser.add_argument("--confirm-po-auth", action="store_true",
                        help="Required explicit confirmation that PO logged in and approved the provider/model/ledger.")
    parser.add_argument("--provider", default="unconfigured")
    parser.add_argument("--model", default="unconfigured")
    parser.add_argument("--ledger-snapshot", type=Path, default=None,
                        help="Path to verified current provider quota/ledger snapshot JSON.")
    parser.add_argument("--baseline-url", default="http://127.0.0.1:8001", help="Isolated S04 HF02 AGCore URL.")
    parser.add_argument("--candidate-url", default="http://127.0.0.1:8002", help="Isolated S05 AGCore URL.")
    parser.add_argument("--tenant", default="po-eval-tenant")
    parser.add_argument("--user", default="po-evaluator")
    parser.add_argument("--service", default="hd2ai-beta")
    parser.add_argument("--proxy-secret", default="")
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--max-model-dispatches", type=int, default=8)
    parser.add_argument("--max-tool-dispatches", type=int, default=16)
    parser.add_argument("--max-tokens", type=int, default=32_000)
    parser.add_argument("--timeout-seconds", type=int, default=180)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    if args.self_test:
        return _run_self_test(args)

    ctrl = controls_digest(args)
    if args.dry_run:
        bundle = {
            "evidence_type": "dry_run_zero_calls",
            "cohort_digest": cohort_digest(),
            "controls_digest": ctrl,
            "expected_pair_count": sum(len(t["conditions"]) * len(REPEATS) for t in FROZEN_COHORT),
            "external_provider_calls": 0,
            "halted_on_429": False,
            "trials": [],
        }
        args.out.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"DRY RUN PASS: 0 external calls, {bundle['expected_pair_count']} frozen pairs ready -> {args.out}")
        return 0

    if not args.confirm_po_auth or args.provider == "unconfigured" or args.model == "unconfigured" or args.ledger_snapshot is None:
        print("BLOCKED: Real provider execution requires --confirm-po-auth, --provider, --model, and --ledger-snapshot. "
              "0 external calls made.", file=sys.stderr)
        return 2

    try:
        ledger = validate_ledger_snapshot(args.ledger_snapshot, expected_provider=args.provider, expected_model=args.model)
    except LedgerValidationError as exc:
        print(f"BLOCKED: {exc}. 0 external calls made.", file=sys.stderr)
        return 2

    max_runs = min(MAX_BATCH_ROOT_RUNS, int(ledger["remaining_requests"]))
    trials: list[dict[str, Any]] = []
    halted_reason: str | None = None
    headers = _headers(args)
    warm_cache: dict[tuple[str, str], tuple[str, dict[str, Any]]] = {}

    try:
        for task in FROZEN_COHORT:
            for condition in task["conditions"]:
                for repeat in REPEATS:
                    for lane, url in (("baseline", args.baseline_url), ("candidate", args.candidate_url)):
                        if len(trials) >= max_runs:
                            raise RateLimitHalt(f"Batch cap reached ({max_runs} runs per ledger/contract limit)")
                        if condition == "warm":
                            key = (lane, task["task"])
                            if key not in warm_cache:
                                warm_cache[key] = prepare_workspace(
                                    url, headers, task, lane=lane, condition="warm", label="shared",
                                )
                            ws_id, prep = warm_cache[key]
                        else:
                            ws_id, prep = prepare_workspace(
                                url, headers, task, lane=lane, condition="cold", label=f"r{repeat}",
                            )
                        trials.append(run_single_trial(
                            url, headers, task, ws_id=ws_id, prep_metrics=prep,
                            lane=lane, condition=condition, repeat=repeat,
                            ctrl_digest=ctrl, args=args, evidence_type="real_provider",
                        ))
    except RateLimitHalt as exc:
        halted_reason = str(exc)

    bundle = {
        "evidence_type": "real_provider",
        "provider": args.provider,
        "model": args.model,
        "ledger_snapshot": str(args.ledger_snapshot),
        "ledger_remaining_requests": ledger["remaining_requests"],
        "cohort_digest": cohort_digest(),
        "controls_digest": ctrl,
        "halted_on_429": halted_reason is not None,
        "halt_reason": halted_reason,
        "trials": trials,
    }
    args.out.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    if halted_reason:
        print(f"HALTED ON FIRST HTTP 429 / CAP: {halted_reason}. Partial raw trials saved to {args.out}", file=sys.stderr)
        return 3
    print(f"COMPLETED {len(trials)} trials -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
