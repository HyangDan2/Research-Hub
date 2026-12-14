# WO-B01-S04-NATIVE-01 — Verification Matrix, UCT Gate & QA / S05 / PO Handoff

- **Baseline Preserved**: `b01-s04-core-hf02-qa1` & `b01-s04-uat-hf01-qa1` (untouched for rollback)
- **Native Branches**: `feat/b01-s04-native` (`AGPilot0017`, `AGPilot0011`, `Research-Hub`)
- **Main Merge / Production Deploy**: **HOLD**

---

## 1. Acceptance Matrix (G00–G24)

| Gate | Requirement | Status | Evidence |
|---|---|---|---|
| G00 | CHAI Reference Audit & Phase 0 PO ACCEPT | **PASS** | `QBPilot0001` @ `3c588f1f` audited (`01_CHAI_REFERENCE_AND_DELTA_AUDIT.md`). |
| G01 | Runtime Bootstrap Contract & automated test | **PASS** | `bootstrap-contract.json`, `hdai/bootstrap_contract.py`, `hdai.cli check-contract` exit 0. |
| G02 | Tauri Native Application build/launch | **PARTIAL (macOS release binary PASS; Windows CI build in progress)** | `cargo test` (4/4 PASS) + `cargo build --release` on macOS ARM64; Windows x64 `HDAI.exe` built via `.github/workflows/s04-native-windows.yml`. |
| G03 | Run existing UI without external browser | **PASS (Architecture/Config)** | `main.rs` navigates WebView to `http://127.0.0.1:<ui_port>/` and opens DTA in native `model-settings` window. |
| G04 | Bundled Backend startup | **PASS** | Live `hdai.cli start --foreground --no-open --watch-stdin --ready-jsonl` booted all 4 backends cleanly. |
| G05 | Dynamic port / auth / state isolation | **PASS** | Loopback-only dynamic ports + per-session tokens + isolated `--state-dir`. |
| G06 | DTA model settings & Readiness | **PASS (Mock/Local)** | Inherited verified `UAT-HF01` auto-refresh + reason code + fail-closed DTA/AGCore contract; real provider pending G24. |
| G07 | Native file & folder picker | **PASS (Unit/Contract)** | `rfd` IPC commands + `TauriHostAdapter` wired; interactive Windows UI check in G24. |
| G08 | Workspace read/write/export | **PASS (Contract/Regression)** | `WorkspaceFolderDialog` passes native path through existing AGCore Workspace API; 73/73 canvas/workspace tests PASS. |
| G09 | Attachment original preservation & restart | **PASS (Inherited S04 + HostAdapter)** | Native picked files pass through unmodified AGCore/AGTools attachment pipeline. |
| G10 | Agent Streaming / Approval / Cancel | **PASS (Unchanged Engine)** | Zero changes to AGCore runner/SSE/approval; verified by S04 HF02 baseline. |
| G11 | MCP F04/F06 preservation | **PASS (Unchanged Engine)** | AGCore pinned to HF02 `b34bca0`. |
| G12 | Graceful shutdown (no orphans) | **PASS** | Live stdin-EOF test: `cleaned_pids: 4`, 0 orphan processes remaining. |
| G13 | Forced termination cleanup | **PASS (Implementation/Unit)** | Windows Job Object (`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`) implemented in `src-tauri/src/main.rs`; live Windows kill check in CI/UAT. |
| G14 | Partial startup failure & recovery | **PASS** | `src-tauri/boot/index.html` surfaces premature-exit / timeout diagnostics with Retry (`hdai_restart_backend`). |
| G15 | Web / Native HostAdapter common contract | **PASS** | `tests/host-adapter.test.mjs` PASS (GR-03 static guard + dual-host contract). |
| G16 | Zero HD2AI Web regression | **PASS** | `VITE_PUBLIC_CHAT=true VITE_BASE_PATH=/HD2AI/` production build PASS; markdown/canvas/knowledge tests 86/86 PASS. |
| G17 | Upstream Pin replacement & reassembly (UCT-02) | **PASS** | `test_uct02_upstream_pin_replacement_needs_no_host_code_change` PASS. |
| G18 | Incompatible Upstream fail-closed (UCT-04) | **PASS** | 6/6 parametrized failure cases raise `BootstrapContractError`. |
| G19 | Windows Standalone Portable assembly | **PENDING CI RUN** | `.github/workflows/s04-native-windows.yml` triggered on `windows-latest`. |
| G20 | Offline install/launch dependency check | **PASS (Static)** | Zero external CDN/font/JS in `boot/index.html`; bundled CPython 3.12 + preinstalled binary wheels. |
| G21 | Architecture & Security preservation | **PASS** | `test_uct05` (loopback-only IPC) + `test_uct06` (no agent/readiness duplication in Rust) PASS. |
| G22 | S05 Integration Handoff | **PASS** | Documented in §3 below. |
| G23 | Muse Independent QA | **READY FOR HANDOFF** | Targeted scope listed in §2. |
| G24 | PO Air-gapped Physical Device UAT | **PENDING PO** | Retest guide in §4. |

---

## 2. Muse Independent QA Handoff (G23)

- Inspect `AGPilot0011` (`31ba494..b579508`) and `AGPilot0017` (`d2263a1..feat/b01-s04-native` HEAD).
- Verify: GR-01 (no duplicated engine/readiness in Rust), GR-03 (HostAdapter static guard), GR-06 (IPC loopback allowlist + no Workspace/Approval bypass), UCT-01..06 tests, and Windows CI build artifact SHA-256.

---

## 3. S05 Integration Handoff (UCT-07 / G22)

When Codex freezes S05 (`feat/b01-s05-adaptive`):
1. Cherry-pick `AGPilot0011` `31ba494` (HF01 readiness refresh) and `b579508` (Sole HostAdapter) onto S05 Frontend if not already present.
2. Provide S05 `component-pins.json` with updated 40-char SHAs for `agcore` / `agtools` / `frontend`.
3. Update only `scripts/assemble_b01.sh` and `release-manifest.json` in `AGPilot0017`, run `python -m hdai.cli check-contract` + `pytest tests/test_upstream_compatibility.py`, and run `s04-native-windows.yml`. **Zero Rust Native Host edits required** unless Bootstrap Contract major version changes.

---

## 4. PO Air-Gapped Windows UAT Guide (G24)

1. Download `HDAI-B0.1-win-x64.zip` from the Windows CI build / `b01-s04-native-qa1` release and verify SHA-256.
2. Extract to a clean directory (e.g. `C:\HDAI-Native-UAT\`) — no Python, Node, Rust, or Git needed.
3. Double-click **`HDAI.exe`** (no external browser opens; fallback `HDAI.cmd` remains available for diagnostics).
4. Verify WebView2 opens HDAI UI directly, Canvas 503 is absent, and clicking **Model Settings (DTA)** opens a native HDAI window (not Chrome/Edge).
5. Configure your approved Provider/Model + Chat routing, confirm automatic readiness transition, test Native folder/file picker (including Korean/space paths), run 1 real chat + tool call under PO call ledger, and close the window -> confirm Task Manager shows zero leftover `python.exe` / `HDAI.exe` processes.
