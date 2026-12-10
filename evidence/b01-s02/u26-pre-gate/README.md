# U2.6 Pre-Gate evidence (AGCore `719830f`, no LLM / provider calls)

| File | What it shows |
|---|---|
| `e2e_u26_pregate.py` / `_result.json` | 21/21. Real AGCore and AGTools with a scripted Gateway stub: FIX-02 A (LLM-led recovery), B (2 hints → stop), C (non-recoverable final); FIX-05 D (call cap, provenance, token cap, no-usage charge); FIX-03 E (CSV columns, CP949, XLSX cells, CSV attachment, DOCX sections, scanned PDF, text PDF) |
| `recovery_trace.json` | Tool results the model saw (recovery blocks), trace codes and stop reports |
| `budget_ledger.json` | Every metered stub dispatch: estimate, reservation, settlement, `*_source` provenance |
| `desktop_route_probe.py` / `_result.json` | FIX-01, 8/8: real supervisor + DTA `d3838bb`; no Gateway process; DTA route contract; fail-closed admission; 0 dispatches |
| `rerun_u21…u25.json` | Affected E2E re-run on `719830f` (19, 12, 15, 17, 28 passed) |
| `targeted_tests.log` | 145 passed (pre-gate + affected modules) |
| `agcore_suite.log` / `agcore_failset.ids` | 885 passed; failset identical to the S01 baseline (114) |

FIX / waiver decisions are explained in the report, `reports/WO-B01-S02_U2.6_PRE_GATE_CORRECTION_REPORT.md` §4.1 and §5.3. No waiver is requested. One AGTools limited-unfreeze request (DOCX paragraph) awaits the PO.
