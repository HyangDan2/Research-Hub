# B01 PACK01 Baseline — Pinned SHAs

- Date: 2026-12-10 (WO-B01-NET-FREEZE-CORRECTION)
- Purpose: exact source SHAs the PACK01 packaging must use. Metadata only; nothing was rebuilt or retested for this record.
- Consolidated 2026-12-10 (PO DECISION — S01 Consolidation): `ENGINE_SHA` = `70eb0c3`, Python runtime = python-build-standalone `20261208`, PACK01 ZIPs final (Desktop `27c79d2`), macOS x64 BLOCKED (carried over). Report: `reports/WO-B01-S01-PACK01_REPORT.md`.

## Assembly source of truth
`HyangDan2/AGPilot0017` branch `feat/b01-s01-windows` @ `27c79d2` (PACK01 final; pins unchanged since `66dcb3e` except `ENGINE_SHA` in `51e3058`). `scripts/assemble_b01.sh` (macOS) holds the pins;
`scripts/pack_b01_portable.py` (all portable targets) parses the same file and refuses to build if `release-manifest.json` differs. `scripts/assemble_b01_windows.py` was retired in PACK01.
`feat/b01-s01` (`84203d5`, macOS-only history) is an ancestor of this branch.

| Component | Repository | Pinned SHA | Source |
|---|---|---|---|
| AGCore | `HyangDan2/AGPilot0005` (`feat/b01-s01`) | `403bb8b5c6b38028a606dc38f5b3c52bf859966a` | `AGCORE_SHA` (HF02-R1 Final, fail-closed readiness; was `6eed7e5`) |
| AGTools | `HyangDan2/AGPilot0006` | `a3fa49a599d915537d034466668e16b3a4ea2f0f` | `AGTOOLS_SHA` |
| **DTA** | `HyangDan2/CDXPilot0007` (`feat/b01-net01`) | **`d3838bbf884bda04e66be828f042a0d3f20430b6`** | `DTA_SHA`; tag `b01-network-freeze` |
| Inference engine | `HyangDan2/AGPilot0010` `packages/hd2_inference_engine` | `70eb0c3cfa58f9022e55cc5fd7899b159d7d94a7` | `ENGINE_SHA` (PO decision; was `5806381`, identical package tree `3245bcb`) |
| HD2AI Frontend | `HyangDan2/AGPilot0011` | `705e8aa66d4d5052dfac041b6ba0dbb50c19b6a6` | `FRONTEND_SHA` |
| Shared AI Gateway (server, not bundled) | `HyangDan2/AGPilot0010` | `70eb0c3cfa58f9022e55cc5fd7899b159d7d94a7` | deployed `releases/b01-70eb0c3`; tag `b01-network-freeze` |

## Pin consistency check
| Check | Result |
|---|---|
| macOS `assemble_b01.sh` DTA pin (`feat/b01-s01`, `feat/b01-s01-windows`) | `d3838bb` on both — consistent |
| Portable packer (`pack_b01_portable.py`) | parses `assemble_b01.sh` — one pin set for win-x64, macos-arm64, linux-x64, linux-arm64 |
| Windows runtime lock `runtime/python-runtime.windows.lock` | derived from `CDXPilot0007@d3838bb requirements-desktop-windows.lock` — consistent |
| DTA freeze tag | `b01-network-freeze` → `d3838bb` (corrected from `bbc97e8`) |
| Engine pin vs frozen Gateway | `packages/hd2_inference_engine` pinned at `70eb0c3` = frozen Gateway; tree identical to `5806381` (tree `3245bcb`) — consistent |
| AGCore pin: `assemble_b01.sh` = `release-manifest.json` | `403bb8b` both — consistent |
| `AGPilot0017 main` (`1a5263f`, B0.1 release) | still pins DTA `bbc97e8` — legacy B0.1 baseline, **not** a B01 assembly source; unchanged |

## Runtime (PO decision)
| Item | Value |
|---|---|
| Python runtime | python-build-standalone `20261208`, CPython 3.12.16 `install_only_stripped` (sha256 per target in each package's `assembly-provenance.json`) |
| `20261201` hashes from the preliminary check | not used |
| macOS x64 | BLOCKED — `onnxruntime==1.32.0`, `pymupdf==2.2` have no macOS x86_64 wheel; carried over |

## Notes
- Older reports that list DTA `bbc97e8` (R3.6 / B0.1 / S01 closure, HF02 "assembly DTA pin `bbc97e8`") describe the state at their own date,
  before the NET01 pins were applied to the assembly. They are historical and were not edited.
- Checkpoint 1 remains HOLD.
