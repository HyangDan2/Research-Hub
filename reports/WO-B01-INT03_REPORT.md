# WO-B01-INT03 — Final Cutover & UAT Preparation

- Date: 2026-12-09 · Assignee: Claude · Release Authority: PO (approved "승인")
- Result: **DONE. HDAI Desktop and HD2AI Beta are ready for PO UAT.** STOP.
- Gate: Stage 01 is **not closed**. S02, main merge and Production (Public `/HD2AI/`, `hd2lab-agcore-public`) stay **HOLD**.
- Evidence: `evidence/b01-int03/`. No regression suite was re-run. No model tests, connection tests or capability probes were run.

## 1. Final SHAs (runtime = repository)

| Component | SHA | Runtime location | Check |
| --- | --- | --- | --- |
| AI Gateway (shared) | `eb65ebc59b35c3364163f8e9a83e85ae4418e8f3` (tag `b01-int03-gateway-final`, frozen) | `releases/b01-eb65ebc`, runtime `runtimes/b01-eb65ebc/venv`, drop-in `99-b01-int03-runtime.conf` | 55/55 files = `git archive eb65ebc`. Process cwd and executable are the new release and runtime. Engine `engine.py` = source at eb65ebc. |
| HD2AI Beta AGCore (:8200) | `a362612d56f0bdb3bf3351e5e1ccaf0800a9221c` | `/var/www/releases/agcore/b01-int03-a362612`, drop-in `94-b01-int03.conf` | 582/582 files = `evidence/b01-int02/beta_agcore_a362612.sha256`. Process cwd and PYTHONPATH = new release. `/api/v1/health` 200, `gateway_connected: true`. |
| AGTools | `a3fa49a` (frozen, unchanged) | `releases/agtools/b01-a3fa49a` | process cwd |
| HD2AI Beta frontend | `705e8aa` (frozen, unchanged) | `/var/www/HD2Lab/hd2ai-beta` | 16 files identical to the INT05 candidate build |
| HDAI Desktop candidate | `84203d5` (unchanged) | `dist/candidate/HDAI.app` | `assembly-provenance.json` sha256 = INT02 evidence |
| DTA | `d3838bb` (Desktop only) | — | unchanged |

## 2. Shared Gateway cutover

- Method:
  - New release and runtime directories. The runtime is a copy of the r36 runtime with only `hd2_inference_engine/engine.py` replaced by the 5806381/eb65ebc source.
  - Atomic `current` symlink swap, a new drop-in, and a restart.
  - Policy and state paths are unchanged.
- Route policy (Public, Solver, Beta, Beta-QA, Lingo, Forest, Universe, Babycare, Photo): `/internal/<route>/limits` for all 10 caller routes is **identical** before and after (`gw_before.json`, `gw_after.json`).
- Prompt contract: eb65ebc changes no inference or prompt code against 5806381 (only `gateway.py` admin endpoints, `service_profiles.py`, `model_checks.py`, `web/`). The payload contract equality between production and 5806381 is reused from INT03/INT06 (`evidence/b01-int01/int03-capture/`). It was not re-run.
- Policy and user data: every file in the Gateway state directory (`gateway.json` rev 141, `model-checks.json`, `usage.sqlite3`, `custom-keys.json`, registry requests) has the same sha256 before and after.
- Auto model check: OFF. `GATEWAY_AUTO_MODEL_CHECKS` is absent from the process environment. `model-checks.json` hash and mtime (12-08 21:13) were unchanged 90 s after start. `NRestarts=0`.

## 3. HD2AI Beta

- AGCore 71b737a → a362612. The code is the INT02 candidate, verified against the evidence hash list. There are no DB schema changes between the two SHAs.
- User data:
  - Rules, profiles, token limits and all DBs are unchanged.
  - The restart refreshed only startup sync metadata, as every restart does:
    - `tool_policy.json` provider `last_sync_at`, `last_sync_ok`, `last_error` (AGTools manifest sync now OK).
    - `runtime_config.json` `token_budgets.hd2ai-beta.synced_at`.
  - Tool namespace compatibility with stored rules was shown in INT02 (0 differences).
- History DBs (`trajectory.db`, `workflow_ledger.db`) were not altered.

## 4. Provider calls

- Claude made **0** provider calls: no inference requests, model checks, probes or connection tests.
- The `limits` and `health` endpoints used for comparison do not reach providers.
- Normal user traffic to production services after the restart is not part of this work.

## 5. Rollback (verified paths, not executed)

- Backup: `/var/backups/hd2lab-b01-int03-20261209-113623` (root 700). Contents:
  - Gateway state copy and online usage DB backup.
  - Gateway and AGCore drop-ins.
  - `/etc/hd2lab-agcore`.
  - Online backups of 9 AGCore SQLite DBs (integrity ok).
  - AGCore state files.
  - Before and after snapshots.
- Gateway: `rm 99-b01-int03-runtime.conf`; `current` → `releases/r36-3b94659`; `daemon-reload`; restart. The r36 release and runtime are untouched.
- Beta AGCore: `rm 94-b01-int03.conf /etc/hd2lab-agcore/agcore-b01-int03.env`; `daemon-reload`; restart. This returns to `93-b01.conf` (71b737a).

## 6. UAT readiness

| Product | State |
| --- | --- |
| HDAI Desktop | READY. `dist/candidate/HDAI.app` (INT02, unchanged). The existing installed HDAI.app is not replaced. |
| HD2AI Beta | READY. Production Beta now runs Gateway eb65ebc + AGCore a362612 + AGTools a3fa49a + frontend 705e8aa. |

- Real LLM use is limited to the PO-approved UAT scenarios.
- Remaining:
  - Isolated candidate units (`hd2lab-gw-int03-cand`, `hd2lab-int05-agcore`, `hd2lab-int05-agtools`) are still running and serve no users. Remove them after UAT if the PO agrees.
  - S01 closure, S02 and main merge wait for the PO decision after UAT.
