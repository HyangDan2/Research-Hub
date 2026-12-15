# D-01 · WO-B01-S05-UAT-HF01 Baseline & Root Cause

- Work Order: `WO-B01-S05-UAT-HF01 — REV.03 FINAL`
- Working Branch: `fix/b01-s05-agentic-uat-hf01`
- Target Candidate: **`b01-s05-native-uat-hf01-qa1`**

---

## 1. Actual UAT Package Identity & Root Cause

PO UAT executed against `b01-s05-adaptive-rev01-qa3` (and earlier `qa1`/`qa2` releases), which were branched directly from **`b01-s04-core-hf02-qa1`** before S04 Native Desktop (`b01-s04-native-hf01-qa3`) was forward-ported into S05.

**Confirmed Root Cause (Git Ancestry Proof):**
- `AGPilot0017` (Desktop): S05 was assembled from non-Tauri `db9a71a5` (S04 Core) instead of Tauri v2 Native `b5862d15` (`10` S04-only Native commits omitted → caused **UAT-S05-007** Native Desktop regression).
- `CDXPilot0007` (DTA): S05 pinned `e1e5858e` (S03 HF01) instead of `ed8dfdc8` (S04 Native WP-05 independent Vision route & Console slot → caused **UAT-S05-008** DTA Settings & Model Routing regression).
- `AGPilot0006` (AGTools): S05 pinned `01f212b4` instead of `33561cd8` (Session Attachment ACL guard, dynamic DTA Vision probe, batch chunk content).
- `AGPilot0011` (Frontend): S05 branched from `038e79b7` instead of `c05d341a` (`6` S04-only Native Frontend commits omitted: `HostAdapter`, `openDtaSettings`, Session Draft/Send Lock, Concurrent Sessions, Compact Timeline, Composer `+` menu, Skill/Workflow Pickers & Manager).
- `AGPilot0005` (AGCore): S05 branched from `b34bca01` instead of `1c851cd1` (`2` S04-only commits omitted: Attachment JSON-body ACL, Available/Requested ref separation, Think-tag splitter, Safe-response wind-down, Workspace indexing perf).

---

## 2. Repository Base SHAs & Delta Mapping

| Repository | S04 Native Ref | S05 Adaptive Ref | Merge-Base | Delta Classification | Final HF01 Pin (`fix/b01-s05-agentic-uat-hf01`) |
| --- | --- | --- | --- | --- | --- |
| `AGPilot0005` (AGCore) | `1c851cd1` | `6cd420cb` | `b34bca01` | **DIRECT PORT + ADAPT** (0 conflicts; +WP-C..H & Guard) | **`e1edf173ec5a2589ca233644f06e5bf1c5f29137`** |
| `AGPilot0006` (AGTools) | `33561cd8` | `01f212b4` | `01f212b4` | **DIRECT PORT** (0 S05 commits; pure fast-forward) | **`33561cd897ad87b6172cea2a35cbdd754cc6103c`** |
| `AGPilot0011` (Frontend) | `c05d341a` | `d8e565dd` | `038e79b7` | **DIRECT PORT + ADAPT** (0 conflicts; +WP-D/E/H projection) | **`9a87b1b21839e9866de44cad53f85c0971a37307`** |
| `AGPilot0017` (Desktop) | `b5862d15` | `179e6319` | `db9a71a5` | **DIRECT PORT + PIN + FIX** (Tauri v2 Native base + `metadata_overlap` fix) | **`4383f6c6df28fe31575d1d6dc45473879dc61c1a`** |
| `CDXPilot0007` (DTA) | `ed8dfdc8` | `e1e5858e` | `e1e5858e` | **DIRECT PORT** (0 S05 commits; pure fast-forward) | **`ed8dfdc880b9818fadd744ee0b49c5afca055a3d`** |
| `AGPilot0010` (Gateway) | — | `31b9de90` | — | **FREEZE (NO CHANGE)** | `31b9de901a7ddb31392923a7e2dec0eef1c8f046` |
| `AGPilot0010` (Engine) | `70eb0c3c` | `70eb0c3c` | — | **NO-TOUCH** | `70eb0c3cfa58f9022e55cc5fd7899b159d7d94a7` |
| `MCPilot0001` | — | `580b0882` | — | **NO-TOUCH** | `580b088289cb643c2c27407f3e4f58dd3593afc6` |

