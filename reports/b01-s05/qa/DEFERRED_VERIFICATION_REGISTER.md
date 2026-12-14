# Deferred Verification Register — WO-B01-S05-QA-FINAL-01

No item below was DEFERRED or waived by Muse; each retains its honest state until evidence or explicit PO risk acceptance.

| # | Item | State | Blocker / cause | Unblock route | Risk if accepted as-is |
|---|---|---|---|---|---|
| D-01 | Windows x64 runtime smoke | BLOCKED / NOT RUN | No Windows host; workflow scope; private asset inaccessible here | Local/CI smoke on QA2 ZIP, raw evidence return | Launcher/permission/path defects undetected |
| D-02 | Linux x64 runtime smoke | BLOCKED / NOT RUN | Same | Same | Same |
| D-03 | Linux ARM64 runtime smoke | BLOCKED / NOT RUN | No ARM64 Linux host | Pi/CI smoke, raw evidence return | Same |
| D-04 | Real Provider performance (success/accuracy/15%) | NOT VERIFIED | No PO auth/model/ledger; 0 calls | Complete F-QA-02 metering, then PO-authorized 48-pair run, halt on first 429 | Performance claims unsupported |
| D-05 | Learning contribution | NOT VERIFIED | Depends on D-04 | Paired learning cohort with retrieval evidence | Unproven benefit; promotion stays gated |
| D-06 | Rollback UNKNOWN enforcement | PARTIAL (F-QA-01 P2) | Snapshot rollback excludes S05 UNKNOWN from S04 ledger | Ledger merge or reconciliation gate, or PO risk acceptance | Duplicate external effect after rollback |
| D-07 | Provider Kit cost metering | PARTIAL (F-QA-02 P2) | preparation/CPU/memory unmetered | Antigravity correction + targeted re-verification | Cost verdict impossible/invalid |
| D-08 | Muse independent product execution | NOT RUN (0) | Private asset download unavailable; no checkout execution | Local evidence bundle with commands/env/pins/raw outputs | Verdicts remain evidence-conditional |

S04 verification-track residuals (provider, EPERM, inherited failures) remain owned there, not transferred to S05.
