# D-01 — UAT HF02 Baseline & Root Cause Analysis

- **Work Order**: `WO-B01-S05-UAT-HF02 — REV.01 FINAL`
- **Previous Candidate**: `b01-s05-native-uat-hf01-qa1` (PO UAT: 11/18 PASS, 7/18 NG, Formal Acceptance REJECT/HOLD)
- **Target Candidate**: `b01-s05-native-uat-hf02-qa1`
- **Working Branch**: `fix/b01-s05-agentic-uat-hf02`

## 1. Pre-Branch Gate & Exact Base SHAs

Verified `b01-s05-native-uat-hf01-qa1` Release Manifest (`ab6e1ab60291ea0bc60c8828471328f68fef5dc1` in Research-Hub) against all component pins before branching:

| Repository / Component | HF01 Base SHA | Authority | HF02 Target SHA |
|---|---|---|---|
| `AGPilot0005` (AGCore) | `e1edf173ec5a2589ca233644f06e5bf1c5f29137` | MODIFY | `35410d99630aec2eb4f76d4c6383e0b3228c45db` |
| `AGPilot0011` (Frontend) | `9a87b1b21839e9866de44cad53f85c0971a37307` | MODIFY | `53b12db29ab5ec421311c4154cddf67db6b76df6` |
| `AGPilot0017` (Desktop) | `4383f6c6df28fe31575d1d6dc45473879dc61c1a` | MODIFY | `a0a46b49f6b0fe05dab31376bb48712305461a82` |
| `AGPilot0006` (AGTools) | `33561cd897ad87b6172cea2a35cbdd754cc6103c` | MODIFY IF REQUIRED | Unchanged (`33561cd8...`) |
| `CDXPilot0007` (DTA) | `ed8dfdc880b9818fadd744ee0b49c5afca055a3d` | MODIFY IF REQUIRED | Unchanged (`ed8dfdc8...`) |
| `AGPilot0010` (Gateway) | `31b9de901a7ddb31392923a7e2dec0eef1c8f046` | FREEZE | Unchanged (`31b9de90...`) |
| `AGPilot0010` (Inference Engine) | `70eb0c3cfa58f9022e55cc5fd7899b159d7d94a7` | NO-TOUCH | Unchanged (`70eb0c3c...`) |
| `MCPilot0001` | `580b088289cb643c2c27407f3e4f58dd3593afc6` | NO-TOUCH | Unchanged (`580b0882...`) |

## 2. Finding Register & Verified Root Causes

| ID | WP | Severity | Symptom (PO UAT) | Verified Root Cause | Status |
|---|---|---|---|---|---|
| HF02-F01 | WP-0 | P1 | Native folder picker fails / IPC errors swallowed | `src-tauri/capabilities/default.json` allowed `http://127.0.0.1:*` only (missing `http://localhost:*`); `hdai_pick_folder` returned `Option<String>` instead of `Result<Option<String>, String>`; `WorkspaceFolderDialog.tsx` invoked `hostAdapter.pickFolder()` outside `withBusy(...)`, silently dropping IPC rejections. | FIXED (source + frontend; Windows `HDAI.exe` rebuild needed for Rust delta) |
| HF02-F02 | WP-0 | P1 | Native file attachment fails / freezes on large files | `hdai_pick_files` serialized entire file bytes as Base64 inside JSON over Tauri IPC. | FIXED (`hdai_pick_files` now returns metadata + 5-min single-use `handle_id`; `hdai_read_staged_file` streams raw `ArrayBuffer`; backward-compatible fallback in `TauriHostAdapter` for prior `HDAI.exe`) |
| HF02-F03 | WP-0 | P1 | Windows UNC / disconnected network drives block event loop | `app/workspace/rootfs.py` performed synchronous `os.stat`/`os.path.exists` directly on event loop without path classification or bounded timeout. | FIXED (`classify_windows_path()` + `bounded_stat_probe()` with 4-worker pool, 5s default timeout, per-path dedup) |
| HF02-F04 | WP-1 | P1 | Agent cannot save Memory / Skill / Workflow | `ensure_agent_writable_path()` rightly blocks raw writes to `.agcore/**`, but no Managed Authoring Tools existed in `UnifiedToolRegistry`, and the error lacked guidance toward managed tools. | FIXED (preserved `.agcore/**` raw write block; added `project.memory_save`, `project.skill_draft_save`, `project.workflow_draft_save` on `ProjectCustomizations` + structured error guidance) |
| HF02-F05 | WP-2 | P1 | S05 Adaptive (`system.delegate`) inactive & hidden from model | `delegation.enabled()` defaulted to `False` when `AGCORE_S05_ADAPTIVE_ENABLED` was unset; Desktop supervisor omitted the flag; `admin-full` default policy omitted `system.delegate` and existing persisted `tool_policy.json` lacked migration. | FIXED (`delegation.enabled()` defaults to `True` honoring explicit `0/false/no/off`; Desktop supervisor sets `setdefault("AGCORE_S05_ADAPTIVE_ENABLED", "1")`; versioned 1-time idempotent `POLICY_MIGRATION_VERSION = 2`) |
| HF02-F06 | WP-2 | P1 | Token budget leak on provider responses without `raw.usage` | Enabling Adaptive by default exposed a bug in `app/runtime/graph.py` where `budget.refund(reservation)` was skipped when `raw.usage is None`, leaking ~10k reserved tokens per turn until `BudgetRefused`. | FIXED (`graph.py` refunds `reservation` when `raw.usage is None`; S04 control & authoring regressions resolved) |
| HF02-F07 | WP-4 | P2 | Skill / Workflow Manager modal transparent background | `.modal-dialog` and `.sw-manager-modal` lacked explicit opaque surface background/border/shadow in `hd2ai-beta/src/styles.css`. | FIXED (opaque Light/Dark theme surface tokens applied) |
| HF02-F08 | WP-4 | P2 | Long-running task termination & input persistence | No new deterministic defect reproduced in HF01 frozen Recovery Cycle; existing Queue, Canonical Termination, and Session Draft persistence verified intact. | PRESERVED (HF01 Recovery Freeze Gate respected; PO live repro pending if observed on Windows) |

## 3. Capability & Configuration Verification

- **Model-visible Tool Catalogue**: Confirmed `system.delegate`, `project.memory_save`, `project.skill_draft_save`, `project.workflow_draft_save` are registered in `UnifiedToolRegistry` and included in `admin-full` default policy.
- **Desktop / Server Symmetry**: Both HDAI Native Desktop (`hdai/supervisor.py` + AGCore default) and HD2AI Server (AGCore default) activate S05 Adaptive by default while respecting explicit `AGCORE_S05_ADAPTIVE_ENABLED=0/false/no/off`.
- **Zero Real Provider Calls**: All root-cause analysis and verification ran with `external_provider_calls = 0`.
