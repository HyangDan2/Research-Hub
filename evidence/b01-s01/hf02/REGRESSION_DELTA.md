# HF02 QA-08 — Regression Delta (AGCore)

No model or provider calls were made. Command (full suite): `python -m pytest -q -p no:cacheprovider --continue-on-collection-errors --ignore=tests/uat_live -rfE`. Python 3.12.15, macOS arm64.

| Run | AGCore SHA | passed | failed | errors | skipped | Failset ids |
|---|---|---|---|---|---|---|
| S01 baseline (pre-S01) | `e2cc8ad` | 632 | 51 | 63 | 167 | 114 |
| Checkpoint 1 | `71b737a` | 651 | 53 | 63 | 167 | 116 = 114 + R-01 + R-02 |
| **HF02 final** | **`1042037`** | **682** | **51** | **63** | **167** | **114** |

- The HF02 failset is **identical** (byte-compared after sort) to the `e2cc8ad` baseline failset (`suite_1042037_failset.ids`).
- **New failures: 0.**
- **Resolved:** R-01 `tests/test_r2_workspace_am01_folder.py::test_source_deletion_requires_operator_opt_in` (FIX-01, test corrected to the S01 contract) and R-02 `tests/test_r2_workspace_storage.py::test_workspace_crud_and_restart_persistence` (FIX-02, display-name trim restored).
- The 114 pre-existing failures stay **Baseline Backlog**, classified A 71 / B 17 / C 1 / D 25 in `evidence/b01-int01/cp1-audit/REGRESSION_FAILSET.md`. None was fixed, deleted or skipped, and they are not declared harmless as a group.

## Targeted runs

| Set | Result |
|---|---|
| S01 selected regression (R36 12 suites + `test_b01_s01_u1*`) | 134 passed |
| `test_b01_s01_hf02_display_name.py` (FIX-02) | 22 passed |
| `test_b01_s01_hf02_tool_namespace.py` (FIX-03) | 7 passed |
| `test_r2_workspace_am01_folder.py` + `test_r2_workspace_storage.py` (R-01/R-02 home suites) | 29 passed |
| Name-pinned suites updated by FIX-03 (`test_r36_pre_step2_contract_alignment.py`, `test_prerelease_wp07_file_events.py`) + `test_r36_pre_step1_final_hotfix.py`, `test_r36_pre_step1_closure_negative.py` | 21 passed |

FIX-03 updated tests only where they read the real registry (`unified.get(...)` / `rt.execute(...)` on installed workspace tools), and only the name changed. Tests that build their own synthetic `builtin.workspace_*` specs were left as they are: they exercise registry mechanics, not the installed names.
