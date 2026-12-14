# WO-B01-S05-QA-FINAL-01 · Final Independent Audit Report

- Assignee / Role: Muse, Independent QA Engineer
- Candidate: `b01-s05-adaptive-rev01-qa2` (prerelease, AGPilot0017)
- Research-Hub SSoT: `86e56d6dc0ba6c50e65135fdb77357e208da8543`, branch `feat/b01-s05-adaptive` (head verified = frozen SHA at audit start)
- Pins: AGCore `744f18aded569061a12fb8fb986eefe3799dad89`, Frontend `d8e565dd56f39abba3543ef86d05fe72c7c59785`, Desktop `1e6e1999e7f4d07f32ea5bc4d024d3b350674e67`, AGTools `01f212b49061726fb3f8d71782bef5dbc34a6668`, Gateway `31b9de901a7ddb31392923a7e2dec0eef1c8f046`, DTA `e1e5858ead1c41bf5b2dc00e3f872e5315ee2614`, Desktop Engine `70eb0c3cfa58f9022e55cc5fd7899b159d7d94a7`
- Date: 2026-12-15 KST

## Overall Verdict: PARTIAL — Overall QA PASS NOT declared

No open P0/P1. Functional safety of the QA2 corrections is evidence-conditionally supported, but mandatory verification remains incomplete: three platform runtimes are BLOCKED/NOT RUN, the Provider Evaluation Kit cannot yet produce a complete Reference Cost verdict, rollback does not by itself prevent re-execution of an unresolved UNKNOWN effect under S04, and real Provider performance is NOT VERIFIED (0 calls). Per WO §10 no DEFER/waiver was invented and Formal Acceptance is not declared; it remains a PO decision. Main merge / production deployment: HOLD.

## Execution accounting (read first)

- Muse independent executions: **3** — (1) `evaluate.py verification-metrics.json` → `global_acceptance: NOT VERIFIED`, 48 missing pairs; (2) `run_provider_eval.py --dry-run` → first failed in this VM with `ModuleNotFoundError: httpx`, then, with a throwaway stub on PYTHONPATH (no product change), `DRY RUN PASS: 0 external calls, 48 frozen pairs ready`; (3) `evaluate.py` on the dry-run bundle → NOT VERIFIED. Fail-closed invocation without `--out`/auth exits 2.
- Muse independent product/test executions: **0**. AGCore pytest 34/34, macOS 58/58, Server 6/6, migration rehearsal, and Frontend results are Codex/Antigravity engineering evidence, reused and distinguished below — not Muse runs.
- Package runtime execution here: **BLOCKED**. Unauthenticated download of the private release asset returned `Not Found` (9 bytes); the GitHub connector exposes release metadata/digests but no asset download. Cause: private-repo asset access, not a product defect. Options: (a) local engineer/CI runs Windows x64, Linux x64, Linux ARM64 smoke and returns raw evidence for re-judgment; (b) PO accepts the residual risk explicitly (recorded, not a PASS); (c) leave G-E PARTIAL. None of these converts engineering self-verification into independent PASS.
- Provider calls by Muse: **0**. No product code modified.

## Gate disposition

| Gate | Verdict | Basis |
|---|---|---|
| G-A Architecture Compliance | EVIDENCE-CONDITIONAL PASS | Static audit of QA2 delta + registry/omni/runner paths; engineering WP-01 audit reused |
| G-B Finding Closure | EVIDENCE-CONDITIONAL PASS | F-S05-01..04 code + 6 hardening tests inspected; 34/34 is engineering evidence |
| G-C Adaptive Harness Functional Safety | EVIDENCE-CONDITIONAL PASS | Delegation/workflow/learning fixture evidence + static contract checks; real learning contribution NOT VERIFIED |
| G-D Migration / Rollback | PARTIAL | Rehearsal evidence strong; UNKNOWN re-execution after snapshot rollback not system-enforced (F-QA-01, P2) |
| G-E Release / Runtime Integrity | PARTIAL | Pins/manifest/digests independently matched; macOS+Server engineering PASS; Win/Linux x64/Linux ARM64 BLOCKED/NOT RUN |
| G-F Frontend / Regression | EVIDENCE-CONDITIONAL PASS | Frontend pin unchanged QA1→QA2; inherited 49 failset identical per metrics; no Muse browser run |
| G-G Provider Evaluation Readiness | PARTIAL | Fail-closed + 48-pair dry-run verified; cost metering incomplete (F-QA-02, P2) |
| G-H Real Provider Performance | NOT VERIFIED | 0 calls; success/accuracy/15% cost unmeasured |

