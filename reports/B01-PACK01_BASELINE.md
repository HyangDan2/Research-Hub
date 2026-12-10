# B01 PACK01 Baseline — Pinned SHAs

- Date: 2026-12-10 (WO-B01-NET-FREEZE-CORRECTION)
- Purpose: exact source SHAs the PACK01 packaging must use. Metadata only; nothing was rebuilt or retested for this record.

## Assembly source of truth
`HyangDan2/AGPilot0017` branch `feat/b01-s01-windows` @ `66dcb3e9328322cd0d992afc340ec7b727a1a3f6` (HF02-R1 Final; was `0e63dbd`). `scripts/assemble_b01.sh` (macOS) holds the pins;
`scripts/assemble_b01_windows.py` (Windows) parses the same file, so macOS and Windows share one pin set.
`feat/b01-s01` (`84203d5`, macOS-only history) is an ancestor of this branch.

| Component | Repository | Pinned SHA | Source |
|---|---|---|---|
| AGCore | `HyangDan2/AGPilot0005` (`feat/b01-s01`) | `403bb8b5c6b38028a606dc38f5b3c52bf859966a` | `AGCORE_SHA` (HF02-R1 Final, fail-closed readiness; was `6eed7e5`) |
| AGTools | `HyangDan2/AGPilot0006` | `a3fa49a599d915537d034466668e16b3a4ea2f0f` | `AGTOOLS_SHA` |
| **DTA** | `HyangDan2/CDXPilot0007` (`feat/b01-net01`) | **`d3838bbf884bda04e66be828f042a0d3f20430b6`** | `DTA_SHA`; tag `b01-network-freeze` |
| Inference engine | `HyangDan2/AGPilot0010` `packages/hd2_inference_engine` | `5806381939592b0ec5d2ae85fb20d381d8b4dd26` | `ENGINE_SHA` |
| HD2AI Frontend | `HyangDan2/AGPilot0011` | `705e8aa66d4d5052dfac041b6ba0dbb50c19b6a6` | `FRONTEND_SHA` |
| Shared AI Gateway (server, not bundled) | `HyangDan2/AGPilot0010` | `70eb0c3cfa58f9022e55cc5fd7899b159d7d94a7` | deployed `releases/b01-70eb0c3`; tag `b01-network-freeze` |

## Pin consistency check
| Check | Result |
|---|---|
| macOS `assemble_b01.sh` DTA pin (`feat/b01-s01`, `feat/b01-s01-windows`) | `d3838bb` on both — consistent |
| Windows assembler | parses `assemble_b01.sh` — same pins as macOS |
| Windows runtime lock `runtime/python-runtime.windows.lock` | derived from `CDXPilot0007@d3838bb requirements-desktop-windows.lock` — consistent |
| DTA freeze tag | `b01-network-freeze` → `d3838bb` (corrected from `bbc97e8`) |
| Engine pin vs frozen Gateway | `packages/hd2_inference_engine` tree identical at `5806381` and `70eb0c3` (tree `3245bcb`) — consistent |
| AGCore pin: `assemble_b01.sh` = `release-manifest.json` | `403bb8b` both — consistent |
| `AGPilot0017 main` (`1a5263f`, B0.1 release) | still pins DTA `bbc97e8` — legacy B0.1 baseline, **not** a B01 assembly source; unchanged |

## Notes
- Older reports that list DTA `bbc97e8` (R3.6 / B0.1 / S01 closure, HF02 "assembly DTA pin `bbc97e8`") describe the state at their own date,
  before the NET01 pins were applied to the assembly. They are historical and were not edited.
- Checkpoint 1 remains HOLD.
