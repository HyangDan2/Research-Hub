# PO UAT Recommendation — WO-B01-S05-QA-FINAL-01

Candidate `b01-s05-adaptive-rev01-qa2`. Overall independent verdict: **PARTIAL** (no open P0/P1; G-D/G-E/G-G PARTIAL, G-H NOT VERIFIED).

## Recommendation
1. **PO UAT: GO** for fixture/local scope — delegation hierarchy, approval bubbling, parent cancel/deadline, workflow guide stale rejection, UNKNOWN non-re-execution, learning 409 gate, refresh restore, migration/rollback rehearsal on isolated copies. Use `../PO_UAT_CHECKLIST.md`; record only executed cases.
2. **Formal Acceptance: HOLD** until PO decides on: (a) Windows/Linux x64/Linux ARM64 runtime evidence or explicit risk acceptance; (b) Provider Kit metering fix (F-QA-02) + PO-authorized real 48-pair evaluation (first-429 halt) or explicit performance-risk acceptance with claims remaining NOT VERIFIED; (c) rollback UNKNOWN enforcement (F-QA-01) or recorded manual-reconciliation acceptance.
3. **Main merge / production deployment: HOLD** (unchanged).
4. Candidate unchanged for UAT; P2/P3 corrections (F-QA-01..05) go to Antigravity for the next candidate, with diff-focused re-verification only.

## UAT cautions
- Verify SHA256SUMS before launch; isolated data path only; `AGCORE_S05_ADAPTIVE_ENABLED=1` explicitly.
- Rollback test: treat S05 backup as the UNKNOWN record; do not re-issue unresolved effects under S04 before reconciliation; S05-era data is backup-only after snapshot rollback.
- Provider evaluation: no calls before PO login + approved model + ledger snapshot; fixture results must not be read as performance.

## REV.01 Addendum Re-audit (2026-12-15 KST)

**Overall disposition: PARTIAL retained — QA CONDITIONAL PASS NOT declared.** Open P0/P1 = 0, but REV.01 §4 conditions are not all met, and §4 prohibits automatic conditional PASS when mandatory direct safety verification is incomplete or UNKNOWN re-execution is possible.

Mandatory direct execution attempts (REV.01 §1): F-S05-01..04 hardening suite attempted — **BLOCKED** in this environment (`python3 -m pytest` → No module named pytest; importing `app.runtime.delegation` → No module named pydantic; only a partial AGCore tree is available locally, full app/test dependencies absent). No bypass, no PASS promotion; F-S05-01..04 remain EVIDENCE-CONDITIONAL PASS on code+test inspection and engineering 34/34, not direct Muse execution. Cause is environment, not a product defect. Options: (a) local/CI engineer runs the 6 hardening tests + rollback fixture and returns raw evidence; (b) PO explicitly DEFERs (recorded, not PASS); (c) leave PARTIAL.

Rollback UNKNOWN fixture (isolated, no external effect): simulated snapshot semantics confirm S05 UNKNOWN exists only in S05 backup, absent from restored S04 ledger — system-enforced re-execution block: **NO**, manual reconciliation only (F-QA-01 P2 stands).

Platforms (REV.01 §2): no new VM/Docker/paid runner; Win/Linux x64/Linux ARM64 runtime BLOCKED (private asset download unavailable), static integrity (SHA-256/pins/manifest) PASS distinguished from runtime smoke. Frontend (REV.01 §3): QA1=QA2 pin `d8e565dd`, metrics 9 PASS / 49 inherited FAIL, `frozen_failset_identical: true`, tap_sha256 `eee643d2…` — failset names/digest beyond metrics NOT VERIFIED (original list unavailable).

