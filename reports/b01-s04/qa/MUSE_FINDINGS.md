# Muse Findings — QA-B01-S04-CORE-FINAL

Candidate HF02 (`db9a71a…`, AGCore `b34bca0…`). Date 2026-12-13. No P0/P1. Baseline vs regression distinguished; prior early-QA findings carried forward. Muse does not fix product code; corrections requested from Codex, diff-focused re-verification on correction SHA.

## Blocking (not a product defect)

- **BLOCKER-QA-EXEC** Independent execution at final candidate blocked by execution-risk check; HF01/HF02/S04/regression runs NOT RUN. Resolution: PO explicit plain-text approval to execute despite the check, or local-engineer execution with evidence return. Until then Overall QA stays BLOCKED and no PASS may be declared.

## P2

- **F-QA2-01** G13 evidence weak: discovery-failure recovery verified only to empty catalogue; compliance matrix overstates. Expected: recovery to populated catalogue demonstrated. Owner: Codex evidence correction.
- **F-QA2-02** Sandboxed stdio MCPilot interop NOT RUN (E2E unsandboxed, honestly disclosed). Product default is fail-closed, but the sandboxed product path has no interop evidence.
- **F-QA2-03** (carried) Frontend selected suite 49 inherited failures weaken regression signal; failset triage/quarantine requested.
- **F-QA2-04** (carried) Sandbox confinement test cannot pass in macOS or Linux VM environments tried; OS confinement lacks an executable proof in a supported environment.

## P3

- Disconnect step of mandatory scenario NOT RUN (close_all only, no evidence).
- Notification receipt not captured (refresh confirmed by polling only).
- `AGCORE_ENV` unset defaults to development (pre-existing).
- Advisory-mode readOnlyHint trust; `ensure_catalogue` silent failure (pre-existing).
- Manifest lacks asset sizes; SHA256SUMS not compared against manifest hashes; platform rows lack per-row SHA/hash binding.
- Desktop branch HEAD ahead of release tag (post-assembly CI commits) — pin tag SHA in all QA/UAT records.
- HF02 manifest dropped HF01 fields (e.g. desktop_python) without explicit note.
- MCPilot `multi.tgz`/`SHA256SUMS.txt` vs candidate tarball/`SHA256SUMS` naming easily conflated.
- Test-isolation guard friction when running as root (carried); 35 stale test modules fail collection (carried).
- Version notation: B0.1 SSoT confirmed in asset names; no 0.2 product notation in hf02 reports read. Keep B01-S04 as stage notation only.

## Closure status

All findings OPEN pending Codex correction/evidence or PO execution-access decision. No finding closed by assertion. Re-verification will be diff-focused only.

## Resume 2026-12-13 23:16 KST

BLOCKER-QA-EXEC remains OPEN: PO explicit approval given, execution-risk check blocked checkout again, no bypass/retry. Resolution: official execution path or local-engineer evidence return. All P2/P3 unchanged OPEN.

## Finding closure — WO-B01-S04-HF02-FINAL-QA (2026-12-14)

- BLOCKER-QA-EXEC: PARTIALLY RESOLVED (local execution evidence returned; Muse independent execution still 0).
- F-QA2-01: PASS / CLOSED (G13 populated recovery, test-only 32117a1).
- F-QA2-02: OPEN / NOT RUN (sandboxed MCPilot stdio; macOS EPERM launch failure; mandatory unless PO explicitly defers).
- F-QA2-03: CLOSED as classification (49 = inherited debt, identical failset; debt remains).
- F-QA2-04: CLOSED Linux x64 scope (bwrap r32 3 passed); other platforms OPEN.
- QA-03 live provider: BLOCKED (mandatory for formal acceptance unless PO defers).
- ARM64 runtime: NOT RUN. P3: OPEN. P0/P1 = 0.
- Overall verdict BLOCKED; PO Formal Acceptance / S05 entry decision requested. No self-waiver.

## Final closure — PO DEFER decision (2026-12-14)

- F-QA2-02 Sandboxed stdio: **DEFERRED by PO** (NOT RUN, not verified; re-verify on supported host).
- QA-03 Live provider: **DEFERRED by PO** (0 calls, NOT VERIFIED; re-verify with approved provider, 429 stop).
- ARM64 runtime: **DEFERRED by PO** (NOT RUN, static only).
- BLOCKER-QA-EXEC: closed for closure purposes via returned local execution evidence + PO deferral; Muse independent execution remains 0 and is recorded as such.
- F-QA2-01 CLOSED, F-QA2-03 CLOSED as classification (49 debt remains), F-QA2-04 CLOSED Linux x64 (other platforms OPEN/DEFERRED scope). P3 OPEN. **P0/P1=0.**
- **Overall verdict: PASS** (S04 closure + PO UAT recommendation), superseding BLOCKED solely via PO DEFER. QA PASS ≠ Formal Acceptance; PO Formal Acceptance + S05 entry decision requested. S05/main/production HOLD.

## DEFER re-judgment (2026-12-14, PO-accepted)

- F-QA2-02 Sandboxed stdio: **CLOSED for Linux scope — PASS (evidence-conditional)** per structured closure evidence (bwrap Pi 0.8.0 + Ubuntu 22.04/aarch64 0.6.1; `--node-inline-wasm-bounds` condition attached; default-flag Wasm failure disclosed). **macOS sandboxed launch EPERM remains OPEN (P3).**
- ARM64 runtime: **CLOSED — PASS (evidence-conditional)** (Pi 5 tagged ZIP 58/58; smoke scope).
- QA-03 Live provider: **DEFERRED, NOT VERIFIED** (0 calls; unchanged; re-verify with approved provider, 429 stop).
- Muse independent execution remains 0; evidence-conditional labeling retained. **P0/P1=0. Overall PASS unchanged.**
