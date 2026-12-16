# HF03 CLOSE-01 — Engineering Closure (Claude self-audit)

> Engineering self-audit by Claude. **Not independent QA.** Formal acceptance, main merge, RC2 promotion and production deployment: **HOLD** (Human PO approval).

## 1. Verdict · baseline · candidate · pins

- **Engineering verdict: CONDITIONAL ACCEPT**
- Gate A (pins and dispositions): PASS · Gate B (P0/P1 resolved): PASS · Gate C (0 new failures): PASS · Gate D (single candidate, hashes match, PO checklist): PASS
- Baseline: `b01-s05-native-uat-hf03-qa1` (Desktop 6fcf34d) — tag, assets and checksums unchanged
- Candidate: **`b01-s05-native-uat-hf03-qa2`** (prerelease, Desktop `092fd811e9e055932e3c4eb75563477d26b69349`)
- Branch (all repos): `fix/b01-s05-agentic-uat-hf03`

| Component | HF03 QA1 | HF03 QA2 | Change |
|---|---|---|---|
| AGCore | f3783ad8a0342a09314aaeab275324e0fafff38b | **bc59460eaa36c8202242c65ab980039c555ecc2e** | F01 F02 F04 F05 F06 Q11 |
| FE | 8f897ed3f1081638d088d46ebcdaaf3af5f8be95 | **da712e7eabb3dfef937e25634428a525798f19d4** | F01 F03 F04 F06 |
| Desktop | 6fcf34d852ad44ac1a2e385258f43aa29be92a45 | **092fd811e9e055932e3c4eb75563477d26b69349** | pins only (src-tauri diff 0) |
| AGTools / Gateway / DTA / inference / MCPilot | 33561cd / 31b9de9 / ed8dfdc / 70eb0c3 / 580b088 | same | none |

Conditions for final acceptance:
1. Independent delta QA (Muse) of the QA1 → QA2 diff.
2. H11 remains **UNVERIFIED**: no Muse QA5 or HF03 report was received.
3. Windows GUI and live provider: Human PO UAT.

## 2. Dispositions (summary — full evidence in HF03_CLOSE01_FINDINGS.md/.json)

| ID | Disposition | Residual risk |
|---|---|---|
| F01 (P1) | CONFIRMED → FIXED: an applied decision is recorded by approval_id. One absolute deadline (20 s POST + 10 s read) with cancellation; outcomes are applied / pending / conflict / unknown; the decision is never re-sent. The live, restored and child-run cards share this path. | An approval made on an older server that keeps no record reads as "unknown" (safe direction). |
| F02 (P2) | CONFIRMED → FIXED: the catalogue uses the same Library + Workspace rules and scoped skills as a run (rule_denied). | Per-turn exposure (context budget, discovery) may differ, as stated in the catalogue (`per_turn_exposure: may_differ`). |
| F03 (P1) | CONFIRMED → FIXED: support follows handler.kind/target/category. /remember /memory /rules /hooks /mcp /verify /learn /canvas are refused with a reason instead of being sent as text. The workflow name branch is removed. | Those commands remain unimplemented in this app; they are disabled with a reason. |
| F04 (P2) | CONFIRMED → FIXED: the skill identity is the runtime checksum; name conflicts and invalid Workspace skills are shown. | — |
| F05 (P1) | CONFIRMED → FIXED: claims are matched by Workspace-relative path; ambiguous cases are "확인 불가". | A tool that reports neither a path nor a name in its result or arguments can confirm at most one claim. |
| F06 (P1) | CONFIRMED → FIXED: the catalogue state is ok / partial / unavailable; FE error + retry; another scope's catalogue is cleared; an empty answer is no longer "loading". | — |
| Q07 | VERIFIED (package): the Windows zip ships the da712e7 FE build; the exe is QA3. | Windows GUI NOT RUN |
| Q08 | VERIFIED: Desktop dynamic port (packaged E2E 18822), Server 127.0.0.1:8006, admin URL kept. | Non-loopback or Docker-service AGTools: unsupported by the existing SSRF contract → NOT RUN; such a sync failure now shows as a partial catalogue. |
| Q09 | VERIFIED (contract) | Live reopen/backfill NOT RUN |
| Q10 | VERIFIED (package + catalogue) | Native file dialog NOT RUN |
| Q11 | CONFIRMED → FIXED (unbound preview fails closed); added, edited and deleted reference files and >800 characters verified | — |
| Q12 | H11 **UNVERIFIED** | Pending the Muse report |
| Q13 | NOT MEASURED (no live trace); no product change | — |

Persona: a run uses the AGCore persona (FE default, the exact WO text). A Gateway route persona, if configured, is a separate layer. PO guidance: keep the Gateway route persona empty or consistent with the FE persona (no code change).

## 3. Tests — before → after (actual)

| Check | HF03 QA1 | HF03 QA2 |
|---|---|---|
| New AGCore CLOSE-01 tests (13) | 13 FAIL | 13 PASS |
| New FE CLOSE-01 tests (10) + stricter HF03 U08 | 11 FAIL | 11 PASS |
| CLOSE-03 (close03 + fix11) | 30/30 | 30/30 |
| CLOSE-04 | 13/13 | 13/13 |
| HF02 | 13/13 | 13/13 |
| HF03 (AGCore 14 + FE 15 = 29) | 29/29 | 29/29 |
| AGCore full suite | 139 failing IDs | 1101 passed; **the same 139 IDs, 0 new, 0 fixed** |
| FE all files | 55 failing IDs | **the same 55 IDs, 0 new** (189 pass incl. new 10) |
| FE tsc -b / vite build | clean / OK | clean / OK |
| Desktop | 63 / 1 (DTA pin, pre-existing) | 63 / 1 (same) |
| macOS package smoke | 58/58 | 58/58 |
| Packaged product E2E | 28/28 | 33/33 (adds F06/F04/F02) |
| Server package | health 200, unauth 401 | health 200, unauth 401 ×4 |
| Required suites skipped | 0 | 0 |

NOT RUN: Windows GUI, Linux hosts, live provider, Muse independent QA, Q13 live trace. External provider calls: 0.

## 4. Release · SSoT · hashes

- Release: https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-s05-native-uat-hf03-qa2 (prerelease, target 092fd81)
- `RELEASE_MANIFEST_QA2.json`, `component-pins-qa2.json`, `CHECKSUMS_QA2.sha256`, `HF03_CLOSE01_VERIFICATION_METRICS.json` (this folder; QA1 files unchanged)

## 5. One PO next action

**Request an independent delta check (Muse) of HF03 QA1 → QA2** using `MUSE_HF03_CLOSE01_DELTA_HANDOFF.md`, including H11, which is still UNVERIFIED. Human PO UAT (`PO_HF03_QA2_UAT_CHECKLIST.md`) follows that result.
