# WO-B01-S05-ENG-CLOSE-01 · Migration & Rollback Rehearsal Report (WP-03)

- Baseline: **`b01-s04-core-hf02-qa1`** (`AGCore@b34bca0196d765d3f08ea2e79b1891623b827b99`, extracted from `HD2AI-Server-B01-S04-Core-HF02.tar.gz`, SHA-256 `d8dff611cb4725465c7940dd8cd63ca7eb2d308bbc3563a4a6c377725adfa980`)
- Candidate: **`b01-s05-adaptive-rev01-qa2`** (`AGCore@744f18aded569061a12fb8fb986eefe3799dad89`)
- Execution Environment: Isolated cloned state directories on loopback; **zero operational data or services modified**.
- Final Verdict: **PASS** (Evidence SHA-256: `c84627aa4bcca2c5b565ab6a3e5fb6a4c1d29d448dcaec879c31ce6328991098`)

---

## 1. Rehearsal Procedure & Observed Results

| Step | Verification Target | Observed Result | Verdict |
| --- | --- | --- | --- |
| **1. S04 HF02 Seed & Pre-Migration Snapshot** | Boot real S04 HF02 AGCore; create 2 isolated tenant workspaces (`tenant-a/alice`, `tenant-b/bob`), upload files, seed Project Memory (`s04-pref`), Project Library Skill (`s04-legacy-skill`), Conversation-Workspace binding (`conv-s04-migration-001`), and `ExecutionLedger` SQLite `succeeded` record (`s04-run-1`). Take full 11-file SHA-256 snapshot. | All 6 state domains seeded cleanly; S04 ledger payload captured verbatim; 11-file manifest hashed. | **PASS** |
| **2. S04 → S05 Migration (Boot 1)** | Boot S05 AGCore (`AGCORE_S05_ADAPTIVE_ENABLED=1`) on the S04 state directory. Verify byte-exact preservation of Workspaces, Files, Memory, Library Skill, Session binding, and S04 Ledger. Verify cross-tenant isolation (`tenant-b/bob` → `tenant-a/alice` workspace files, file content, memory, learning experiences). Seed S05 `UNKNOWN` (`uncertain`) effect record (`s05-run-unk-1`, `fixture.external_send`). | Alice & Bob file bytes 100% SHA-256 match; Project Memory & Skill intact; S04 ledger row byte-identical; cross-tenant probes blocked with **`[404, 404, 404]`** (after fixing `F-S05-04`; baseline `qa1` had returned 500 on `/learning/experiences`); S05 `UNKNOWN` effect recorded and conflicting re-issue blocked (`recovery_required`). | **PASS** |
| **3. Repeated Migration / Restart Idempotency (Boot 2)** | Stop and restart S05 AGCore a second time on the same migrated state directory. | Ledger row count unchanged (`2`), S04 and S05 `UNKNOWN` records identical, file bytes identical, zero duplicates. | **PASS** |
| **4. S05 Full State Backup & UNKNOWN Effect Preservation** | Stop S05 AGCore; archive full S05 state (`s05_state_backup.tar.gz`, 17,931 bytes, SHA-256 `8347e6a2118ea65f84ac39406c614bde82aa348245b6749e92338bd5fc4aa415`). Extract into clean verification dir and query `workflow_ledger.db`. | Backup archive intact; `s05-run-unk-1` (`effect_status="UNKNOWN"`) readable and conflicting re-issue still blocked (`reissue_blocked=true`) for post-rollback operator reconciliation. | **PASS** |
| **5. S04 HF02 Full Rollback & In-Place Ledger Compatibility** | Restore S04 pre-migration snapshot to rollback directory (preserving S05 backup separately), verify exact 11-file SHA-256 manifest match, boot S04 HF02 AGCore, verify all S04 data & cross-tenant block (`404`), and verify S04 HF02 can also read its S04 record directly from the S05-upgraded `workflow_ledger.db`. | Exact manifest match (`true`); Alice & Bob files restored byte-exact; cross-tenant blocked (`404`); S04 ledger restored (`succeeded`, `{"written": true, "lines": 3}`); S04 in-place read of S05 ledger succeeded. | **PASS** |

---

## 2. Defect Uncovered & Closed During WP-03

During the initial WP-03 run against baseline `b01-s05-adaptive-rev01-qa1`, cross-tenant access to `GET /api/v1/learning/experiences?workspace_id=<other_tenant_ws>` blocked data leakage but crashed with **HTTP 500** (`WorkspaceFailure` unhandled in `app/api/learning.py:_err`). Fixed in **F-S05-04** (`AGPilot0005@744f18ad`) and re-verified as canonical **HTTP 404** (`workspace_not_found`) in the final WP-03 rehearsal.

---

## 3. Operational Rollback Contract (F-QA-01 System-Enforced)

1. Stop S05 services cleanly and archive the full S05 state directory (retaining `workflow_ledger.db` for audit).
2. Restore the pre-migration S04 HF02 state snapshot to the rollback target directory and verify file count & SHA-256 manifest.
3. **Mandatory Pre-Rollback UNKNOWN Gate (`app/workflow/rollback_guard.py`)**:
   - Run `python -m app.workflow.rollback_guard --s05-ledger <s05_backup>/workflow_ledger.db --s04-ledger <s04_restored>/workflow_ledger.db`.
   - If any unresolved (`claimed` or `uncertain`) S05 effects exist, the guard **fails closed (exit 2, `unresolved_unknown_effects`)** until operators either reconcile them or explicitly invoke `--carry-forward-unknown`.
   - With `--carry-forward-unknown`, the guard atomically writes BOTH the original S05 `uncertain` row and an exact **S04-strict `uncertain` fence row** (`step_id = "<tool>:<args_digest[:12]>"`, `idempotency_key = "<run_id>:<tool>:<args_digest>"`) into `<s04_restored>/workflow_ledger.db`.
   - **Verified directly against the real packaged S04 HF02 binary (`b34bca01`)**: re-issuing the same logical operation under S04 HF02 is **system-blocked** with `duplicate_side_effect_blocked` and **0 side-effect executions** (`called=[]`), while pre-migration S04 ledger records remain intact.
4. Restart S04 HF02 (`b01-s04-core-hf02-qa1`); `b01-s05-adaptive-rev01-qa2`, `b01-s05-adaptive-rev01-qa1`, and `b01-s04-core-hf01-qa1` also remain preserved as fallback candidates.
