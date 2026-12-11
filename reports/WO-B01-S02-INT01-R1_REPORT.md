# WO-B01-S02-INT01-R1 — Regression Correction & Final Integration Continuation

Date: 2026-12-11. Continues `reports/WO-B01-S02-INT01_REPORT.md` (STOP at RH `dabcf87`, kept unchanged plus a §7 link).

## 0. Final state
| Item | State |
|---|---|
| REG-01 | **CLOSED**: AGCore `fcf831e` |
| P-01 | **CLOSED**: Desktop `b6fd650` |
| S02 Final Integration | **Engineering Acceptance Candidate** |
| S02 Component | **RE-FROZEN**: tags `b01-s02-u26-freeze-v2` (AGCore `fcf831e`), `b01-s02-desktop-freeze` (Desktop `b6fd650`). No tag deleted or moved |
| PO UAT Environment | **READY (Desktop + Portable)**. Server candidate backend READY; **browser access BLOCKED** (§4.2) |
| S02 Formal Closure | PO PENDING |
| S03 Kickoff Proposal | **READY**: `reports/B01-S03_KICKOFF_PROPOSAL.md` |
| S03 Implementation | HOLD |

No real LLM or provider call was made. No main merge and no production deploy were done. The user's HDAI.app and its state, Pi Beta and Public, the shared Gateway and nginx were not changed.

## 1. WP-01A — REG-01 hotfix (AGCore `ff84c36` → `fcf831e`)
**Change.** `app/runtime/delivery_gate.py`, same-tool recovery path only.
- **The DC-02 content rule now applies only when the failed read is file-bound.** A read is file-bound when either:
  - the failed call named `path` / `file_id` / `file_ref` / `doc_id` / `document_id`, or
  - **the tool's own input schema declares one of these parameters.** This case is "required target missing", and DC-02 still applies to it.
- An unknown spec or schema counts as file-bound, so missing metadata never relaxes DC-02.
- **Targetless by schema** (a scoped search) is recovered only when **the same tool** completes with corrected arguments (existing RC-03 `_same_recovery_target`) **and** returns a non-empty tool result (`_has_result`).
- Cross-tool recovery (`_read_recovered`) is unchanged. It still needs file targets, so another tool never recovers a targetless failure.
- No runtime, call or argument is generated. The Sole AgentRunner and LangGraph R1 are unchanged.

| ID | Test | Result |
|---|---|---|
| REG-T01 | `test_r35_autonomous_agent.py::test_r35_lazy_skill_load_and_schema_validation_via_dispatcher` | **PASS** (was failing since `bdd66b8`) |
| REG-T02 | `test_reg_t02_targetless_search_corrected_retry_recovers` | PASS: completed; the invalid call never reached the backend |
| REG-T03 | `test_reg_t03a_retry_that_fails_again_stays_failed`, `test_reg_t03b_retry_without_a_tool_result_stays_failed` | PASS: `tool_failed_unrecovered` |
| REG-T04 | `test_reg_t04_file_target_tool_missing_target_keeps_dc02` (schema takes `path`; the call omitted it; the retry returns metadata only) | PASS: stays failed |
| REG-T05 | `test_reg_t05_unrelated_tool_success_is_not_recovery` | PASS: stays failed |
| REG-T06 | Existing DC-02 / U2.6 suites (`test_b01_s02_*`, `test_r35_autonomous_agent.py`) | 248 passed |
| REG-T07 | `test_reg_t07_r09_no_text_layer_contract_unchanged` | PASS: R-09 stays failed |
| REG-T08 | AGCore full suite on `fcf831e` | 956 passed / 51 failed / 167 skipped / 63 errors. **Failset identical to the 114 baseline by node ID**, and the FAILED/ERROR lines with reasons are identical to the Gate 1 (`673d311`) run |

**Mutation check.**
- Forcing `_has_result` to always be true makes REG-T03b fail.
- Forcing `_declares_file_target` to always be false makes REG-T04 fail.
- So the new guards are what the tests detect.

**Test hygiene finding.** The full suite rewrites the tracked `AGPilot0005/data/runtime_config.json` (adds a `portable` service entry). It was restored after each run and never committed. The INT01 run left it modified until this WO restored it.

## 2. WP-01B — Desktop pin (`cfe7eda` → `b6fd650`)
- **Changed files:** `scripts/assemble_b01.sh` and `release-manifest.json` only.
  - AGCore `fcf831e`, AGTools `320cd1d`, Frontend `497facc`.
  - DTA `d3838bb` and engine `70eb0c3` unchanged.
  - Release `B0.1-S02-INT01-R1`.
