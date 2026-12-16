# WO-B01-S05-UAT-HF03-CLOSE-02 — Progress record (interim, not a closure)

Status: **IN PROGRESS — stopped for the 5-hour usage rule (84% at stop; WO limit 95%).**
No qa3 prerelease was created. No push, no tag, no merge. This is not an independent QA result.

## PO decisions applied
- D1 Allow: AGTools change (U03-c), committed on `fix/b01-s04-native-hf01` (worktree; original clone untouched).
- D3 Workspace only: authoring tools stay Workspace-only; the model is told why; FE offers "Workspace 열기".
- D4 needs_input + retry: an expired approval → `needs_input` (`termination_reason=approval_expired`), "다시 요청"
  re-validates and issues a new card (TTL 300 s unchanged); not failed, no `run.failed`, no ON_ERROR, not archived as failed.

## Local commits (not pushed)
| Repo | Branch | Base | Commit |
|---|---|---|---|
| AGCore (AGPilot0005) | fix/b01-s05-agentic-uat-hf03 | bc59460 (qa2) | e394df5 |
| FE (AGPilot0011) | fix/b01-s05-agentic-uat-hf03 | da712e7 (qa2) | d8854fe |
| AGTools (AGPilot0006-wt) | fix/b01-s04-native-hf01 | 33561cd (pin) | 50a0225 |
| Desktop (AGPilot0017) | — | 092fd81 | not changed yet (pins still qa2) |

## RED → GREEN (same test file bytes on both sides)
| Suite | sha256 | qa2 / pin | Candidate |
|---|---|---|---|
| AGCore `tests/test_b01_s05_uat_hf03_close02.py` + `_matrix.py` | 41a44962… / a0abc7e3… | 69 failed, 5 passed | 74 passed |
| FE `hd2ai-beta/tests/hf03-close02.test.mjs` | 4f3c4203… | 7 failed | 7 passed |
| AGTools `tests/test_semantic_index.py` (U03-c test added) | 59a15665… | new test failed, 5 passed | 6 passed |

The 5 AGCore tests passing on qa2 are the `404` rows of the U02-e matrix (qa2 already returned `not_found`).
They are regression guards, not RED evidence.

## Regression against the qa2 fingerprint (by test ID)
- AGCore full suite: 76 failed + 63 errors = 139 IDs, identical to the qa2 fingerprint. **0 new**; 1173 passed.
- FE (per-file `node --test`): 55 failing IDs, identical to the qa2 fingerprint. **0 new**. `tsc -b` clean, `vite build` OK.
- AGTools full suite: candidate 251 passed / 1 failed vs pin 250 / 1. Same failure in both. **0 new**.
- Desktop: NOT RUN (no Desktop change yet).

## Existing tests changed by a contract change (must appear in the final report)
- `test_b01_s03_hf01_unknown_revision`: U01-a. A new file after a restart is now embedded (was: keyword-only).
- `test_b01_s04_control[expire]`: D4. Expiry → `needs_input`, and approving the expired card is refused (409). Was: `failed`.
- `test_r36_pre_step1_closure_negative[approval_required]`: A3-a/c. A call parked for approval is `awaiting_approval`, its ledger claim is released, and nothing is recorded as done. The other three payload cases are unchanged.
- `test_b01_s05_uat_hf03` u11: `POLICY_MIGRATION_VERSION == 4` → `>= 4` (v5 adds `text.measure`; the v4 step assertions are unchanged).

## Interpretation to confirm
- U03-a "other workspaces paused" is implemented as work-conserving. Other Workspaces wait (and report
  `waiting_reason=another_workspace_in_use`) only while the focused Workspace still has pending jobs. A strict pause
  would starve them while the user stays in an already-indexed Workspace.

## Item status
| Item | Status |
|---|---|
| U01 a/b/c/d | Implemented and tested. e (one notice after restart): not separately implemented — the FE shows the reindex_required state. |
| U02 a/b/c/e | Implemented and tested. d: existing repeated_failure mechanism (no change). Methods absent from the AGCore adapter (get_figure, get_figure_asset, get_text, get_manifest, status) are not exposed. |
| U03 a/c/e | Implemented and tested. b (unchanged reopen does no work): passes on qa2, so it moves to E2E measurement. d: no limits raised. |
| U04 a/b/c/e | Implemented and tested (e: existing `index_coverage` note plus FE text). d (lock/busy_timeout): not changed; needs measurement. |
| U05 | Implemented and tested. |
| A1 b/c/d | Implemented and tested. a (evidence): pending E2E. |
| A2 b/c/d | Implemented and tested. a (trace of the source of the number): pending. |
| A3 a/b/c/d/e | Implemented and tested (status mapping in `conversation_archive.archive_status_for`). |

