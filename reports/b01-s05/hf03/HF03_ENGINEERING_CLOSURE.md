# HF03 Engineering Closure — `b01-s05-native-uat-hf03-qa1`

- **Work Order**: WO-B01-S05-UAT-HF03-PRODUCT-CLOSURE REV.01 FINAL
- **Baseline**: QA5 `b01-s05-native-uat-hf02-qa5` (preserved; QA1~QA5 untouched)
- **Engineering verdict**: **CONDITIONAL ACCEPT**
  - Open confirmed P0/P1: 0.
  - Required regressions pass.
  - NOT RUN is limited to environment constraints: Windows GUI on real hardware, and Live Provider.
- **Self-audit notice**: this is Claude's engineering self-audit. It does not replace the Muse independent QA.
- **HOLD**: Main merge, RC2 promotion, S05 final acceptance and Production deployment stay on HOLD until the Human PO approves.
- **External provider calls**: 0. No paid runner, no new paid API, no widened permissions, no approval bypass flag.

## 1. Source pins (full SHA)

| Repo | QA5 baseline | HF03 final | Branch (pushed; main untouched) |
|---|---|---|---|
| AGPilot0005 AGCore | `e2e011cb7fd7e0955b5f59be9146802ba27a1ef4` | `f3783ad8a0342a09314aaeab275324e0fafff38b` | `fix/b01-s05-agentic-uat-hf03` |
| AGPilot0011 Frontend | `5ab538048ba6232f685a488d295db548572f9666` | `8f897ed3f1081638d088d46ebcdaaf3af5f8be95` | `fix/b01-s05-agentic-uat-hf03` |
| AGPilot0017 Desktop | `482df4211dbd14fdbdaac6ef518bcb900fc11dfa` | `6fcf34d852ad44ac1a2e385258f43aa29be92a45` | `fix/b01-s05-agentic-uat-hf03` (pins only) |

These pins are identical to QA5 (`component-pins.json`): Gateway, DTA, Desktop inference engine, MCPilot and AGTools.

`component-pins.json` SHA-256 is `8109ce85c442138fcb080428dc74b6214031c588fc6c39dc1282cf136d59ce9b`. The release asset, the SSoT copy and the copy inside the Server tarball are identical.

### Commit split (WP-A / WP-B / WP-C)

| WP | AGCore | Frontend |
|---|---|---|
| WP-A Runtime Catalogue / Command SSoT (U03/U11/H01/H06) | `3f19a5a`, `f3783ad` (X01) | `dc1445a` |
| WP-B Skill / Workflow / Attachment / Manager (U01/U02/U04/U05/U06/U07/H08) | `7d56385` | `507774c`, `c66eca9`, `8f897ed` (X02) |
| WP-C Context / Persona / Integrity (H02/H03/H04/H05/H07/H10/U08/H11) | `8284e47` | `07f20a7`, `4367d93` |

## 2. Actual diff (QA5 → HF03)

- AGCore: `app/` has 9 files changed, +375/−40:
  - `api/commands.py`
  - `api/agent.py`
  - `api/tools_admin.py`
  - `tools/policy.py`
  - `schemas/agent.py`
  - `runtime/runner.py`
  - `runtime/conversation_state.py`
  - `runtime/truthfulness.py`
  - `library/managed_authoring.py`

  It also adds 1 test file (`tests/test_b01_s05_uat_hf03.py`, 14 tests).
- Frontend: 17 files changed, +681/−290, including 3 new test files (15 tests). The new module is `src/persona.ts`. The static `AVAILABLE_TOOLS` list was removed.
- Desktop: only `scripts/assemble_b01.sh` and `release-manifest.json` changed (pins). The `src-tauri` diff is **0**.

## 3. Findings summary

The full table is in `HF03_FINDINGS_REGISTER.md/.json`.

| Disposition | Items |
|---|---|
| FIXED | U01–U08, U11, H01–H08, H10, X01, X02 |
| REGRESSION-GUARDED | U09 |
| NOT REPRODUCED (CODE) | U10 |
| NOT A DEFECT | H09; X03 (Desktop loopback identity model) |
| PARTIAL — **H11: DEFERRED TO MUSE HF03 DELTA QA** | H11 |

**H11.** The Muse QA5 report was not on any Research-Hub branch at Phase 00 or just before freeze. The fetch ran on 2026-12-16.

