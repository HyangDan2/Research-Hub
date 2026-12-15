# QA2 Candidate Verification Record — WO-B01-S05-QA-FINAL-01

- Candidate: `b01-s05-adaptive-rev01-qa2`, prerelease, target Desktop `1e6e1999e7f4d07f32ea5bc4d024d3b350674e67`
- Research-Hub branch `feat/b01-s05-adaptive` head at audit: `86e56d6dc0ba6c50e65135fdb77357e208da8543` (= frozen SSoT)
- Rollback candidates preserved: `b01-s05-adaptive-rev01-qa1`, `b01-s04-core-hf02-qa1`, `b01-s04-core-hf01-qa1`

## Pins (WO = SSoT component-pins values = manifest assembly)
AGCore `744f18aded569061a12fb8fb986eefe3799dad89` · Frontend `d8e565dd56f39abba3543ef86d05fe72c7c59785` · Desktop `1e6e1999e7f4d07f32ea5bc4d024d3b350674e67` · AGTools `01f212b49061726fb3f8d71782bef5dbc34a6668` · Gateway `31b9de901a7ddb31392923a7e2dec0eef1c8f046` · DTA `e1e5858ead1c41bf5b2dc00e3f872e5315ee2614` · Desktop Engine `70eb0c3cfa58f9022e55cc5fd7899b159d7d94a7`

## Package integrity (Muse-verified vs release asset digests)
| Asset | Bytes | SHA-256 | Manifest match |
|---|---:|---|---|
| HDAI-B0.1-linux-arm64.zip | 212,689,247 | `38b1292462fb13cf71c34df9b9de364befdcea3f8eb88313d7ff8875ccdd3e87` | yes |
| HDAI-B0.1-linux-x64.zip | 223,889,829 | `8855c65509514ef5c19540282b139d2ba6d2595c08815f2bbc45c393fe28e75b` | yes |
| HDAI-B0.1-macos-arm64.zip | 189,733,526 | `77a87fa1341e8ea683b7410de590d8dac1c9ebcedbe1d565c978fbbb70e61db0` | yes |
| HDAI-B0.1-win-x64.zip | 179,935,064 | `cd1b5e3436c6cb32eb4f0a65bddc1e8ab1a49ed9e9a3284e4cf31ed42dc18c5c` | yes |
| HD2AI-Server-B01-S05-ADAPTIVE-REV01.tar.gz | 10,409,528 | `0ff820ad9e9ca739cbb2004bff593eff9e48b1e872accf98db57838c38747ea6` | yes |
| component-pins.json (asset) | 2,566 | `fc1fac77c1ff6de20747c42996eb3cc0baf493312f4531b26bb1a43c79fcd289` | = manifest pins_sha256 |
| RELEASE_MANIFEST.json (asset) | 1,891 | `94507d93de3b7329a3a683126c08aac98afe0d8e1829d69c2edf429281a63173` | = SSoT file hash |
| SHA256SUMS | 471 | `a8074ce1a812849527ebdaffd42f8cccf6c3b8af7dd32c8dad20cc25694a7c94` | present |

Internal package pins/launcher/permissions: engineering archive verification reused; Muse could not download private assets (`Not Found` unauthenticated) — internal inspection NOT RUN by Muse.

## Evidence reuse ledger
Engineering (Codex/Antigravity): AGCore 34/34, macOS 58/58, Server 6/6, WP-03 migration/rollback rehearsal, Frontend 9 pass/49 inherited, browser fixture. Muse independent: static code audit (AGCore delta + registry/omni), digest/pin matching, provider-kit dry-run/evaluate executions (3). Provider calls: 0 both.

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

QA3 record: tag target `179e6319`, prerelease, 8 assets; packages linux-arm64 212,693,311 `8360d3c7…`, linux-x64 223,893,890 `c5df1b44…`, macos-arm64 189,737,591 `d54ae68b…`, win-x64 179,939,120 `f7c5ec26…`, server 10,411,870 `d03c95cb…` — all match manifest at `7d88ab89`; component-pins asset 1,947 B `92677a68…` = SSoT byte-identical; RELEASE_MANIFEST asset 1,949 B `1034d05f…`; SHA256SUMS 471 B. Internal package inspection by Muse: NOT RUN (asset download unavailable here).

---

# HF02-QA2 Candidate Verification Record (2026-12-15)
Candidate `b01-s05-native-uat-hf02-qa2`, target `00cb0825…`, prerelease, 8 assets. All 5 package size/SHA-256 manifest entries match release digests; `component-pins.json` 2,856 B SHA-256 `09d35a323df88ab219cfaab61ef263ee71b4f93fddce9bc33a2068bff697c357` independently computed from SSoT and matches release asset. Windows `HDAI.exe` in-ZIP provenance is engineering evidence (not independently downloaded). Overall PARTIAL; see final report HF02 section.