- **No overlay and no floating ref**: pins are full 40-character SHAs. No Desktop runtime code changed.
- **Runtime lock unchanged.** No dependency file (`requirements*.txt/lock`, `pyproject.toml`) changed between the S01 and S02 pins in AGCore or AGTools.
- **Desktop tests:** 50 passed, the same as before the change.

## 3. WP-01C — Final integration and re-freeze
| Check | Result |
|---|---|
| AGCore full suite (the only full run, on the final SHA) | failset == 114 (§1) |
| Affected runtime E2E on `fcf831e` (delivery-gate paths) | U2.3 15/15, U2.4 17/17, pre-gate 21/21, Gate 1 16/16 |
| Unaffected S02 E2E | reused from INT01: 136/136 on `ff84c36` (U2.1/U2.2/U2.5 do not touch the delivery gate) |
| Desktop route probe (real supervisor `b6fd650` → AGCore → DTA `d3838bb`) | 8/8 |
| Assembly `scripts/assemble_b01.sh` → `dist/candidate-s02/HDAI.app` | OK. Provenance SHAs = pins. `components/agcore`, `agtools`, `dta` are **file-identical to `git archive`** of `fcf831e`, `320cd1d`, `d3838bb` |
| Candidate bundle product smoke (`smoke_b01.py`, alternate ports, temp state) | **52/52** |
| Sole architecture | unchanged (INT01 §2); the change only touches the delivery verdict |
| Tags | `b01-s02-u26-freeze-v2` → `fcf831e`, `b01-s02-desktop-freeze` → `b6fd650`, pushed. Older tags untouched |

## 4. WP-02 — PO UAT environment
### 4.1 Desktop candidate: READY
- **Launcher.** `evidence/b01-s02/int01-r1/uat_desktop_stack.py`. It is detached and running.
  - It uses the real supervisor from the assembled bundle.
  - Fresh state at `.uat-s02/desktop-state`.
  - Ports: UI 18780, AGTools 18781, AGCore 18782, DTA 18767, usage meter 18768.
- **Route.** Frontend → AGCore → meter → DTA `d3838bb`. No shared Gateway.
- **Ledger.** Measure-only: caps 10^12, rate 0, ceiling USD 0.00.
- **HTTP 429.** The first 429 stops all further model calls.
- **Usage log.** Metadata only, no message bodies.
- **Tool policy.** `hdai-desktop` → `uat-no-web` (admin-full minus `web.search`, 34 tools).
- **Embedder.** Local Hash.
- **Status.**
  - UI 200.
  - `GET /api/v1/agent/status` → `ready:false / model_not_assigned`, which is expected until the PO registers the model and assigns the chat route in the DTA console.
  - No credential was entered or stored by engineering.
- **Restart.** It was paused once for the portable smoke (port 1878x conflict) and restarted. The no-web binding persisted.

### 4.2 Server candidate: backend READY, browser BLOCKED
- **Reused.** The existing isolated Pi transient units were reused, swapped by `evidence/b01-s02/int01-r1/pi_server_candidate_swap.py`. Each unit was recreated from its own unit file with only the code path and env file changed.
  - Gateway `70eb0c3`
  - AGTools `320cd1d`
  - AGCore `fcf831e`
- **Payload.** File hashes match the local `git archive` for all three: 596 / 147 / 59 files.
- **Venvs** reused; no dependency changes.
- **Rollback.** `sudo python3 /var/lib/hd2lab-int05-beta/unit-backup-int01-r1/swap.py --rollback`. The old dirs and unit files are kept.
- **Checks.**
  - AGCore health OK, `runtime_engine: langgraph_r1`.
  - `agent/status` → `ready:true`, route `hd2ai-beta` through the candidate Gateway (model already assigned in the candidate Gateway copy, rev 163).
  - Gateway `{"ready":true}`. AGTools up (401 without a token).
- **Production units untouched:** `hd2lab-agcore`, `-agcore-public`, `-agtools`, `-ai-gateway`, `-ai-gateway-loopback`, `nginx` keep the same state and MainPID (`evidence/.../pi/`).
- **BLOCKED.** The candidate is localhost-only and not behind nginx and SSO. Browser UAT needs an nginx location, which is a production configuration change outside this WO.
- **Credential note.** The candidate Gateway uses the existing server credential file (LoadCredential, read-only). No new key was entered.

