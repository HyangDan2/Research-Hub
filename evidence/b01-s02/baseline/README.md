# S02 Regression Baseline — AGCore 403bb8b (measured 2026-12-10)

No model or provider calls. It runs in a detached worktree of `403bb8b`, outside the working repositories.

- Command: `python -m pytest -q -p no:cacheprovider --continue-on-collection-errors --ignore=tests/uat_live -rfE` (Python 3.12.15, macOS arm64, `.venv` of HDAI-R36-PRE)
- Result: 717 passed / 52 failed / 167 skipped / 63 errors (`suite_403bb8b_summary.txt`)
- Failset by node ID (`suite_403bb8b_isolated_failset.ids`, sha256 `90b0b3d3…`): 115 = the 114 of `suite_1042037_failset.ids` (sha256 `4781ed52…`) **+ 1 environment-only failure**.
  - `tests/test_r35_fix002_a2_http_gate.py::test_rc01_actual_agtools_r3_office_manifest_and_group_stale_isolation` reads the sibling directory `../AGPilot0006/app/r3_capabilities.py`. The isolated worktree had no sibling. With the sibling present, the test **passes** (re-run: 1 passed).
- Conclusion: when the sibling `AGPilot0006` is present (the normal layout), the `403bb8b` failset is identical to the 114-ID baseline. New 0, resolved 0.
- **Execution condition for S02 regression:** run with `AGPilot0006` as a sibling of the AGCore checkout. Compare by node ID against `evidence/b01-s01/hf02/suite_1042037_failset.ids`.
