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
