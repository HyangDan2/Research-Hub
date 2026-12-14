# WO-B01-S05-QA-FINAL-01 · Findings

Candidate `b01-s05-adaptive-rev01-qa2`, Research-Hub `86e56d6dc0ba6c50e65135fdb77357e208da8543`.
Open P0: 0. Open P1: 0. New findings below; none blocks PO UAT, P2 items block Formal Acceptance recommendation.

## Closed (evidence-conditional)

| ID | Sev | Disposition |
|---|---|---|
| F-S05-01 Parent deadline | P2 | CLOSED — bounded child wait, cancel-in-finally, resume guard; hardening test inspected; 34/34 engineering evidence |
| F-S05-02 Terminal integrity | P2 | CLOSED — terminal projection immutable in `project_child` |
| F-S05-03 Budget refund | P2 | CLOSED — refund zeroes allocation, idempotent, no-await atomicity |
| F-S05-04 Cross-tenant error | P1 | CLOSED — `WorkspaceFailure` canonical mapping; experiences 404; see F-QA-03 for list-endpoint inconsistency |

## New

### F-QA-01 (P2) — Rollback does not system-enforce UNKNOWN re-execution block under S04
Operational rollback restores the pre-migration S04 snapshot; S05-created UNKNOWN effects exist only in the separate S05 backup, not in the restored S04 ledger. Re-issuing the same external effect under S04 is blocked only procedurally (operator reconciliation), not by the system. Backup preservation was verified; re-execution safety after rollback was not. Fix options: merge UNKNOWN ledger rows into the rollback target, or enforce a pre-rollback UNKNOWN reconciliation gate, or PO-accept the manual procedure as recorded risk. S05-era data is also backup-only after rollback (lossy by design; communicate explicitly).

### F-QA-02 (P2) — Provider Evaluation Kit metering incomplete; Reference Cost always N/A as shipped
`run_provider_eval.py` emits `preparation: []` (preparation/learning cost = 0; cold 100% / warm ÷3 unimplemented) and null CPU/memory metrics, so `evaluate.py` correctly returns cost N/A for every real bundle the runner can produce. Also: success = status completed only; temperature/seed/provider/model recorded but not applied/verified; ledger snapshot existence-only check; 429 on file upload lacks halted-flag/partial-save. Kit is fail-closed and safe, but a PO-authorized run today cannot yield a 15% cost verdict. Complete metering before real evaluation spend.

### F-QA-03 (P3) — Cross-tenant list-proposals contract inconsistency
`GET /learning/proposals` cross-tenant returns `200 {proposals: []}` while experiences returns canonical 404. No data leakage (owner-scoped), but the canonical error contract is inconsistent and Finding Disposition overstates uniformity. Align contract or document the empty-list semantics.

### F-QA-04 (P3) — component-pins.json SSoT vs release asset not identical
SSoT file 1,788 B vs release asset 2,566 B; pin values agree and manifest `pins_sha256` matches the release asset. Make SSoT and asset byte-identical to keep single-source claims exact.

### F-QA-05 (P3) — run_provider_eval.py undeclared httpx dependency
Standalone dry-run fails with `ModuleNotFoundError: httpx` in a clean Python env; guide gives no install step. Declare/pin the dependency or vendor a stdlib path for dry-run.

## Residual risks carried (not findings)
- Resume/deadline race is point-in-time checked; mid-resume expiry relies on bounded wait + cancel.
- Diff-focused architecture audit; connector code search incomplete, no whole-tree proof.
- Frontend 49 inherited failures remain S04 debt, unchanged.
- macOS EPERM / S04 verification-track items unchanged, not S05 scope.