- Fixed: the residual risk that the activation preview was cut at 800 characters without saying so.
  - The preview is now a single snapshot checked against the approval checksum.
  - It carries a full file manifest (name, size and sha256 per file) and states the size of anything omitted.
  - If the snapshot does not match, it fails closed and shows "활성화되지 않습니다".
- Muse's confirmed findings are deferred to Delta QA.

**U11 ("23 tools missing").**

- The exact 23 names were not in the received evidence. The set was rebuilt from the QA5 packaged runtime inventory, without forcing it to 23.
- Root cause: the managed AGTools provider URL was hard-coded to `:8006`, while Desktop uses a dynamic port. The manifest sync failed, so 0 AGTools tools were available. In addition, `web.fetch` and `docx.*` were missing from admin-full.
- Fix:
  - AGCore follows the deployment address (`AGCORE_AGTOOLS_URL`, loopback only). An address the admin set is never replaced.
  - Policy migration v4 adds the 3 tools to the managed admin-full profile only. Tools a user removed stay removed.

**Catalogue result** (packaged macOS, through the shell):

| | QA5 | HF03 |
|---|---|---|
| General chat | 6 tools | 15 tools |
| Workspace chat | 24 tools | 33 tools |
| AGTools sync | failed (`:8006`) | OK (dynamic port) |

Every unavailable tool has a reason code. The count of unknown reasons is 0. See `HF03_CATALOGUE_RECONCILIATION.json`.

## 4. Architecture kept

- No new engine and no duplicate implementation.
- The FE consumes the existing `/api/v1/commands` registry. AGCore builds the catalogue from the same `OmniToolRuntime` it uses for runs.
- Approval:
  - Authority is unchanged. There is no bypass flag.
  - The 20-second client deadline only stops waiting. It never re-sends a decision.
  - A restored card reconciles against the server run state.
- Persona:
  - The persona is a fenced user preference inside a system message. It is capped at 2000 characters in the prompt and 4000 in the request; a longer request gets 422.
  - It is placed after the system rules and says it does not override safety, scope, approval or permission rules.
  - An existing user value is preserved. The setting is migrated only when it exactly matches the old default.
- Archive sync uses the existing WO-R34 `sync` contract. The 409 backfill path is unchanged.
- No user-data reset and no unauthorized migration. The only policy migration is v4, which adds tools to the managed profile and keeps custom denies.

## 5. Verification (measured)

| Area | Result | Evidence |
|---|---|---|
| Before/after | AGCore HF03 tests on QA5: 13 FAIL / 1 PASS (the pass is the guard that an offered continuation still continues). FE HF03 tests on QA5: 15 FAIL. On HF03: all 29 pass. | `HF03_VERIFICATION_METRICS.json` |
| CLOSE-03 (close03 + fix11) | 30/30 | JUnit `6bb76027…24e1` |
| CLOSE-04 | 13/13 | JUnit `c226cfe8…93ac` |
| HF02 | 13/13 | JUnit `22f6db34…43c5` |
| HF03 | 14/14 | JUnit `6af1d49d…9de` |
| AGCore full suite | 1088 passed / 76 failed / 63 errors. **0 new failures** against the 141-id QA5 baseline fingerprint. 2 baseline ids pass; they are timing-sensitive and not claimed as fixes. | metrics |
| FE suite | 179 pass / 55 fail. QA5 was 164 / 55, and per-file results are identical except the 3 new HF03 files. `tsc -b` is clean. | metrics |
| Desktop suite | 63 pass / 1 fail. The failure is pre-existing (`test_release_manifest_matches_assembly_pins`, DTA pin) and also fails on QA5. | metrics |
| Package integrity | `verify_pkgs`: ALL_OK. Component SHAs match, the AGCore/AGTools trees equal `git archive`, FE dist equals the build of `8f897ed`, and the HF03 markers are present. | `RELEASE_MANIFEST.json` |
| macOS packaged smoke | `smoke_b01` 58/58 | metrics |
| macOS packaged HF03 product E2E | 28/28 (details below) | metrics |
| Packaged UI check (browser pane) | Slash palette from the server registry; single attachment entry; Global/Workspace groups; 7 Global workflows in general chat; Manager has no per-character wrapping at 800 px or at the 720 px minimum. Found and fixed **X01** and **X02**. | metrics |
| Server package | health 200. Unauthenticated `POST /agent/runs`, `/workspaces`, `/agent/agents` and `/commands` all return **401**. | metrics |

The 28 product E2E checks cover:

- AGTools sync on the dynamic port.
- All 10 AGTools tools in general chat.
- `workspace.*` unavailable without a Workspace and available with one.
- `/skills` and `/workflows`.
- `dynamic.errors` reported.
- A persona over 4000 characters gets 422.
- The auth gate is the same for `/agent/agents` and `/commands`.

**Windows `HDAI.exe` reuse** (QA3 binary `9a9ed274…a693`). The code proof:

- `src-tauri/tauri.conf.json` sets `frontendDist="boot"`.
- `boot/index.html` (2569 B) only redirects to the shell's `uiUrl`.
- `hdai/shell.py` serves `HDAI_FRONTEND_DIR`, which `hdai/supervisor.py` sets to `components.frontend`.
- The `src-tauri` diff from QA5 is empty.

So the FE `dist` is loaded from outside the binary, and the HF03 FE ships in `app/components/frontend` of the zip.

## 6. Verified / Unverified

| Item | State |
|---|---|
| Code fixes U01–U08, U11, H01–H08, H10, X01, X02 | VERIFIED (unit, FE and before/after tests) |
| Catalogue and AGTools sync on the packaged macOS product | VERIFIED (actual package) |
| UI surfaces (slash, `+`, attachment, Manager layout) on the packaged UI | VERIFIED (browser pane, macOS package) |
| Persona reaching the model request | VERIFIED (HTTP run with a recording gateway; Fixture) — **live provider NOT RUN** |
| Archive sync on the main send path | VERIFIED (FE request contract) — **live long-conversation run NOT RUN** |
| Approval deadline and restored-card reconciliation | VERIFIED (FE harness + CLOSE-03 SSE contract) — **Windows GUI NOT RUN** |
| U10 duplicate reads, backend read and token measurement | **NOT MEASURED** (needs a live provider trace) |
| Windows GUI (native file dialog, IPC, 3 themes) | **NOT RUN** (environment) → PO UAT |
| Live Provider / small-context provider in real execution | **NOT RUN** (environment; no approval for new calls) → PO UAT |
| Linux packages runtime | BLOCKED (no host); archives verified |
| Muse QA5 findings | **H11: DEFERRED TO MUSE HF03 DELTA QA** |
| Independent QA | PENDING (Muse HF03 Delta QA) |

## 7. Residual risks

1. **Gateway route persona**:
   - The pinned Gateway, which was out of scope and kept unchanged, still prepends its route-configured persona as a system message before AGCore's messages.
   - The user persona is applied after it, as a lower-priority preference.
   - Delta QA and the PO should judge whether the Gateway route persona must be emptied in the deployment config. That is a config change, not code.
2. **Desktop auth model (X03)**:
   - On Desktop, a header-less loopback caller is the local user for every endpoint. This comes from `AGCORE_DEFAULT_SERVICE` and is unchanged.
   - Server mode refuses with 401, as verified on the package.
3. **U10**: not reproduced at code level. Observe it in a live trace during PO UAT.
4. **Muse QA5 findings** not received (H11).
5. **Pre-existing test debt**:
   - AGCore: 139 failing ids, all within the 141-id QA5 fingerprint.
   - FE: 55 failures, unchanged.
   - Desktop: 1 pre-existing failure.

   None of this debt is affected by HF03, and nothing was deleted or loosened.

## 8. Verdict

**CONDITIONAL ACCEPT**: there is a single candidate, `b01-s05-native-uat-hf03-qa1`. It goes to the Muse HF03 Delta QA, and the Human PO UAT follows.

## 9. Links

- Candidate (prerelease, target `6fcf34d852ad44ac1a2e385258f43aa29be92a45`): https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-s05-native-uat-hf03-qa1
- Branches (`fix/b01-s05-agentic-uat-hf03`): https://github.com/HyangDan2/AGPilot0005/tree/fix/b01-s05-agentic-uat-hf03 · https://github.com/HyangDan2/AGPilot0011/tree/fix/b01-s05-agentic-uat-hf03 · https://github.com/HyangDan2/AGPilot0017/tree/fix/b01-s05-agentic-uat-hf03
- Install: download `HDAI-B0.1-win-x64.zip` (Windows) or the platform zip, check against `SHA256SUMS`, unzip and start `HDAI.exe` / `HDAI-Start`. Server: `HD2AI-Server-B01-S05-NATIVE-UAT-HF03-QA1.tar.gz`.
- Remaining real UAT: `PO_HF03_UAT_CHECKLIST.md` (after Muse HF03 Delta QA).
