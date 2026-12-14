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