## Not done (next window)
1. Desktop pin update to the three commits; build qa3 artifacts; mac smoke; checksums.
2. E2E E01–E25 with the stub embedding server and the WS-L corpus. All NOT RUN so far.
3. Single prerelease `b01-s05-native-uat-hf03-qa3`, only after Gates A–D pass.
4. Final §10 report and `HF03_CLOSE02_*` closure files.

Scratch evidence (session-local): `/private/tmp/claude-501/s/637245391197/scratchpad/close02/`
(red/green junit, fingerprints, sha256 list).

## ADDENDUM 01 received (REV.01 → FINAL) — work to do on resume
Order is fixed (AD-1.2): finish Phase B deltas → E2E Tier 1 (WS-S, Mock LLM) → qa3 packaging → Tier 2 → Tier 3.
Save evidence per scenario as it runs; anything not run is NOT RUN; AD-1.1 items are UAT-DEFERRED.

| AD | Required change on top of the current commits |
|---|---|
| AD-3 | AGTools: branch `fix/b01-s05-agentic-uat-hf03` once from 33561cd and move 50a0225 there; return the local `fix/b01-s04-native-hf01` to origin (it was never pushed). |
| AD-4 | U01-a mixed search: while reindex_required, semantic hits use only current-key (K2) vectors, merged with keyword hits; K1 vectors never used; response/UI says "의미 검색은 일부 파일만 적용 중, 재색인 필요" with missing_vectors. Test: restart → 5 new files → 5 K2 hits + keyword hits on old files, 0 K1 use. |
| AD-5 U05 | Scope only on full name / full stem match (already so) + stoplist of single generic nouns (보고서, 문서, 파일, 요약, 자료, 회의록, report, document, file). Test: only `보고서.pdf`, "새 보고서 초안 써줘" → no scope. |
| AD-5 U03 | Confirms the work-conserving design (most recent workspace first, others yield until its queue is empty). Add A→B→A test, 0 duplicate jobs. |
| AD-5 A3-b | Renew only when the conversation has no later turn and the paused checkpoint is valid; otherwise needs_input with reason `approval_expired_not_resumable` and the "새로 요청해 주세요" notice; still no run.failed / failed archive / ON_ERROR. Tests: later turn → not resumable; restart → not resumable. |
| AD-6 | Remove the A2-d claim check (`check_length_claim`, its regex, the notice) and the ±5% rewrite instruction from LENGTH_RULE; keep text.measure, chars_nfc and the "use text.measure for length" rule. Default count = chars_with_spaces. Drop the A2-d test. |
| AD-7 | Desktop: rebuild with FE dist after da712e7; macOS-arm64 and Windows assets: pinned SHAs match bundle content + SHA256; smoke only where runnable, others NOT RUN. Next action line: qa3 → Muse Delta QA → Human PO UAT. |
| AD-2 D2 | DTA `embedding_model_revision` is set by the PO; E03 records both unknown and fixed revision. No DTA change. |

## 2026-12-16 resume (after usage reset) — ADDENDUM 01 Phase B done, E2E Tier 1 running

Commits (local, not pushed):
- AGCore `2aa8f5f` (on e394df5): AD-4 mixed K2+keyword search with `semantic_coverage` + embedder `active_vectors`; AD-5 U05 generic-noun stem stoplist; AD-5 U03 A→B→A test; AD-5 A3-b `approval_expired_not_resumable` (later turn / restart → no card, needs_input, renew 200 / 410); AD-6 length-claim check and ±5% rule removed (text.measure + chars_nfc kept).
- FE `864804e` (on d8854fe): AD-4 "의미 검색은 일부 파일만 적용 중, 재색인 필요"; AD-5 A3-b not-resumable ends the turn with the notice (status needs_input, not failed).
- AGTools: AD-3 branch `fix/b01-s05-agentic-uat-hf03` = 33561cd + 50a0225 (local); local `fix/b01-s04-native-hf01` reset to its origin (33561cd). Nothing pushed.

RED/GREEN (test files byte-identical across runs):
- AGCore close02 (sha256 68cdfaf8…) + matrix (a0abc7e3…): qa2 bc59460 74 failed / 5 passed (the 5 = U02-e 404 rows already canonical on qa2, regression guards); candidate 79/79.
- FE hf03-close02.test.mjs (sha256 bde7a914…): da712e7 0/10; candidate 10/10. tsc -b 0, vite build OK.
- Full regressions: AGCore 76 failed / 1180 passed / 63 errors, new failures vs qa2 fingerprint = 0; FE 55 failing IDs identical to qa2 fingerprint, new = 0.