---

## 3. Finding Register & Reproduction Status

| Finding ID | WP | Severity | Summary | Reproduction / Root Cause Status |
| --- | --- | --- | --- | --- |
| **UAT-S05-007** | WP-A | P1 | S04 Native Desktop regression | **CONFIRMED** — S05 assembled on non-Tauri `db9a71a5` base. Fixed by restoring `b5862d15` Tauri v2 Native base. |
| **UAT-S05-008** | WP-B | P1 | S04 DTA Settings & Model Routing regression | **CONFIRMED** — S05 pinned old DTA `e1e5858e`, AGTools `01f212b4`, Frontend `038e79b7`. Fixed by integrating S04 Native pins + `HostAdapter` + `openDtaSettings`. |
| **UAT-S05-001** | WP-C | P2 | Missing persistent message queue | **CONFIRMED** — Implemented SQLite WAL `session_message_queue` (cap 5, idempotent `client_request_id`, restart-safe `PAUSED`/`ADMISSION_UNKNOWN`). |
| **UAT-S05-002** | WP-D | P2 | Insufficient transmission state feedback | **CONFIRMED** — Implemented 7-state transmission contract (`QUEUED..ADMISSION_UNKNOWN`) & Frontend labels. |
| **UAT-S05-003** | WP-E | P2 | Ambiguous completion/cancel/interrupt states | **CONFIRMED** — Implemented `canonical_outcome` (`COMPLETED`/`PARTIAL`/`CANCELLED`/`INTERRUPTED`/`FAILED`) + `termination_reason`. |
| **UAT-S05-004** | WP-F | P1 | Suspected Verification/Memory internal config exposure | **ORIGINAL UAT REPRODUCTION PENDING** (no original PO screenshot/SSE log attached per §6.5). Structural strict allowlist projection (`app/runtime/projection.py`) implemented & fixture-verified (**PASS**). |
| **UAT-S05-005** | WP-G | P2 | Missing explicit output format verification | **CONFIRMED** — Implemented `app/runtime/output_format.py` (JSON/Markdown Table/CSV/artifacts) with max-1 no-tool correction cap inside Sole Delivery Gate. |
| **UAT-S05-006** | WP-H | P2 | Ambiguous execution intent clarification | **CONFIRMED** — Implemented explicit `awaiting_clarification` state + `POST /api/v1/agent/runs/{id}/clarify` (`reply_to_clarification_id`), separated from Queue and Approval. |
| **MUSE-RES-01** | §4.2 | P2 | Rollback Guard fail-open on missing/corrupt ledger & manual CLI reliance | **CONFIRMED** — Hardened `app/workflow/rollback_guard.py` (fail-closed on missing file/table/columns/corrupt DB + `execute_guarded_s04_rollback` single entrypoint). |

---

## 4. S04 / S05 Feature Preservation Matrix

- **S04 Native Upstream**: Tauri v2 Native Host, Windows WebView2 + Job Object, Native File/Folder Dialog, `HostAdapter`, `openDtaSettings`, Independent Vision Route (`ed8dfdc8`), Dynamic DTA Vision Probe (`33561cd8`), Attachment JSON-body ACL & Available/Requested separation (`1c851cd1`), Composer `+` menu / Skill & Workflow Pickers / Schema Input Form / Manager (`c05d341a`) → **100% PRESERVED**.
- **S05 Adaptive Harness**: Same-Runner Delegation, Parallel Read-only Child, Root Budget, Parent/Child Approval, Parent Deadline (`F-S05-01`), Terminal Child Immutability (`F-S05-02`), Idempotent Refund (`F-S05-03`), Cross-tenant Canonical 404 (`F-S05-04`, `F-QA-03`), Workflow Reuse & Stale Revision Guard, UNKNOWN Effect Ledger & S04 Rollback Fence (`F-QA-01`), Learning Evaluation Gate, Provider Evaluation Kit (`F-QA-02`, `F-QA-05`), Byte-identical SSoT Pins (`F-QA-04`) → **100% PRESERVED**.
