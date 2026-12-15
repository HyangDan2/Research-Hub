# D-02 — UAT HF02 Design & Acceptance Contract (Rev.02 — CLOSE-01)

- **Work Order**: `WO-B01-S05-UAT-HF02 — REV.01 FINAL` + `WO-B01-S05-UAT-HF02-CLOSE-01`
- **Candidate**: `b01-s05-native-uat-hf02-qa2`
- **Architecture Constitution**: Sole AgentRunner, Sole LangGraph Runtime, UnifiedToolRegistry, OmniToolRuntime, Propose -> Validate -> Execute, EvidenceTracker, Sole Delivery Gate, Canonical Error Contract, Fail-closed Security, Sole Frontend HostAdapter, One Engine Multiple Hosts.

## 1. FIX-01 — Actual Windows Native Build Provenance

- Built via existing approved unmodified workflow `s04-native-windows.yml` (`workflow_dispatch` on `fix/b01-s05-agentic-uat-hf02`, Run `49514703999`, runner `windows-latest`).
- Source SHA: `00cb0825f0644e283e5793dea9723b0920858b83`.
- Compiled PE binary: `HDAI.exe` (`8,310,272` bytes, SHA-256 `b2e8b4f3c48878f20e999d2e9381429bd914475f6a2ac1f97a5bd932551a1ca8`).
- Verified embedded symbols/strings inside packaged `HDAI.exe`: `hdai_pick_folder`, `hdai_pick_files`, `hdai_read_staged_file_chunk`, `hdai_release_staged_file`, `http://localhost:*`, `http://127.0.0.1:*`, `Native file handle scope mismatch`. Old single-shot `hdai_read_staged_file` is absent.

## 2. FIX-02 — Native Attachment Handle Security (`src-tauri/src/main.rs`)

- **CSPRNG Identity**: 256-bit OS CSPRNG via `getrandom::fill` (`nfh_<64-hex>`).
- **Scope & Session Binding**: `hdai_pick_files` requires non-empty `session_id` (and binds optional `workspace_id`). Any cross-session or cross-workspace read attempt immediately revokes the handle and fails closed.
- **Single-use & TTL**: 5-minute TTL (`STAGED_HANDLE_TTL_SECS = 300`); strict sequential `next_offset` progression; auto-removed on EOF, error, or explicit `hdai_release_staged_file`.
- **File Swap & Path Tamper Guard**: Captures `fs::canonicalize`, rejects symlinks at pick and read time, snapshots file identity (`(dev, ino)` on Unix; `(creation_time, last_write_time, file_size)` on Windows) + `mtime` + `len <= 50 MiB`, and revokes the handle on any post-selection modification or swap.

## 3. FIX-03 — Bounded Chunked Attachment Transport

- Legacy Base64 attachment path (`item.data` / `base64ToUint8Array`) is **completely removed** from `TauriHostAdapter.pickFiles()`.
- Single-shot full-file IPC response (`hdai_read_staged_file`) is replaced by `hdai_read_staged_file_chunk` with `MAX_STAGED_CHUNK_BYTES = 1 MiB` (`1,048,576` bytes) executed off the Tauri async runtime via `spawn_blocking`.
- Frontend `TauriHostAdapter.pickFiles()` streams <= 1 MiB chunks, yields between chunks to keep UI responsive, guarantees handle release via `finally { hdai_release_staged_file }`, and passes the assembled `File[]` to the existing authenticated AGCore attachment upload endpoint (zero new file service or generic path API).

## 4. FIX-04 — Async UNC Bounded I/O (`app/workspace/rootfs.py`, `app/workspace/api.py`)

- **Bounded Pool & Pending Cap**: `_PROBE_MAX_WORKERS = 4`, `_PROBE_MAX_PENDING = 8` (`threading.BoundedSemaphore`); saturation fails fast with `root_probe_busy`.
- **Per-path Dedup & 5s Timeout**: `_INFLIGHT_PROBES` rejects duplicate probes (`root_probe_in_progress`); hanging mounts time out at 5s (`root_probe_timeout`).
- **Async Non-blocking**: `abounded_stat_probe()` uses `asyncio.wait_for(asyncio.wrap_future(fut), timeout=...)` so async callers never block the event loop; `async def upload_file` runs `get_workspace` via `run_in_threadpool`.
- **Bounded Resolve & Symlink Walk**: `_bounded_resolve_lenient()` protects UNC `Path.resolve()` calls and `_assert_no_symlink_components()` uses `bounded_stat_probe()`. Uncertain write outcomes retain `UNKNOWN` effect semantics with zero automatic retry.

## 5. Managed Authoring, Adaptive Activation & Recovery Freeze (WP-1 ~ WP-4)

- `.agcore/**` raw writes remain fail-closed (`ensure_agent_writable_path()`); managed tools (`project.memory_save`, `project.skill_draft_save`, `project.workflow_draft_save`) enforce `draft=True, active=False`, strip activation fields, block read-only children, and preserve tenant/workspace ACLs.
- S05 Adaptive is active by default on Desktop & Server (honoring explicit `0/false/no/off`); `ToolPolicyStore` v2 1-time idempotent migration preserves custom profiles and manual disables.
- HF01 Recovery Cycle & 11 PO UAT PASS items remain frozen and preserved.
