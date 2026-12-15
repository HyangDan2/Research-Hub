# Muse Independent QA Handoff — `b01-s05-native-uat-hf02-qa2`

- **Work Order**: `WO-B01-S05-UAT-HF02 — REV.01 FINAL` + `WO-B01-S05-UAT-HF02-CLOSE-01`
- **Target Candidate**: `b01-s05-native-uat-hf02-qa2`
- **Audit Mode**: **Diff-Focused Independent QA** (reuse prior S04/S05/HF01 evidence; audit HF02 + CLOSE-01 diffs & binary provenance)

## 1. Exact Diff Scope (3 Modified Repositories vs HF01 Baseline)

| Repo | HF01 Base SHA | HF02-QA2 Target SHA | Key Audit Focus |
|---|---|---|---|
| `AGPilot0005` (AGCore) | `e1edf173ec5a2589ca233644f06e5bf1c5f29137` | `2c31ef460f9451be7857f5cef1edd9c98f88b9f1` | FIX-04 (`rootfs.py` `abounded_stat_probe`, `_PROBE_SEMAPHORE`, `_bounded_resolve_lenient`; `api.py` `run_in_threadpool`); WP-1 (`managed_authoring.py`, `.agcore` raw block); WP-2 (`delegation.py`, `policy.py` v2 migration, `graph.py` usage refund) |
| `AGPilot0011` (Frontend) | `9a87b1b21839e9866de44cad53f85c0971a37307` | `5f4baf5ff20363b1beb62c50b48697bdff139892` | FIX-02/03 (`hostAdapter.ts` legacy Base64 removed, session-bound 1 MiB chunked `hdai_read_staged_file_chunk` + `hdai_release_staged_file`; `App.tsx` sessionId/workspaceId); `WorkspaceFolderDialog.tsx` error surfacing; `styles.css` opaque modal |
| `AGPilot0017` (Desktop) | `4383f6c6df28fe31575d1d6dc45473879dc61c1a` | `00cb0825f0644e283e5793dea9723b0920858b83` | FIX-01/02/03 (`src-tauri/src/main.rs` CSPRNG `getrandom`, session binding, file-swap/symlink guard, 1 MiB chunked IPC, 9 Rust tests; `capabilities/default.json` `localhost:*`; `supervisor.py` adaptive default; `tests/test_upstream_compatibility.py` loopback UCT05) |

## 2. Engineering & CI Evidence Provided

- **Windows CI (`s04-native-windows`, Run `49514703999` on `windows-latest`)**: Rust 9/9 PASS + `cargo build --release` + Python UCT 18/18 PASS. Compiled `HDAI.exe` SHA-256 `b2e8b4f3c48878f20e999d2e9381429bd914475f6a2ac1f97a5bd932551a1ca8` (`8,310,272` bytes).
- **AGCore pytest**: 56/56 PASS (`876521f5a02fa50076991f73f4a78cb9c25aebc46931ad0830b53879c6b742b8`).
- **Packaged macOS ARM64 Smoke**: 58/58 PASS (`b3be667636232ccddfd092b989192b867d56d35338cfc4b41878662c665ecf5f`).
- **Packaged Server Local Smoke**: 6/6 PASS (`6eb545eabb4cf19a77593106a717d2613b68d8cf24eb881e504efaf197c9fff7`).
- **Static Integrity & Binary Provenance**: 5/5 PASS (`pins_sha256 = 09d35a323df88ab219cfaab61ef263ee71b4f93fddce9bc33a2068bff697c357`).

## 3. Recommended Muse Diff-Audit Checks

1. Verify `HDAI-B0.1-win-x64.zip` embeds the newly compiled `HDAI.exe` (`b2e8b4f3...`) containing `hdai_read_staged_file_chunk`, `hdai_release_staged_file`, and `http://localhost:*` (not legacy `hdai_read_staged_file` or Base64).
2. Verify FIX-02/03 security invariants in `src-tauri/src/main.rs` and `hostAdapter.ts`: 256-bit CSPRNG handle, session/workspace scope binding with immediate revocation, symlink/file-swap detection, <= 1 MiB chunk bound, zero Base64 attachment fallback.
3. Verify FIX-04 in `app/workspace/rootfs.py`: non-blocking `abounded_stat_probe()`, bounded pending semaphore, UNC bounded `Path.resolve()`, and 5s timeout.
4. Verify WP-1/WP-2 safety gates (`.agcore/**` raw write block, `draft=True/active=False`, v2 policy migration preserving custom/manual disables) and byte-identical `component-pins.json` across SSoT, Release, and all 5 archives.