9-condition check: 1 Architecture PASS(evidence-conditional) ✓; 2 Finding 4 PASS — direct execution BLOCKED ✗; 3 Adaptive safety ✓(fixture); 4 Migration/Rollback core safety ✗ (UNKNOWN manual only); 5 Static integrity ✓; 6 No new frontend regression ✓(evidence-conditional); 7 Provider Kit PASS ✗ (metering incomplete, Reference Cost N/A); 8 P0/P1=0 ✓; 9 Provider NOT VERIFIED / platform BLOCKED ✓. Conditions 2,4,7 unmet → CONDITIONAL PASS prohibited. Provider performance NOT VERIFIED (0 calls). Formal Acceptance/main/production HOLD.

## QA3 Targeted Re-verification (2026-12-15 KST)

Candidate `b01-s05-adaptive-rev01-qa3` (prerelease, target Desktop `179e63191edda8285c7593b6de60e10bbd8f3e8c`), AGCore `6cd420cbc3d50519c888183eda0429d8f75e3fb0`, Research-Hub SSoT `7d88ab89324afad904de694511c8937a31db9805`. Diff-focused only (F-QA-01..05); QA2 history above preserved unchanged.

**Overall: PARTIAL retained — QA CONDITIONAL PASS NOT declared.** Open P0/P1 = 0. F-QA-01..05 corrections are accepted (below), and REV.01 9 conditions are now 8/9 met; the sole unmet condition is #2 mandatory direct execution of F-S05-01..04, still **BLOCKED** in this environment (attempted again on QA3: `python3 -m pytest` → No module named pytest; `import app.workflow.rollback_guard` → ledger/pydantic/fastapi absent from this VM's partial tree). Cause is environment, not a product defect; no bypass, no PASS promotion. REV.01 §4 prohibits automatic conditional PASS while mandatory direct safety verification is incomplete. Options: (a) local/CI engineer returns raw hardening-suite evidence at AGCore `6cd420cb` for re-judgment — the only route that can change this verdict; (b) PO explicitly DEFERs direct execution (recorded risk, not PASS); (c) leave PARTIAL. None converts engineering self-verification into independent PASS.

Muse independent executions this round: Provider Kit 6 (dry-run, self-test, evaluate on self-test bundle, evaluate on dry-run bundle, no-auth fail-closed, bad-ledger fail-closed) + release/pin digest matching; AGCore product executions: **0** (BLOCKED above). Provider calls: 0. No product code modified.

- **F-QA-01 (P2) CLOSED, evidence-conditional**: `rollback_guard.py` inspected at `6cd420cb` — default `prepare_s04_rollback` raises `RollbackBlockedError(unresolved_unknown_effects)` / CLI exit 2 when `claimed`/`uncertain` rows exist; `--carry-forward-unknown` writes S05 audit row + S04-strict `uncertain` fence row (`<tool>:<digest[:12]>`, `<root>:<tool>:<digest>`, no `effect` key) in one `BEGIN IMMEDIATE` transaction, idempotent on repeat. New hardening test asserts default block, fence x2, S04-simulated re-issue → `duplicate_side_effect_blocked`, `called=[]`, prior S04 record intact. Engineering evidence: 35/35 pytest + real packaged S04 HF02 (`b34bca01`) binary re-issue blocked, 0 re-executions. Muse could not execute it here (BLOCKED above), so closure rests on code/test inspection + engineering evidence, not Muse runs. Residuals (P3, non-blocking): guard is a mandatory procedural CLI step, not wired into an automatic rollback script; a missing S05 ledger path/table returns no unresolved rows (fail-open on operator path error) — operators must verify the ledger path exists before relying on a clean guard result.
- **F-QA-02 (P2) CLOSED, Muse direct execution PASS**: stdlib-only runner directly executed here — `--dry-run` PASS (48 pairs, 0 calls), `--self-test` PASS (96 metered trials, `upload_429_halt=True`, 0 external calls), `evaluate.py` on the self-test bundle: `missing_pairs=0`, all 8 cohort/condition groups finite `reference_cost_per_success` (baseline and candidate), `global_acceptance: NOT VERIFIED`; dry-run bundle → NOT VERIFIED with 48 missing pairs; no-auth invocation exit 2; malformed ledger snapshot exit 2 naming missing fields. CPU (`process_time`), incremental peak memory (`tracemalloc`), cold/warm preparation, 429 halt on upload path, ledger schema validation verified in code + execution. Real performance remains NOT VERIFIED.
- **F-QA-03 (P3) CLOSED, evidence-conditional**: diff is exactly the `service.project.access(workspace_id, scope)` guard via `_err()` on `GET /learning/proposals`; hardening test now asserts cross-tenant 404 `workspace_not_found` for both endpoints. Muse execution BLOCKED (above); engineering 35/35 reused.
- **F-QA-04 (P3) CLOSED, Muse direct verification PASS**: SSoT `component-pins.json` at `7d88ab89` is 1,947 B, SHA-256 `92677a68b09846dc2aab489553b29748af26d535c9416a997dbbad4391c05ac5`, byte-identical to the QA3 release asset (same size/digest); manifest `pins_sha256` matches.
- **F-QA-05 (P3) CLOSED, Muse direct execution PASS**: no `httpx` import; all Kit executions above ran on bare `/usr/bin/python3` 3.12.3, no venv/stub.

