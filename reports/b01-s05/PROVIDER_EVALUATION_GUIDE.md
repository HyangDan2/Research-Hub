# WO-B01-S05-ADAPTIVE · Real Provider Evaluation Guide

- Work Order: `WO-B01-S05-ENG-CLOSE-01` (WP-05)
- Candidate: `b01-s05-adaptive-rev01-qa3` (Baseline: `b01-s04-core-hf02-qa1`)
- Runtime Dependencies: **Python 3.9+ stdlib only** (zero third-party packages required; closes F-QA-05)
- Status: **READY FOR PO UAT / PROVIDER EXECUTION BLOCKED PENDING PO AUTH**
- External Provider Calls Made by Engineering: **0**
- Performance / 15% Repeat Cost Target: **NOT VERIFIED**

---

## 1. Security & Governance Guardrails (Non-Negotiable)

- Do **not** extract, copy, or bypass user credentials.
- Do **not** relax existing authentication, CSRF, proxy-secret, or fail-closed policies.
- Do **not** switch providers, reset rate-limit ledgers, or upgrade to paid tiers without explicit PO approval.
- Do **not** substitute fixture outputs for real-provider Task Success, Accuracy, Candidate Contribution, or Reference Cost verdicts.
- **Immediate HTTP 429 Halt**: on the first `HTTP 429` (or provider `rate_limited` / `provider_rate_limited` / `rate_limit_exceeded` error), stop the entire batch immediately. Do not retry or fail over to another provider.

---

## 2. PO Pre-Flight Checklist (PO UAT Entry)

### Step 1 — PO Login Procedure
1. Sign in through the standard product authentication flow (HD2AI Admin / Desktop DTA login UI) in an isolated evaluation environment.
2. Confirm that no operational workspace or production service is targeted.

### Step 2 — Approved Provider & Model Selection
1. Select the PO-approved free-tier Provider and exact Model ID in the Gateway / Desktop inference configuration.
2. Lock identical inference controls for both Baseline (`b01-s04-core-hf02-qa1`) and Candidate (`b01-s05-adaptive-rev01-qa2`):
   - `temperature`: `0.2`
   - `max_model_dispatches`: `8` per run (or provider limit if lower)
   - `max_tool_dispatches`: `16` per run
   - `max_tokens`: `32,000` per run
   - `timeout_seconds`: `180` per run
   - `parallel_provider_cap`: `2`

### Step 3 — Existing Quota / Ledger Verification
1. Inspect the active provider RPM/TPM limits and current remaining Ledger balance before running any calls.
2. Save a read-only JSON snapshot (e.g. `ledger-snapshot.json`) with required fields validated fail-closed by `run_provider_eval.py`:
   ```json
   {
     "provider": "<APPROVED_PROVIDER>",
     "model": "<APPROVED_MODEL_ID>",
     "captured_at": "2026-12-15T00:00:00Z",
     "rpm_limit": 15,
     "tpm_limit": 250000,
     "remaining_requests": 180
   }
   ```
   Do **not** modify or reset the Ledger. Missing/invalid fields or provider/model mismatch exits with code `2` and `0` calls.
3. Verify the batch cap does not exceed the lowest of: `180` root runs, `1,600` model dispatches, or `remaining_requests`.

---

## 3. Frozen Task Cohort & Conditions

Frozen in [`EVALUATION_CONTRACT.md`](EVALUATION_CONTRACT.md) and encoded in [`run_provider_eval.py`](run_provider_eval.py):

| Cohort | Tasks | Conditions | Repeats | Holdout |
| --- | --- | --- | --- | --- |
| `single` | `S1`, `S2` | `cold` | 3 (seeds 401/402/403) | — |
| `delegation` | `A1`, `A2` | `cold` | 3 (seeds 401/402/403) | — |
| `repeat` | `W1`, `W2` | `cold`, `warm` | 3 (seeds 401/402/403) | `W2` |
| `recovery` | `R1`, `R2` | `cold`, `warm` | 3 (seeds 401/402/403) | `R2` |
| `learning` | `L1`, `L2` | `cold`, `warm` | 3 (seeds 401/402/403) | `L1`, `L2` |

