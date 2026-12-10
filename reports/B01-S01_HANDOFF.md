# B01-S01 Session Handoff (2026-12-10)

State after PO DECISION — S01 Consolidation. **Checkpoint 1 HOLD.** No main merge, no S02.

## Final SHAs
| Repo | Branch | SHA | State |
|---|---|---|---|
| AGPilot0017 (Desktop) | `feat/b01-s01-windows` | `27c79d2` | pins SSoT `scripts/assemble_b01.sh`; packer `scripts/pack_b01_portable.py` |
| AGPilot0005 (AGCore) | `feat/b01-s01` | `403bb8b` | HF02-R1 final (fail-closed readiness) |
| AGPilot0006 (AGTools) | `feat/r36-pre` | `a3fa49a` | frozen |
| CDXPilot0007 (DTA) | `feat/b01-net01` | `d3838bb` | frozen, tag `b01-network-freeze` |
| AGPilot0010 (Gateway, server) | `fix/b01-uat-hf03.1` | `70eb0c3` | frozen, deployed; `ENGINE_SHA` = `70eb0c3` |
| AGPilot0011 (Frontend) | `feat/b01-s01` | `705e8aa` | frozen |
| Research-Hub | `feat/b01-s01` | this commit | reports + evidence |

## Deliverables (build Mac, not uploaded)
`~/AGWS/HDAI-R36-PRE/AGPilot0017/dist/portable/` — `HDAI-B0.1-{win-x64,macos-arm64,linux-x64,linux-arm64}.zip`, `SHA256SUMS`, `pack-summary.json`.
Python runtime: python-build-standalone `20261208` (CPython 3.12.16). Build cache: `~/AGWS/HDAI-R36-PRE/.pack01-cache`.

## Verification status (reuse; do not re-run)
- macOS arm64: VERIFIED — smoke 52/52, mock E2E 21/21, browser 24/24 (`evidence/b01-pack01/`).
- Windows x64, Linux x64, Linux arm64: static checks PASS, runtime **NOT VERIFIED**.
- macOS x64: **BLOCKED** (onnxruntime 1.32.0 / pymupdf 2.2 no x86_64 wheel), carried over.

## Documents
- `reports/WO-B01-S01-PACK01_REPORT.md` — PACK01 QA report.
- `reports/WO-B01-INT04-HF02-R1_FINAL_REPORT.md` — HF02-R1 final.
- `reports/B01-PACK01_BASELINE.md` — pins (consolidated).
- `TODO.md` — open PO items.

## Open PO items
1. Windows / Linux runtime verification on real hosts (`README-PORTABLE.md`).
2. macOS x64 decision (unsupported vs. separate lock + requalification).
3. UAT, then S01 close / S02 start / main merge.
4. Embedding Profile → S03.

## Rules for the next session
- One work order → one session (S01 had a duplicate HF02-R1 run across two sessions).
- Do not touch the user's running `AGPilot0017/dist/HDAI.app` (ports 8767, 8780–8782).
- Frozen repos above: no source changes. No real provider calls.