E2E Tier 1 harness (copied to HF03_CLOSE02_E2E/harness): candidate source over HTTP (not the packaged GUI); stub DTA = deterministic Mock LLM + stub embeddings (context_tokens 131072 so tools are directly exposed; at 32768 the product switches to progressive discovery); E2E-only launcher sets approval TTL 60 s for E23 and registers a read-declared probe tool for E25. Debug runs: E08, E09, E11, E12 (product OK), E18, E25 passed. Results per scenario: HF03_CLOSE02_E2E/<ID>.json.

### E2E Tier 1 — all PASS (see HF03_CLOSE02_E2E_TIER1.md)
E03u, E03f (run 2; run 1 harness order bug kept), E04, E06 (p95 2.59 s @ 2 s stub delay, started at 36% indexed), E08, E09, E11, E12, E18, E22, E23, E25.

### qa3 packaging (in progress)
- Desktop pins commit `ac39cb1` (local): AGCore 2aa8f5f, FE 864804e, AGTools 50a0225 (branch fix/b01-s05-agentic-uat-hf03). DTA / engine / Gateway unchanged.
- Desktop tests: 63 passed / 1 failed = the qa2 fingerprint failure (`test_release_manifest_matches_assembly_pins`, DTA d3838bb vs ed8dfdc), 0 new.
- Windows native exe reused (src-tauri unchanged 482df42..ac39cb1), sha256 9a9ed274…
- Build scripts: scratchpad close02/build (rebuild_all.sh, pack.sh, make_pins.py, verify_pkgs.py with CLOSE-02 markers).

### qa3 candidate built (local, NOT published yet)
- Assets (scratchpad close02/build/release): HDAI-B0.1-{macos-arm64,win-x64,linux-x64,linux-arm64}.zip, HD2AI-Server-B01-S05-NATIVE-UAT-HF03-QA3.tar.gz, component-pins.json, SHA256SUMS (copied to HF03_CLOSE02_QA3/).
- Gate D bundle check (verify_pkgs.json): ALL_OK — every zip's provenance SHAs = pins; AGCore/AGTools trees == git archive of the pins; FE dist == assembled 864804e; CLOSE-02 markers present (text.measure, not_resumable, semantic_coverage, generic stems, no length-claim check, AGTools semantic exclusion, FE partial-semantic note / not-resumable notice / 다시 요청); win-x64 HDAI.exe sha256 = 9a9ed274… (reused, src-tauri unchanged).
- macOS arm64 package smoke (Desktop scripts/smoke_b01.py): 58/58 PASS. Packaged product regression (close01 product_e2e on qa3 mac package): 33/33 PASS.
- Windows / Linux runtime smoke: NOT RUN (no such host here); only bundle contents + checksums verified.

### Next (if resumed after compaction)
1. Tier 2 (E01, E02, E05, E07, E10, E13, E17, E19, E20, E21, E24) and Tier 3 (E14, E15, E16, WS-L 2,000 files) — not yet run.
   Plan: same harness with E2E_AGCORE_SRC / E2E_AGTOOLS_SRC pointed at the qa3 mac package component trees.
2. Push branches (AGCore/FE fix/b01-s05-agentic-uat-hf03, AGTools new fix/b01-s05-agentic-uat-hf03, Desktop ac39cb1) and create the single prerelease b01-s05-native-uat-hf03-qa3 only after Gate C table is complete (unrun = NOT RUN).
3. Final §10 report HF03_CLOSE02_REPORT.md; PO next action: qa3 → Muse Delta QA → Human PO UAT.

### E2E Tier 2 (qa3 package component trees) — see HF03_CLOSE02_E2E_TIER2.md
PASS: E05, E07, E10 (run 2; run 1 harness bug kept), E17, E19, E20, E21, E24. NOT RUN: E01, E02 (WS-L), E13 at E2E (integration matrix covers).
Residual finding (not fixed): omni.py "[공용 도구]" guidance lists document.* in Workspace runs without attachment (function list hides them; a call gets reference_type_mismatch + suggestion). Present since qa2.
Next: WS-L generation + E01/E02, Tier 3 (E14/E15/E16), then push + single prerelease qa3, then HF03_CLOSE02_REPORT.md.

### Tier 2 complete: E01, E02 PASS (WS-L 2,000). Tier 3: E14 FAIL (no per-batch embedding progress for one large file), E15 PASS, E16 PASS. See HF03_CLOSE02_E2E_TIER3.md.
