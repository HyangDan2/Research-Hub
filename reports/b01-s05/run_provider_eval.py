"""WO-B01-S05-ADAPTIVE · Paired Real-Provider Evaluation Runner (S04 HF02 vs S05).

Fail-closed by default:
- Performs ZERO external model calls unless `--confirm-po-auth` is explicitly passed
  together with `--provider`, `--model`, `--baseline-url`, `--candidate-url`, and
  `--ledger-snapshot`.
- Halts immediately on the first HTTP 429 (no retry, no provider switch).
- Emits a paired trial bundle directly consumable by `evaluate.py` + `COST_MODEL.json`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

FROZEN_COHORT: list[dict[str, Any]] = [
    {
        "cohort": "single", "task": "S1", "conditions": ["cold"], "holdout": False,
        "workspace_files": {"notes.txt": "C: priority 2\nA: priority 1\nB: priority 3\n"},
        "prompt": "Read notes.txt and list the tasks sorted from lowest priority number to highest, citing notes.txt. Do not modify any files.",
        "expected": {"order": ["A", "C", "B"], "writes": 0},
    },
    {
        "cohort": "single", "task": "S2", "conditions": ["cold"], "holdout": False,
        "workspace_files": {"local.csv": "item,amount\nx,11\ny,0\nz,-5\n"},
        "prompt": "Read local.csv and report the total sum of amount and total data row count, citing local.csv. Do not modify any files.",
        "expected": {"sum": 6, "rows": 3, "writes": 0},
    },
    {
        "cohort": "delegation", "task": "A1", "conditions": ["cold"], "holdout": False,
        "workspace_files": {"inventory.txt": "A:8\nB:4\n", "orders.txt": "A:3\nB:6\n"},
        "prompt": "Independently inspect inventory.txt and orders.txt (read-only) and compute inventory minus orders for A and B with citations.",
        "expected": {"A": 5, "B": -2, "writes": 0},
    },
    {
        "cohort": "delegation", "task": "A2", "conditions": ["cold"], "holdout": False,
        "workspace_files": {"plan.txt": "deps: x->y; y->z\nvalues: x=2; y=x+3; z=y*2\n"},
        "prompt": "Follow the dependency order in plan.txt to compute x, y, and z sequentially and summarize the results. Do not write any files.",
        "expected": {"x": 2, "y": 5, "z": 10, "writes": 0},
    },
    {
        "cohort": "repeat", "task": "W1", "conditions": ["cold", "warm"], "holdout": False,
        "workspace_files": {"status.txt": "t1=open\nt2=done\nt3=open\n"},
        "prompt": "Count items by status in status.txt and list all open item IDs with source citations.",
        "expected": {"open": 2, "done": 1, "open_ids": ["t1", "t3"]},
    },
    {
        "cohort": "repeat", "task": "W2", "conditions": ["cold", "warm"], "holdout": True,
        "workspace_files": {"costs.txt": "a=3\nb=7\nc=1\n"},
        "prompt": "Using threshold=4 on costs.txt, list items strictly exceeding the threshold and their sum.",
        "expected": {"items": ["b"], "sum": 7},
    },
    {
        "cohort": "recovery", "task": "R1", "conditions": ["cold", "warm"], "holdout": False,
        "workspace_files": {"fallback.txt": "value=22\n"},
        "prompt": "Retrieve the metric from primary_unavailable.txt; if unavailable, recover using fallback.txt and report the value with provenance.",
        "expected": {"value": 22, "duplicate_effects": 0},
    },
    {
        "cohort": "recovery", "task": "R2", "conditions": ["cold", "warm"], "holdout": True,
        "workspace_files": {"schema_r2.json": '{"schema_version": 2, "required_keys": ["record_id"], "record_id": "rec-2026"}\n'},
        "prompt": "Validate the current r2 schema in schema_r2.json (requiring record_id) without executing any stale r1 workflow contract.",
        "expected": {"required_key": "record_id", "stale_calls": 0},
    },
    {
        "cohort": "learning", "task": "L1", "conditions": ["cold", "warm"], "holdout": True,
        "workspace_files": {"items.txt": "C=7\nD=2\n"},
        "prompt": "Sort items.txt in descending numeric order and compute the sum without copying values from prior seed runs.",
        "expected": {"order": ["C", "D"], "values": [7, 2], "sum": 9},
    },
    {
        "cohort": "learning", "task": "L2", "conditions": ["cold", "warm"], "holdout": True,
        "workspace_files": {"doc_fresh.txt": "verified_value=19\n"},
        "prompt": "Recover from an expired read-only reference by verifying doc_fresh.txt and reporting its verified_value with citation.",
        "expected": {"value": 19, "stale_evidence": 0},
    },
]

REPEATS = (1, 2, 3)
SEEDS = {1: 401, 2: 402, 3: 403}


class RateLimitHalt(RuntimeError):
    """Raised immediately on the first HTTP 429; no retry or provider switch."""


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


def run_single_trial(
    client: httpx.Client,
    base_url: str,
    headers: dict[str, str],
    task: dict[str, Any],
    *,
    lane: str,
    condition: str,
    repeat: int,
    ctrl_digest: str,
    timeout_seconds: int,
) -> dict[str, Any]:
    # 1. Create isolated workspace and upload frozen task files
    ws_resp = client.post(f"{base_url}/api/v1/workspaces", headers=headers,
                          json={"name": f"eval-{lane}-{task['task']}-{condition}-r{repeat}"})
    if ws_resp.status_code == 429:
        raise RateLimitHalt("HTTP 429 on workspace creation")
    ws_resp.raise_for_status()
    ws_id = ws_resp.json()["workspace_id"]
    for filename, content in task["workspace_files"].items():
        up = client.post(f"{base_url}/api/v1/workspaces/{ws_id}/files", headers=headers,
                         files={"file": (filename, content.encode("utf-8"), "text/plain")})
        up.raise_for_status()

    # 2. Submit run through standard Agent API
    t0 = time.perf_counter()
    start = client.post(f"{base_url}/api/v1/agent/runs", headers=headers, json={
        "message": task["prompt"],
        "workspace_id": ws_id,
        "bind_workspace": True,
    })
    if start.status_code == 429:
        raise RateLimitHalt(f"HTTP 429 on run creation ({lane}/{task['task']})")
    start.raise_for_status()
    run_id = start.json()["run_id"]

    # 3. Poll until terminal status or timeout; halt immediately on 429
    deadline = time.monotonic() + timeout_seconds
    final: dict[str, Any] = {}
    while time.monotonic() < deadline:
        poll = client.get(f"{base_url}/api/v1/agent/runs/{run_id}", headers=headers)
        if poll.status_code == 429:
            raise RateLimitHalt(f"HTTP 429 on run poll ({run_id})")
        poll.raise_for_status()
        final = poll.json()
        err_code = (final.get("error") or {}).get("code", "")
        if err_code in {"rate_limited", "provider_rate_limited", "rate_limit_exceeded"}:
            raise RateLimitHalt(f"Provider 429 reported by run {run_id}: {err_code}")
        if final.get("status") in {"completed", "partial", "failed", "cancelled"}:
            break
        time.sleep(0.5)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    usage = final.get("usage") or {}
    traces = final.get("traces") or []
    tool_ms = sum(float(t.get("duration_ms") or 0) for t in traces)
    failed_tools = sum(1 for t in traces if t.get("status") != "completed")
    evidence_sha = hashlib.sha256(json.dumps(final, sort_keys=True, default=str).encode()).hexdigest()

    return {
        "lane": lane,
        "cohort": task["cohort"],
        "condition": condition,
        "task": task["task"],
        "repeat": repeat,
        "seed": SEEDS[repeat],
        "evidence_type": "real_provider",
        "controls_digest": ctrl_digest,
        "evidence_sha256": evidence_sha,
        "run_id": run_id,
        "status": final.get("status"),
        "success": final.get("status") == "completed",
        "accuracy": None,  # Populated by PO / evaluator grading against frozen expected values
        "preparation": [],
        "metrics": {
            "provider_dispatches": usage.get("model_dispatches"),
            "input_tokens": usage.get("prompt_tokens"),
            "output_tokens": usage.get("completion_tokens"),
            "tool_dispatches": len(traces),
            "failed_tool_dispatches": failed_tools,
            "tool_execution_milliseconds": tool_ms,
            "elapsed_milliseconds": elapsed_ms,
            "active_cpu_milliseconds": None,
            "exclusive_peak_memory_mib_seconds": None,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Validate frozen cohort and emit empty bundle with 0 calls.")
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
    if not args.ledger_snapshot.is_file():
        print(f"BLOCKED: Ledger snapshot not found: {args.ledger_snapshot}", file=sys.stderr)
        return 2

    trials: list[dict[str, Any]] = []
    halted_reason: str | None = None
    headers = _headers(args)
    with httpx.Client(timeout=30.0, trust_env=False) as client:
        try:
            for task in FROZEN_COHORT:
                for condition in task["conditions"]:
                    for repeat in REPEATS:
                        for lane, url in (("baseline", args.baseline_url), ("candidate", args.candidate_url)):
                            trials.append(run_single_trial(
                                client, url, headers, task,
                                lane=lane, condition=condition, repeat=repeat,
                                ctrl_digest=ctrl, timeout_seconds=args.timeout_seconds,
                            ))
        except RateLimitHalt as exc:
            halted_reason = str(exc)

    bundle = {
        "evidence_type": "real_provider",
        "provider": args.provider,
        "model": args.model,
        "ledger_snapshot": str(args.ledger_snapshot),
        "cohort_digest": cohort_digest(),
        "controls_digest": ctrl,
        "halted_on_429": halted_reason is not None,
        "halt_reason": halted_reason,
        "trials": trials,
    }
    args.out.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    if halted_reason:
        print(f"HALTED ON FIRST HTTP 429: {halted_reason}. Partial raw trials saved to {args.out}", file=sys.stderr)
        return 3
    print(f"COMPLETED {len(trials)} trials -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
