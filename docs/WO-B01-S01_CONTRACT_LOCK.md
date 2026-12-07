# WO-B01-S01 — Pre-Unit Contract Lock & Schema Gap Analysis

- **Date:** 2026-12-08
- **Branch:** `feat/b01-s01`
- **Baseline:** AGCore `e2cc8ad`, AGTools `a3fa49a` (frozen), HD2AI `83d4006`, AI Gateway `3b94659` (frozen), DTA `bbc97e8` (frozen)
- **Authority:** `WO-B01-S01`, `Design Review Amendment`, `Final Design Amendment & Execution Approval`

## 1. Existing Schema SSoT (AGCore `app/workspace/store.py` v2 → v3 Migration)

No duplicate tables (`workspaces`, `workspace_files`, `session_workspace_bindings`) are created. Existing tables remain SSoT:
- `workspace` (`storage_provider` ∈ `server_managed | server_mounted_folder | local_browser`)
- `workspace_file` (preserves `file_id`, `revision`, `content_hash`, `origin`, `rel_path`, `ext_mtime`, `deleted_at`)
  - **v3 Additive Migration:** `normalized_name TEXT` (NFC) and `casefold_name TEXT` (NFC + `.casefold()`), backfilled cleanly for all existing rows with zero ID/revision/binding loss, plus Partial Unique Index `uq_file_casefold_name ON workspace_file(workspace_id, IFNULL(parent_id, ''), casefold_name) WHERE deleted_at IS NULL` (for managed/active uniqueness while preserving original external filenames & `rel_path`).
- `workspace_file_revision` (composite PK `file_id, revision`, immutable revision blob keys)
- `conversation_workspace_binding` (composite PK `tenant_id, owner_id, service_id, conversation_id`; supports NULL `workspace_id` for normal sessions; zero arbitrary scope defaults)
- `workspace_conversation_ref`, `workspace_artifact_ref`, `workspace_event`, `workspace_watch_state`, `workspace_file_capture`

## 2. Reused Error & DTO Contract

- Reuse `WorkspaceErrorCode` (`app/workspace/contracts.py`) ↔ `hd2ai-shared/workspace-contract.ts`:
  - `REVISION_CONFLICT` (`409`) — internal concurrent CAS mismatch
  - `CONTENT_CONFLICT` (`409`) — external on-disk modification detected during Folder-backed Pre-write Validation (returns reconciled revision/state, never auto-overwrites)
  - `PATCH_CONFLICT` (`409`), `INVALID_PATH` (`400`), `WORKSPACE_CLOSED` (`409`), `PERMISSION_DENIED` (`403`), `NOT_FOUND` (`404`)
- No new Revision Conflict error hierarchy; no `meta_revision` unless proven necessary.

## 3. Storage Provider Lifecycle Contract (U1.1)

| Provider | Ownership | Close / Reopen | Disconnect | Delete |
| :--- | :--- | :--- | :--- | :--- |
| `server_managed` | AGCore managed blobs/dir | Supported (read-only while closed) | Disallowed or explicit close | Verified scope ownership + explicit confirmation; removes managed blobs & metadata |
| `server_mounted_folder` | External host folder (zero-copy) | Supported (inaccessible root auto-closes) | Removes DB metadata & index only; **0 host files altered/deleted** | Redirected to Disconnect semantics (never deletes host root) |
| `local_browser` | Browser FS Access API | Supported | Removes DB metadata & browser captures only | Removes DB metadata & captures only |

## 4. File-DB Atomicity & Folder-backed Pre-write Validation (U1.4)

### Managed Blob Storage
1. Write new content to AGCore-owned temp file → promote to target revision blob (`revision_N` never overwrites `revision_{N-1}`).
2. Execute SQLite CAS (`WHERE file_id=? AND workspace_id=? AND revision=? AND deleted_at IS NULL`).
3. Only after DB CAS commits is the new revision published; on CAS failure or DB error, remove only the newly staged uncommitted blob and preserve prior revision & bytes intact.

### Folder-backed Storage (`server_mounted_folder`)
Pre-write Validation inside `workspace_lock(workspace_id)` before any disk write:
1. Verify Workspace Scope & Allowed Root (`AllowedRootPolicy`).
2. Verify File Identity & resolved relative path (no traversal / symlink escape).
3. Verify `expected_revision` against DB `revision` → mismatch raises `REVISION_CONFLICT (409)`.
4. Check on-disk `stat (mtime, size)` fast-path AND verify actual on-disk SHA-256 `content_hash` against DB `content_hash` before any content overwrite:
   - If on-disk `content_hash != db.content_hash`: **refuse overwrite**, reconcile metadata in DB (advancing revision/hash/mtime/size), and return `CONTENT_CONFLICT (409)` with updated revision & state. Never auto-overwrite or blindly retry.
5. Write via AGCore-owned temp file (`.agcore-tmp-*`) + atomic `os.replace` only after all checks pass.
- **Explicit TOCTOU Boundary:** Because `workspace_lock` is process-local and OS filesystems do not provide cross-process SQLite+FS atomic transactions, an external process modifying the file in the microsecond window between Pre-write Hash Check and `os.replace` cannot be prevented by internal locks alone. AGCore documents this boundary explicitly and guarantees zero silent corruption within AGCore-managed concurrency.

## 5. Automated Fault Injection & Recovery Contract (U1.5)

- **Zero production mocks/test branches.** All 9 fault scenarios run in test harness via I/O boundary exception injection, monkeypatch, and real subprocess termination/restart:
  1. Temporary write interrupted mid-write (subprocess kill / injected I/O error)
  2. Blob staged, process terminated before DB commit
  3. Folder file replaced, process terminated before metadata commit
  4. Concurrent same-revision mutation conflict (strictly 1 winner, loser leaves bytes untouched)
  5. Disk Full (`OSError(ENOSPC)`)
  6. DB Write / Commit Failure (`sqlite3.OperationalError`)
  7. Workspace Root inaccessible on restart/mutation
  8. External process file modification before write
  9. Process terminated mid-`recover()`, then `recover()` re-run (idempotency verified)
- Every scenario asserts **post-failure DB + filesystem integrity**, not merely exception raising.