### 4.3 Portable ZIPs (PACK01 pipeline reused, `dist/portable-s02/`)
| File | SHA256 | Static | Runtime |
|---|---|---|---|
| `HDAI-B0.1-macos-arm64.zip` | `9082483a8fe33142d4ff626286bfaed5157a3a96c1c73638b3dbe984b989b944` | PASS | **VERIFIED** (portable smoke 52/52) |
| `HDAI-B0.1-win-x64.zip` | `92469e2cde01ec218b28a346be4c705bda128de8874c3849ed7e65a046286ce8` | PASS | NOT VERIFIED |
| `HDAI-B0.1-linux-x64.zip` | `eee739161904d3ab71ea962a23225df1b67f4dbead92da016adf8d7a6af9df3a` | PASS | NOT VERIFIED |
| `HDAI-B0.1-linux-arm64.zip` | `e138f006c3890ea0e95c9b48a219bb6bf153b4af2db8335ee615579076650bee` | PASS | NOT VERIFIED |
| macOS x64 | — | — | BLOCKED (no x86_64 wheels; unchanged since PACK01) |

- **Static checks:** `SHA256SUMS` OK, ZIP CRC OK, `components/agcore|agtools|dta` = `git archive` of the pins, manifest release `B0.1-S02-INT01-R1` with the same SHAs.
- **Linux ZIPs unzipped on macOS:** they contain terminfo names that differ only in case (`2621a` / `2621A`) and collide on a case-insensitive filesystem. This is runtime data from python-build-standalone, the same as in PACK01, and harmless on Linux.
- **Not a release.** The ZIPs are not marked as a release or production artifact. The S01 ZIPs in `dist/portable/` are unchanged.

Guide and checklist: `reports/B01-S02_PO_UAT_GUIDE.md`. Manifest: `evidence/b01-s02/int01-r1/FINAL_COMPONENT_MANIFEST.json`.

## 5. WP-03 — S03 readiness
`reports/B01-S03_KICKOFF_PROPOSAL.md` covers:
- An audit of 12 items:
  - 5 IMPLEMENTED / VERIFIED
  - 3 PARTIAL
  - 3 MISSING (DTA embedding profile, AGCore `input_type`, attachment TTL/GC)
  - 1 DEFECTIVE (HF02-B3, dormant)
  - plus the new latent defect **D1**: AGTools attachment vectors have no model identity, and there is a per-batch hash fallback.
- Contract gaps G1–G7, units U3.0–U3.6 with acceptance criteria, the KPI and QA plan, direct-reading vs retrieval comparison, the freeze/unfreeze proposal (Gateway stays frozen; limited AGTools and DTA), PO decisions D-1..D-6 and the S03 Master WO draft.

No S03 code was written.

## 6. Remaining issues
- **Server candidate browser access:** BLOCKED (needs nginx approval).
- **NOT VERIFIED:** Windows and Linux portable runtimes, Windows budget lock, S8 vision, the UAT PDF defect, R-05 real-LLM reproduction.
- **R-09:** AS-IS.
- **Test hygiene:** the AGCore suite writes `data/runtime_config.json` (recommend fixing the test isolation in S03; it is not a product defect).
- **README:** `AGPilot0017/README.md` still lists old S01-era component SHAs. Out of P-01 scope (pins only); informational.

## 7. S02 Engineering verdict
**Engineering Acceptance Candidate.** All S02 contracts hold on the re-frozen components, and the regression found in INT01 is closed with tests. Formal Closure waits for PO UAT.


## Addendum (2026-12-12): WO-B01-S03 REV.01 §0 / §0.1
- The PO approved **S02 Engineering Closure**. S02 Engineering is CLOSED / FROZEN. S02 Formal Closure stays **PENDING the PO UAT**, which is no longer a precondition for S03.
- The S02 UAT candidate, portable ZIPs, state directory and freeze tags are preserved. S03 work does not change them.
- Server browser UAT: the nginx-location proposal in this report (WP-02) is **withdrawn**. Access is by SSH local port forwarding first, or an isolated candidate UI/proxy port. Production nginx, routes, SSO redirect URI and cookie path are not changed, and the auth contract is not bypassed. Status stays **BLOCKED** until a real path is verified.
- Desktop UAT evidence must record the Model ID and DTA chat route used.
- Portable status keeps Build, Static validation and Runtime verification apart (only macOS arm64 runtime-verified).
- The PASS evidence and NOT VERIFIED items above are unchanged. The UAT guide was updated accordingly (`reports/B01-S02_PO_UAT_GUIDE.md`).