## QA-01 Architecture (G-A)

`system.delegate` is registered only when `AGCORE_S05_ADAPTIVE_ENABLED` is on, into the existing `UnifiedToolRegistry` (`app/workflow/registry.py:847`), tagged `run_state_mutation` so `permits_delegated_read` excludes it from child contracts — no nested delegation, no second registry/dispatcher. Children are created by the same `AgentRunner.create_run`/`start_run` (`app/runtime/runner.py:_run_delegated_child`), inherit parent scope, are restricted to parent-offered read-only contracts (`delegated_contracts` equality + `permits_delegated_read`: permission read, side_effect none/read, no run-state mutation; MCP annotation-only effects are forced to approval in `policy_for`), and return evidence to the parent; side effects require a new parent proposal through the existing Validator/Omni path. No system-generated tool call, deterministic replay (RFC-B01-S05-01 keeps replay HOLD), parallel side-effect execution (parallel width 2, read-only only), unattended learning promotion, or scope/approval bypass was found in the S05 delta. Residual: full-repo static search via connector returned incomplete results, so this is diff-focused, not a whole-tree proof.

## QA-02 Finding re-verification (G-B)

- F-S05-01 (P2): `_run_delegated_child` bounds `child.terminal.wait()` by `parent.deadline.remaining_seconds()`, `TimeoutError` → cancelled result, `finally` cancels a non-terminal child and gathers its task; `resume_run` rejects child resume when parent fence is terminal or deadline expired, before approval revalidation. Test covers awaiting-approval child + forced parent deadline → 409 → parent cancel → child cancelled. Race note: resume checks are point-in-time; a deadline expiring mid-resume relies on the bounded wait/cancel path, not a second fence check inside tool execution — acceptable at P2 closure, recorded as residual.
- F-S05-02 (P2): `project_child` returns early if projection status is terminal; late/out-of-order updates cannot overwrite status/result/error or emit a regressing `run.child`. Test covers completed→running late update. False completion via projection is blocked; a genuinely late completion after a cancelled projection stays cancelled (safe direction).
- F-S05-03 (P2): `Budget.refund` credits then zeroes the allocation; second refund is a no-op and post-refund `consume` raises `BudgetRefused`. Allocation/refund contain no awaits (event-loop-owned), so parallel reserve/refund interleaving cannot split the credit/zero pair. Test asserts exact pool arithmetic.
- F-S05-04 (P1): `_err` maps `WorkspaceFailure` to its canonical status/detail; experiences cross-tenant → 404 `workspace_not_found`; single-proposal/approve/evaluate paths route through `_err`. List-proposals cross-tenant returns `200 {proposals: []}` (owner-scoped list, no data leak) rather than canonical 404 — contract inconsistency, no leakage (F-QA-03, P3). Engineering WP-03 live rehearsal `[404,404,404]` reused as evidence.

All four: CLOSED on evidence-conditional basis. Open P0=0, P1=0.

## QA-03 Adaptive Harness (G-C)

