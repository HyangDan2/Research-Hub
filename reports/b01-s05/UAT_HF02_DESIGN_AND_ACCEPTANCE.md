# D-02 — UAT HF02 Design & Acceptance Contract

- **Work Order**: `WO-B01-S05-UAT-HF02 — REV.01 FINAL`
- **Candidate**: `b01-s05-native-uat-hf02-qa1`
- **Architecture Constitution**: Sole AgentRunner, Sole LangGraph Runtime, UnifiedToolRegistry, OmniToolRuntime, Propose -> Validate -> Execute, EvidenceTracker, Sole Delivery Gate, Canonical Error Contract, Fail-closed Security, Sole Frontend HostAdapter, One Engine Multiple Hosts.

## 1. Native IPC & Attachment Transport Contract (WP-0)

- **Narrow IPC Commands (`src-tauri/src/main.rs`)**:
  - `hdai_pick_folder() -> Result<Option<String>, String>`: distinguishes user cancel (`Ok(None)`), selection (`Ok(Some(path))`), and IPC/OS error (`Err(...)`).
  - `hdai_pick_files() -> Result<Vec<StagedNativeFile>, String>`: returns `{ handle_id, name, size, mime }` only. Zero Base64 file bodies over JSON IPC. Handles are opaque single-use tokens with a 5-minute TTL bound to the Tauri process.
  - `hdai_read_staged_file(handle_id) -> Result<tauri::ipc::Response, String>`: consumes the handle once, validates existence and size limit, returns raw binary bytes (`ArrayBuffer` in WebView2).
  - `src-tauri/capabilities/default.json`: permits both `http://127.0.0.1:*` and `http://localhost:*` for local runtime origins.
- **Frontend (`TauriHostAdapter.pickFiles`)**: uses `handle_id` + `hdai_read_staged_file` when present, with a backward-compatible fallback for prior `HDAI.exe` builds until the Windows runner rebuilds the Rust binary.
- **Error Surfacing (`WorkspaceFolderDialog.tsx`)**: wraps `hostAdapter.pickFolder()` in `withBusy(...)` and maps `root_probe_timeout`, `root_probe_in_progress`, `permission_denied`, and `read_only_workspace` to clear user-facing errors.

## 2. Windows Path, UNC & Bounded Network Probe (WP-0)

