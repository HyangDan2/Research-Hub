# Muse Independent QA Handoff — `b01-s05-native-uat-hf02-qa1`

- **Work Order**: `WO-B01-S05-UAT-HF02 — REV.01 FINAL`
- **Target Candidate**: `b01-s05-native-uat-hf02-qa1`
- **Previous Audited Baseline**: `b01-s05-native-uat-hf01-qa1` (and `b01-s05-adaptive-rev01-qa3`)
- **Audit Mode**: **Diff-Focused Independent QA** (reuse prior S04/S05/HF01 evidence; audit HF02 diffs & safety gates only)

## 1. Exact Diff Scope (3 Modified Repositories)

| Repo | Base SHA (HF01) | Target SHA (HF02) | Focus Areas |
|---|---|---|---|
| `AGPilot0005` (AGCore) | `e1edf173ec5a2589ca233644f06e5bf1c5f29137` | `35410d99630aec2eb4f76d4c6383e0b3228c45db` | `rootfs.py` (Windows/UNC + 5s bounded probe), `tools.py` (`.agcore` block + guidance), `managed_authoring.py` (3 managed tools, draft-only, write side-effect), `delegation.py` (default enabled), `policy.py` (v2 1-time idempotent migration), `graph.py` (`raw.usage is None` refund) |
| `AGPilot0011` (Frontend) | `9a87b1b21839e9866de44cad53f85c0971a37307` | `53b12db29ab5ec421311c4154cddf67db6b76df6` | `hostAdapter.ts` (opaque handle + `hdai_read_staged_file` binary transport w/ fallback), `WorkspaceFolderDialog.tsx` (`withBusy` IPC error surfacing), `styles.css` (opaque `.modal-dialog` / `.sw-manager-modal`) |
| `AGPilot0017` (Desktop) | `4383f6c6df28fe31575d1d6dc45473879dc61c1a` | `a0a46b49f6b0fe05dab31376bb48712305461a82` | `supervisor.py` (`AGCORE_S05_ADAPTIVE_ENABLED=1` default), `src-tauri/src/main.rs` (`hdai_pick_folder` Result, opaque handle + `hdai_read_staged_file`), `capabilities/default.json` (`localhost:*`), `release-manifest.json` |

Unchanged / Frozen Pins: `AGPilot0006` (`33561cd8...`), `CDXPilot0007` (`ed8dfdc8...`), `AGPilot0010 Gateway` (`31b9de90...`), `AGPilot0010 Engine` (`70eb0c3c...`), `MCPilot0001` (`580b0882...`).

## 2. Engineering Evidence Provided (Do Not Promote to Muse Direct Execution)

- **AGCore pytest**: 53/53 PASS (`pytest -q tests/test_b01_s05*.py tests/test_b01_s04_native_hf01.py tests/test_b01_s04_authoring.py tests/test_b01_s04_control.py tests/test_b01_s04_hf02_mcp.py`, JUnit SHA-256 `2f6824c504a4bf8132c714b8f338fe6ed1076dd495eecfc8ae6f5f5e0aec41b1`).
- **Packaged macOS ARM64 Smoke**: 58/58 PASS (`4e3beccfb77922d7e198cae0a2accf70a6a0f95f96140aba92e8952ad602331e`).
- **Packaged Server Local Smoke**: 6/6 PASS (`6eb545eabb4cf19a77593106a717d2613b68d8cf24eb881e504efaf197c9fff7`).
- **Package Static Integrity**: All 5 archives CRC-verified with byte-identical `component-pins.json` (`f90a6c7d90f8607a7203acc5bfe9c410e8ea97858d4c41ad679dc7a196babbeb`).

## 3. Recommended Muse Diff-Audit Checks

1. Verify `ensure_agent_writable_path()` still fails-closed on `.agcore/**` for all generic file tools and that `managed_authoring.py` enforces `draft=True, active=False`, strips activation fields, blocks read-only child runs, and preserves tenant/workspace ACLs.
2. Verify `ToolPolicyStore._migrate_policy_once()` (`POLICY_MIGRATION_VERSION = 2`) is idempotent and does not overwrite custom profiles or re-add manually disabled tools.
3. Verify `src-tauri/src/main.rs` staged file handles are single-use, TTL-bounded, and reject arbitrary path reads; note `HDAI.exe` Windows runner rebuild status in `UAT_HF02_VERIFICATION_AND_CLOSURE.md`.
4. Verify byte-identical `component-pins.json` across SSoT, Release asset, and all 5 archives.
5. Verify HF01 Rollback Guard & Recovery Cycle remain intact with zero unauthorized Provider calls (`external_provider_calls = 0`).