- **Total paired observations**: 48 paired trials (96 runs across baseline + candidate).
- **Cold**: no prior candidate/task cache; 100% of preparation cost charged (`cold_setup_charge_fraction = 1`).
- **Warm**: identical approved snapshot across 3 repeats; preparation cost amortized by 3 (`denominator_warm_uses = 3`).

---

## 4. Execution Commands

### 4.1 Dry-Run & Loopback Metering Self-Test (0 External Calls, Bare Python Stdlib)
```bash
python3 reports/b01-s05/run_provider_eval.py --dry-run --out /tmp/s05-eval-dryrun.json
python3 reports/b01-s05/evaluate.py /tmp/s05-eval-dryrun.json

# Verify complete CPU/memory/cold-warm preparation metering + upload 429 halt (0 external calls)
python3 reports/b01-s05/run_provider_eval.py --self-test --out /tmp/s05-eval-selftest.json
python3 reports/b01-s05/evaluate.py /tmp/s05-eval-selftest.json
```
Expected result:
- `--dry-run`: `DRY RUN PASS: 0 external calls, 48 frozen pairs ready`, `evaluate.py` → `"global_acceptance": "NOT VERIFIED"`.
- `--self-test`: `96 metered trials, upload_429_halt=True, 0 external calls`; `evaluate.py` produces finite non-null `reference_cost_per_success` for all 8 cohort/condition groups (`missing_pairs: []`) while keeping `performance_status: "NOT VERIFIED"` and `global_acceptance: "NOT VERIFIED"`.

### 4.2 Fail-Closed Guard Verification (0 External Calls)
Running `run_provider_eval.py` without `--confirm-po-auth`, `--provider`, `--model`, and `--ledger-snapshot` exits with code `2` and makes `0` external calls.

### 4.3 PO-Authorized Paired Execution
Launch two isolated AGCore instances pointing at the same PO-authenticated Gateway:
- **Baseline (`b01-s04-core-hf02-qa1`)**: `http://127.0.0.1:8001` (`AGCORE_S05_ADAPTIVE_ENABLED=0`)
- **Candidate (`b01-s05-adaptive-rev01-qa2`)**: `http://127.0.0.1:8002` (`AGCORE_S05_ADAPTIVE_ENABLED=1`)

Then run:
```bash
python3 reports/b01-s05/run_provider_eval.py \
  --confirm-po-auth \
  --provider "<APPROVED_PROVIDER>" \
  --model "<APPROVED_MODEL_ID>" \
  --ledger-snapshot /path/to/ledger-snapshot.json \
  --baseline-url http://127.0.0.1:8001 \
  --candidate-url http://127.0.0.1:8002 \
  --proxy-secret "<ISOLATED_PROXY_SECRET>" \
  --out /path/to/s05-real-trials.json
```

If an `HTTP 429` occurs, the runner exits immediately with code `3`, sets `"halted_on_429": true`, and preserves all completed raw trials in the output file without retrying.

---

## 5. Raw Metrics & Reference Cost Scoring

Each trial records raw metrics (`provider_dispatches`, `input_tokens`, `output_tokens`, `tool_dispatches`, `failed_tool_dispatches`, `tool_execution_milliseconds`, `elapsed_milliseconds`, `active_cpu_milliseconds`, `exclusive_peak_memory_mib_seconds`, `preparation`).

After PO/evaluator grades `accuracy` against the frozen expected values in [`EVALUATION_CONTRACT.md`](EVALUATION_CONTRACT.md), compute the official Reference Cost and 95% bootstrap confidence intervals (seed 401, 10,000 resamples):

```bash
python3 reports/b01-s05/evaluate.py /path/to/s05-real-trials.json \
  --cost-model reports/b01-s05/COST_MODEL.json
```

### Reference Cost Formula ([`COST_MODEL.json`](COST_MODEL.json))
- `input_token`: `1` unit
- `output_token`: `4` units
- `tool_dispatch (including failed)`: `25` units
- `tool_execution_millisecond`: `0.02` units
- `exclusive_active_cpu_millisecond`: `0.04` units
- `exclusive_peak_memory_mib_second`: `0.002` units

### Acceptance Decision
- Any missing cost component or `0` successes yields `N/A` (no efficiency PASS).
- Provisional 15% repeat-cohort cost reduction target is evaluated **only** after real-provider paired trials complete with zero Task Success / Accuracy regression.
- Until PO UAT executes real-provider evaluation, Performance remains **NOT VERIFIED**.