- **`app/workspace/rootfs.py`**:
  - `classify_windows_path(path)` explicitly distinguishes `drive`, `unc`, `extended_drive` (`\\?\X:\`), `extended_unc` (`\\?\UNC\server\share`), and `posix` without losing OS path semantics.
  - `bounded_stat_probe(path, timeout_s=5.0)` runs potentially blocking OS `stat` probes on a bounded 4-worker `ThreadPoolExecutor` with per-path deduplication so disconnected UNC shares or mapped drives fail cleanly (`root_probe_timeout` / `root_probe_in_progress`) without freezing the event loop or spawning unbounded probes.
  - Symlink/reparse scope escape remains blocked via canonical root validation.

## 3. Managed Authoring Security Boundary (WP-1)

- **Raw Write Protection Preserved**: `ensure_agent_writable_path()` continues to fail-closed (`FORBIDDEN`, `project_authoring_requires_manual_review`) on all generic file tool writes to `.agcore/**`, including rules, hooks, and activation metadata.
- **Structured Error Guidance**: rejection payload includes `managed_authoring_tools` (`project.memory_save`, `project.skill_draft_save`, `project.workflow_draft_save`) and guidance so the LLM can issue a fresh, validated tool proposal (never auto-rewritten by the system).
- **Managed Authoring Tools (`app/library/managed_authoring.py`)**:
  - `project.memory_save`, `project.skill_draft_save`, `project.workflow_draft_save` reuse `ProjectCustomizations` directly.
  - Classified `permission="write"`, `side_effect="write"` — blocked for read-only delegated child runs and subject to existing Approval / Effect Ledger / Workspace ACL.
  - Enforces `draft=True, active=False`, strips any activation-escalation fields from input/frontmatter, runs secret validation, checks revision conflicts, performs read-back verification, and refreshes the registry.

## 4. Adaptive Activation & Versioned Policy Migration (WP-2)

- **Feature Activation**: `delegation.enabled()` defaults to `True` when `AGCORE_S05_ADAPTIVE_ENABLED` is unset, while strictly honoring explicit `0/false/no/off`. Desktop `hdai/supervisor.py` sets `setdefault("AGCORE_S05_ADAPTIVE_ENABLED", "1")`.
- **1-Time Idempotent Policy Migration (`app/tools/policy.py`)**:
  - `POLICY_MIGRATION_VERSION = 2`.
  - Upgrades managed default `admin-full` profile once to include `system.delegate`, `project.memory_save`, `project.skill_draft_save`, and `project.workflow_draft_save`.
  - Respects user-customized profiles (`custom=True`) and explicitly disabled tools (`disabled_tools`), and never re-adds manually disabled capabilities on subsequent restarts.

## 5. Recovery Freeze Boundary (WP-4)

- HF01 PO UAT PASS items (11/18) including Persistent Queue, Transmission State, Canonical Termination, Recovery Cycle, Clarification, Output Format Verification, and Rollback Guard remain frozen and unmodified except for the targeted token-reservation refund bugfix in `app/runtime/graph.py` when `raw.usage is None`.

## 6. Acceptance Matrix (INT-01 ~ INT-24)

| ID | Scenario | Evidence Level | Result |
|---|---|---|---|
| INT-01 | Native Folder IPC error surfacing | Source + Frontend Build + Rust Source (`a0a46b49`) | PASS (Windows runtime: PO UAT) |
| INT-02 | Writable Workspace read/write | AGCore 53/53 + macOS Smoke 58/58 | PASS |
| INT-03 | Windows Path / UNC classification | AGCore `test_b01_s05_uat_hf02.py` | PASS |
| INT-04 | Disconnected Network Path bounded probe | AGCore `test_b01_s05_uat_hf02.py` (timeout + dedup) | PASS |
| INT-05 | Native Attachment read-back | macOS Smoke 58/58 + Frontend Build | PASS (Windows runtime: PO UAT) |
| INT-06 | Large Attachment no Base64 IPC | Rust `hdai_read_staged_file` + `TauriHostAdapter` | PASS (Windows `HDAI.exe` rebuild required) |
| INT-07 | Attachment Scope isolation | AGCore 53/53 + macOS Smoke 58/58 | PASS |
| INT-08 | General Workspace Write | AGCore 53/53 + macOS Smoke 58/58 | PASS |
| INT-09 | Managed Memory save & read-back | AGCore `test_b01_s05_uat_hf02.py` | PASS |
| INT-10 | Skill / Workflow Draft save | AGCore `test_b01_s05_uat_hf02.py` | PASS |
| INT-11 | Raw `.agcore` Write blocked | AGCore `test_b01_s05_uat_hf02.py` | PASS |
| INT-12 | Activation Bypass / Read-only Child / Cross-tenant blocked | AGCore `test_b01_s05_uat_hf02.py` | PASS |
| INT-13 | Adaptive Bootstrap Desktop & Server | AGCore 53/53 + `supervisor.py` static check | PASS |
| INT-14 | Policy Migration 1-time idempotent | AGCore `test_b01_s05_uat_hf02.py` | PASS |
| INT-15 | Manual Disable preserved across restart | AGCore `test_b01_s05_uat_hf02.py` | PASS |
| INT-16 | Model-visible `system.delegate` exposure | AGCore `test_b01_s05_uat_hf02.py` | PASS |
| INT-17 | Child Run parallel read-only & Evidence | AGCore `test_b01_s05*.py` (53/53) | PASS |
| INT-18 | Workflow Guide execution & reuse | AGCore `test_b01_s05*.py` + `test_b01_s04_authoring.py` | PASS |
| INT-19 | Learning Candidate evaluation & promotion gate | AGCore `test_b01_s05*.py` | PASS (Live LLM gain: NOT VERIFIED) |
| INT-20 | Authoring Modal Light/Dark opaque surface | `styles.css` + Frontend Desktop/Server Build | PASS (Visual check: PO UAT) |
| INT-21 | Input Persistence across Session / Queue | HF01 preserved + Frontend Build | PASS |
| INT-22 | Long-running Recovery / Canonical Termination | AGCore 53/53 (`graph.py` usage refund fix) | PASS |
| INT-23 | HF01 Regression (11 PASS items preserved) | AGCore 53/53 + macOS 58/58 + Server 6/6 | PASS |
| INT-24 | Migration / Rollback & UNKNOWN Fence | AGCore 53/53 (HF01 Rollback Guard preserved) | PASS |
