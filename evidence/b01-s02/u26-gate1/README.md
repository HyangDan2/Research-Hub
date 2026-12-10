# U2.6 Gate 1 evidence (AGCore `673d311`, AGTools `320cd1d`; no LLM / provider calls)

| File | What it shows |
|---|---|
| `e2e_u26_gate1.py` / `_result.json` | **16/16.** Real AGCore and AGTools (1878x, throw-away state) with a scripted Gateway stub. FC-04 Q1–Q8 (S5 trigger qualification: missing sheet `2025` → canonical `invalid_request` → hint → model-chosen reads of sheet `2026`; another-tool recovery; different-file control; 2 hints → stop). FC-03 Q9–Q11 (DOCX paragraph ranges, table partial). FC-02 Q12–Q14 (post-settle overrun, scenario halt incl. `-R`, request-count separation). Q0 fixtures. |
| `gate1_trace.json` | Tool results the model saw, trace ids/arguments/codes for each FC-04 run, FC-03 chunk sources and locators |
| `gate1_budget_ledger.json` | Gate 1 stub ledger: per-dispatch records with `agcore_requests` / `provider_requests`, the recorded overrun and `halted_scenarios` |
| `targeted_tests.log` | AGCore FC-01 #1–#10 (Windows mock) + FC-02/03/04 unit tests (32), affected AGCore tests (145), AGTools FC-03 tests (9) and AGTools full suite (239 passed) |
| `agcore_suite.log` / `agcore_failset.ids` | AGCore full suite: 917 passed; failset identical to the S01 baseline 114 (none new, none fixed) |
| `rerun_u21…u25.json`, `rerun_pregate.json` | Affected E2E re-run on the Gate 1 heads: 19, 12, 15, 17, 28, 21 passed |
| `rerun_pregate_recovery_trace.json` / `rerun_pregate_budget_ledger.json` | Side outputs of the pre-gate re-run |

The Desktop route probe (`../u26-pre-gate/desktop_route_probe_result.json`, 8/8) was not re-run: Desktop `cfe7eda` and DTA `d3838bb` are unchanged.