Delegation: same-Runner children, sequential/parallel read-only, parent-scope intersection, root budget allocate/refund, approval bubbling via child projection, cancellation/deadline propagation, evidence aggregation into parent coverage, shared-state revision handling — supported by engineering fixture evidence (A01–A05) and static checks above. Workflow reuse: guide binding with revision/tool-revision rejection, new model proposal + Validator, UNKNOWN re-execution block, recovery/replanning — fixture evidence B01–B03. Continuous learning: capture/candidate/provenance/evaluation gate, unevaluated HTTP approve → 409 `learning_evaluation_required` (hardening test inspected), human approval, revision rollback, tenant isolation — fixture evidence C01–C03. Real learning contribution/intelligence gain: NOT VERIFIED without real Provider evaluation; not promoted to PASS.

## QA-04 Migration & Rollback (G-D) — PARTIAL

Engineering WP-03 rehearsal (isolated state): S04 HF02 seed → S05 boot byte-exact preservation, cross-tenant `[404,404,404]`, UNKNOWN seeded and re-issue blocked, repeat-boot idempotency, full S05 backup with UNKNOWN readable and re-issue still blocked, S04 snapshot restore with exact 11-file SHA-256 manifest, S04 in-place read of S05 ledger. That evidence is accepted for migration/idempotency/backup.

Independent audit reservation (WO §6): operational rollback restores the **pre-migration S04 snapshot**. An UNKNOWN effect created under S05 is preserved only in the separate S05 backup; it is **not** present in the restored S04 ledger, and nothing in S04 system-enforces a block if the same external effect is re-issued after rollback. Backup preservation ≠ re-execution safety. The contract mitigates procedurally (archive + operator reconciliation, never mark cancelled by DB rollback), but enforcement is manual. F-QA-01 (P2). S05-era data after the snapshot is likewise only in the backup; rollback is lossy for S05 data by design and must be communicated as such.

## QA-05 Release & Runtime (G-E) — PARTIAL

Independently verified: release tag target = Desktop pin `1e6e1999…`, prerelease, 8 assets; every package size/SHA-256 in `RELEASE_MANIFEST.json` matches the release asset digest; manifest `pins_sha256` matches the release `component-pins.json` asset digest; SSoT `RELEASE_MANIFEST.json` SHA-256 `94507d93…` matches its release asset; SSoT component pin values match the WO pins exactly. Note: SSoT `component-pins.json` (1,788 B) differs from the release asset (2,566 B, expanded) — values agree, files are not identical (F-QA-04, P3, documentation hygiene).

Runtime: macOS ARM64 58/58 and Server Local 6/6 are engineering evidence (reused). Windows x64, Linux x64, Linux ARM64: BLOCKED/NOT RUN (no target hosts; workflow-scope limit; private asset download unavailable here). CRC/SHA verification was not substituted for runtime smoke. QA2 package replacement preserved pins per manifest; launcher/symlink/permission integrity on unexecuted platforms remains unverified.

## QA-06 Frontend & Regression (G-F)

Frontend pin identical QA1→QA2 (`d8e565dd…`); QA2 AGCore delta touches learning error mapping and runner/delegation internals, no API shape change found (additive child projection unchanged). Metrics: 9 passed, inherited 49 failures, frozen failset identical, beta build/asset paths PASS, adaptive UI browser fixture PASS at 1280/390/320 px — engineering evidence. The 49 are inherited S04 debt, not S05 regressions. No Muse browser execution; refresh-restore/scope isolation rest on fixture evidence.

## QA-07 Provider Evaluation Kit (G-G PARTIAL, G-H NOT VERIFIED)

Verified independently: frozen 48 pairs (10 tasks, cold/warm per contract, seeds 401–403 recorded), dry-run 0 calls, fail-closed without PO auth/provider/model/ledger (exit 2), `evaluate.py` returns NOT VERIFIED on empty/dry-run bundles, paired controls-digest enforcement, duplicate/missing pair rejection, bootstrap 95% intervals (seed 401, 10,000), cost formula coefficients match frozen `COST_MODEL.json`, missing metering → cost N/A, 15% target only for repeat cohort with quality non-regression, global acceptance never auto-PASS (`PO REVIEW REQUIRED` at best).

