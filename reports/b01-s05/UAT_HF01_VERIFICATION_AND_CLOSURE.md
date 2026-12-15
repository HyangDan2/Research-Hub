# D-03 · WO-B01-S05-UAT-HF01 Verification & Engineering Closure

- Work Order: `WO-B01-S05-UAT-HF01 — REV.03 FINAL`
- Final Integrated Candidate: **`b01-s05-native-uat-hf01-qa1`**
- Engineering Disposition: **ENGINEERING VERIFIED / PERFORMANCE NOT VERIFIED**
- Independent QA (Muse Diff-focused) / Formal Acceptance / Main Merge / Production Deployment: **PENDING / HOLD**

---

## 1. Engineering Verification Results

| Verification Suite | Command / Target | Result | Evidence SHA-256 |
| --- | --- | --- | --- |
| **AGCore Integrated Pytest** | `pytest -q tests/test_b01_s05*.py tests/test_b01_s04_native_hf01.py tests/test_b01_s04_authoring.py tests/test_b01_s04_control.py tests/test_b01_s04_hf02_mcp.py` (`AGPilot0005@e1edf173`) | **47/47 PASS** (3.21s) | `4fe1a8235729bf6bd4dcf0ac7a597e8f5e2655bb703888bafca1dccfe3348ad6` |
| **Frontend Desktop & Server Builds** | `npm ci && vite build` (`VITE_BASE_PATH=/` and `/admin/hd2ai-beta/`) (`AGPilot0011@9a87b1b2`) | **PASS** (2,426 modules, asset paths verified) | — |
| **S04 Native HF01 ↔ S05 HF01 Rollback Rehearsal** | Real S04 Native HF01 (`1c851cd1`) + `execute_guarded_s04_rollback` + `SessionMessageQueue` restart | **PASS** (`duplicate_side_effect_blocked`, `called=[]`, 0 unattended queue runs) | — |
| **macOS ARM64 Packaged Smoke** | `HDAI-B0.1-macos-arm64.zip` (`b01-s05-native-uat-hf01-qa1`) `smoke_b01.py` | **58/58 PASS** (caught & fixed `metadata_overlap` in `supervisor.py@4383f6c6`) | `2c1502dc488d3d2c91ee6bcf3038d471729273ba7ef3a6ac97082f53b1f61dd4` |
| **Server Package Local Smoke** | `HD2AI-Server-B01-S05-NATIVE-UAT-HF01.tar.gz` `smoke_server_candidate.py` | **6/6 PASS** (`provider_requests: 0`) | `6eb545eabb4cf19a77593106a717d2613b68d8cf24eb881e504efaf197c9fff7` |
| **Windows x64 Native Provenance** | `HDAI-B0.1-win-x64.zip` (`181,728,702 B`, `HDAI.exe` 8,091,136 B Tauri v2 + WebView2 + `queue.py` + `rollback_guard.py` + byte-identical `component-pins.json`) | **STATIC PASS / RUNTIME BLOCKED** | `debc96c9880899dfeb5f990a9559e7ac36d8f504ac44b4ed71d81eda941ae793` |
| **Linux x64 / Linux ARM64** | Archive CRC + SHA-256 + internal pins | **STATIC PASS / RUNTIME BLOCKED** | See `RELEASE_MANIFEST.json` |

---

## 2. Finding Disposition

| ID | Sev | Status | Notes |
| --- | --- | --- | --- |
| UAT-S05-007 (Native Desktop) | P1 | **FIXED** | Restored Tauri v2 Native base (`b5862d15`) + fixed `metadata_overlap` (`4383f6c6`). |
| UAT-S05-008 (DTA Settings & Routing) | P1 | **FIXED** | Restored DTA `ed8dfdc8`, AGTools `33561cd8`, Frontend `HostAdapter` + `openDtaSettings`. |
| UAT-S05-001 (Message Queue) | P2 | **FIXED** | Persistent SQLite WAL queue (`queue.py`, cap 5, idempotent, restart-safe `PAUSED`). |
| UAT-S05-002 (Transmission State) | P2 | **FIXED** | 7-state transmission contract (`QUEUED..ADMISSION_UNKNOWN`) & minimal UI projection. |
| UAT-S05-003 (Canonical Termination) | P2 | **FIXED** | `canonical_outcome` (`COMPLETED`/`PARTIAL`/`CANCELLED`/`INTERRUPTED`/`FAILED`). |
| UAT-S05-004 (Internal Config Exposure) | P1 | **STRUCTURAL PASS / UAT REPRODUCTION PENDING** | Strict allowlist projection (`projection.py`) verified; original PO screenshot/SSE log not attached. |
| UAT-S05-005 (Output Format) | P2 | **FIXED** | `output_format.py` + max-1 no-tool correction cap inside Sole Delivery Gate. |
| UAT-S05-006 (Clarification) | P2 | **FIXED** | Explicit `awaiting_clarification` + `POST /agent/runs/{id}/clarify` (`reply_to_clarification_id`). |
| MUSE-RES-01 (Rollback Guard Residual) | P2 | **FIXED** | Fail-closed on missing/corrupt/schemaless ledger + `execute_guarded_s04_rollback` entrypoint. |
| `supervisor.py` `metadata_overlap` (Cut-line find) | P1 | **FIXED** | Separated `workspace-storage` from `workspace` allowed root (`4383f6c6`); macOS smoke 58/58 PASS. |

---

## 3. Deferred / Blocked Register

1. **Windows x64 / Linux x64 / Linux ARM64 Runtime Smoke**: `BLOCKED` (no local target OS/VM; CI `workflow` scope restriction). Closed-network Windows x64 Native UAT (including Native Settings Window lifecycle) is handed off to Human PO.
2. **Real Provider Performance (Task Success, Accuracy, 15% Repeat Cost)**: `NOT VERIFIED` (`0` external calls; PO UAT with `run_provider_eval.py` required).
3. **UAT-S05-004 Original PO UAT Reproduction**: `REPRODUCTION PENDING` until PO supplies original screenshot/prompt/SSE trace.
4. **Muse Independent Diff-focused QA**: `PENDING` on `b01-s05-native-uat-hf01-qa1` (`AGCore@e1edf173`, `Frontend@9a87b1b2`, `Desktop@4383f6c6`).