Release integrity (Muse vs release metadata): QA3 tag target = Desktop pin, prerelease, 8 assets; all 5 package sizes/SHA-256 match `RELEASE_MANIFEST.json` at `7d88ab89`; manifest asset 1,949 B. Static integrity PASS ≠ runtime smoke: Windows x64 / Linux x64 / Linux ARM64 runtime remains BLOCKED/NOT RUN; macOS 58/58 and Server 6/6 are engineering evidence. Frontend pin unchanged `d8e565dd`, metrics 9 PASS / 49 inherited FAIL, `frozen_failset_identical: true` (engineering evidence).

Gate update: G-A EVIDENCE-CONDITIONAL PASS; G-B EVIDENCE-CONDITIONAL PASS (direct execution BLOCKED); G-C EVIDENCE-CONDITIONAL PASS (learning contribution NOT VERIFIED); G-D **EVIDENCE-CONDITIONAL PASS** (upgraded from PARTIAL on F-QA-01 closure); G-E PARTIAL (static PASS, 3 platform runtimes BLOCKED); G-F EVIDENCE-CONDITIONAL PASS; G-G **PASS** (Muse direct Kit execution; upgraded from PARTIAL); G-H NOT VERIFIED (0 calls).

REV.01 9-condition check: 1 Architecture ✓ (evidence-conditional); 2 Finding-4 direct execution ✗ BLOCKED; 3 Adaptive safety ✓ (fixture); 4 Migration/Rollback ✓ (evidence-conditional, F-QA-01 closed); 5 Static integrity ✓ (direct); 6 No new frontend regression ✓ (evidence-conditional); 7 Provider Kit ✓ (direct); 8 P0/P1=0 ✓; 9 Provider NOT VERIFIED / platforms BLOCKED ✓. 8/9 — CONDITIONAL PASS withheld solely on condition 2. Formal Acceptance / main merge / production deployment: HOLD (PO decision).

UAT update (QA3): PO UAT GO (fixture/local) on `b01-s05-adaptive-rev01-qa3`; verify SHA256SUMS, isolated data, guard CLI step mandatory in any rollback rehearsal (verify S05 ledger path exists first). Formal Acceptance HOLD: PO decision needed on (a) condition-2 route (local raw evidence vs explicit DEFER vs PARTIAL), (b) platform runtime evidence/risk, (c) PO-authorized Provider evaluation. Performance claims remain NOT VERIFIED.

---

# HF02-QA2 PO UAT Recommendation (2026-12-15)
**PO UAT GO** for `b01-s05-native-uat-hf02-qa2` Windows package: folder picker, UNC + disconnected mapped drive (watch F-HF02-01 hang), attachment pick/chunk upload incl. >1 MiB and 50 MiB boundary, cancel/error release. **Formal Acceptance HOLD** until UAT result + F-HF02-01 disposition. Overall QA PARTIAL, P0/P1=0, provider NOT VERIFIED.