Gaps (F-QA-02, P2): runner always emits `preparation: []` (learning/preparation cost charged as 0, cold/warm distinction unimplemented) and `active_cpu_milliseconds`/`exclusive_peak_memory_mib_seconds: None` (Reference Cost therefore always N/A as shipped); `success` = run status `completed` only, accuracy left for manual grading; temperature/seed/provider/model are recorded in the controls digest but not sent to or verified against the actual gateway; ledger snapshot is existence-checked only (content/quota/caps not parsed); HTTP 429 on workspace-file upload raises a generic error without the halted-flag/partial-save path. The kit is safe to run (fail-closed, 429 halt on run paths) but cannot yet produce a complete cost verdict. `httpx` dependency is undeclared for standalone use (F-QA-05, P3).

Real Provider performance, task success, accuracy, learning contribution, and 15% repeat-cost reduction: **NOT VERIFIED**. 0 external calls.

## Recommendation

PO UAT (fixture/local scope) may proceed; Formal Acceptance should wait for: platform runtime evidence (Win/Linux x64/Linux ARM64) or explicit PO risk acceptance, Provider Kit metering completion + PO-authorized real evaluation, and a rollback UNKNOWN-reconciliation enforcement decision. See PO_UAT_RECOMMENDATION.md. Candidate unchanged; no new P0/P1 requiring Antigravity correction before UAT. P2/P3 findings are recorded for correction in the next candidate.

## REV.01 Addendum Re-audit (2026-12-15 KST)

**Overall disposition: PARTIAL retained — QA CONDITIONAL PASS NOT declared.** Open P0/P1 = 0, but REV.01 §4 conditions are not all met, and §4 prohibits automatic conditional PASS when mandatory direct safety verification is incomplete or UNKNOWN re-execution is possible.

Mandatory direct execution attempts (REV.01 §1): F-S05-01..04 hardening suite attempted — **BLOCKED** in this environment (`python3 -m pytest` → No module named pytest; importing `app.runtime.delegation` → No module named pydantic; only a partial AGCore tree is available locally, full app/test dependencies absent). No bypass, no PASS promotion; F-S05-01..04 remain EVIDENCE-CONDITIONAL PASS on code+test inspection and engineering 34/34, not direct Muse execution. Cause is environment, not a product defect. Options: (a) local/CI engineer runs the 6 hardening tests + rollback fixture and returns raw evidence; (b) PO explicitly DEFERs (recorded, not PASS); (c) leave PARTIAL.

Rollback UNKNOWN fixture (isolated, no external effect): simulated snapshot semantics confirm S05 UNKNOWN exists only in S05 backup, absent from restored S04 ledger — system-enforced re-execution block: **NO**, manual reconciliation only (F-QA-01 P2 stands).

Platforms (REV.01 §2): no new VM/Docker/paid runner; Win/Linux x64/Linux ARM64 runtime BLOCKED (private asset download unavailable), static integrity (SHA-256/pins/manifest) PASS distinguished from runtime smoke. Frontend (REV.01 §3): QA1=QA2 pin `d8e565dd`, metrics 9 PASS / 49 inherited FAIL, `frozen_failset_identical: true`, tap_sha256 `eee643d2…` — failset names/digest beyond metrics NOT VERIFIED (original list unavailable).

9-condition check: 1 Architecture PASS(evidence-conditional) ✓; 2 Finding 4 PASS — direct execution BLOCKED ✗; 3 Adaptive safety ✓(fixture); 4 Migration/Rollback core safety ✗ (UNKNOWN manual only); 5 Static integrity ✓; 6 No new frontend regression ✓(evidence-conditional); 7 Provider Kit PASS ✗ (metering incomplete, Reference Cost N/A); 8 P0/P1=0 ✓; 9 Provider NOT VERIFIED / platform BLOCKED ✓. Conditions 2,4,7 unmet → CONDITIONAL PASS prohibited. Provider performance NOT VERIFIED (0 calls). Formal Acceptance/main/production HOLD.
