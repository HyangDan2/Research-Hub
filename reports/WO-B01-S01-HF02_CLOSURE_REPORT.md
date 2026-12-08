# WO-B01-S01-HF02 — Final Baseline Alignment · Closure Gate Report

- Date: 2026-12-09 · Assignee: Claude · Reviewer: HyangDani · Release Authority: PO
- Gate: **Checkpoint 1 HOLD (maintained).** Stage 01 is **not** marked CLOSED. S02 was not started. NET01 Cutover is a separate approval.
- Model and provider calls in this WO: **0**.
- Evidence: `evidence/b01-s01/hf02/`

## 1. FIX results

| FIX | Result |
|---|---|
| FIX-01 (R-01) | `test_source_deletion_requires_operator_opt_in` now asserts the S01 contract: deletion is refused with `SOURCE_DELETE_NOT_PERMITTED` regardless of `allow_source_delete` or `confirm`, the originals and the connection are kept, and a normal disconnect deletes 0 files and keeps the originals. No production change, no deletion restore, no skip. |
| FIX-02 (R-02) | Added `validate_display_name`: rejects control characters, then trims, then applies `validate_name` (NFC, length, empty, `/` `\` `..` `.`, trailing space/dot, reserved names). Used for Workspace display names (create, update, open-folder, local-browser). Directory, file, folder and rename names keep `validate_name` unchanged. No new validator framework. |
| FIX-03 (Namespace) | `builtin.workspace_<op>` → `workspace.<op>`, wire `builtin_workspace_<op>` → `workspace_<op>`. Source `builtin`, capability `workspace_<op>` and the Python handlers are unchanged. Name consumers that worked before were aligned mechanically (enrichment, evidence key, artifact.file, rule matching). No registry, alias, discovery or codec change. |
| FIX-04 (O-4) | `assemble_b01.sh` now builds from pinned sources only (`git archive` + `npm ci`), gives the bundle its own Python runtime from `runtime/python-runtime.lock`, removes the shared `.venv` symlink and editable installs, installs engine `3b94659` and DTA `bbc97e8` from their archives, runs `pip check` and an editable guard, never falls back to system Python, writes provenance, and defaults to the candidate output `dist/candidate/HDAI.app`. |
| FIX-05 | LB-01 reflected (F-INT03-01 withdrawn; legacy planner untouched). Endpoint notation corrected to `POST /api/v1/agent/runs` (`main.py:145` + `agent.py:24`/`:122`). The 114 pre-existing failures stay Baseline Backlog. |

## 2. Final SHAs

| Repo | Branch | SHA | Note |
|---|---|---|---|
| AGPilot0005 (AGCore) | feat/b01-s01 | `104203711f89bcba5c12ca12e736426e0853fcfc` | `6541e1a` FIX-01, `6b9469a` FIX-02, `1042037` FIX-03 (base `71b737a`) |
| AGPilot0017 (Desktop) | feat/b01-s01 (new, from main `1a5263f`) | `487905aed784f762ca295cfea551bab50e7383ab` | `629a27f`, `487905a` FIX-04 |
| AGPilot0006 (AGTools) | feat/r36-pre | `a3fa49a` | frozen, unchanged |
| AGPilot0011 (Frontend) | feat/b01-s01 | `705e8aa` | frozen, unchanged |
| AGPilot0010 (Gateway) | feat/b01-net01 | `5806381` | Pickle only, unchanged. Assembly engine pin `3b94659` |
| CDXPilot0007 (DTA) | feat/b01-net01 | `d3838bb` | Pickle only, unchanged. Assembly DTA pin `bbc97e8` |
| Research-Hub | feat/b01-s01 | this commit | — |

No main edits or merges. No force push.

## 3. Namespace mapping

The 14 workspace tools were renamed; see `evidence/b01-s01/hf02/TOOL_NAMESPACE_MAPPING.md` for the full table and the consumer analysis. The other 11 tools (`system`, `math`, `canvas`, `artifact`) are unchanged.

Four pre-existing dormant bare-name consumers were found: HF02-B1 truthfulness, B2 recovery, B3 grounded synthesis, B4 conversation state. They were dormant before HF02 and still are. They were **not fixed** (behaviour change, outside scope) and are listed for a PO decision. HF02-B1 is user-visible: a verified workspace save can still receive the "unverified save" notice.

## 4. Regression

Full suite at `1042037`: **682 passed / 51 failed / 63 errors / 167 skipped**. The failset is **identical** to the `e2cc8ad` baseline (114). **New: 0. Resolved: R-01, R-02.** Selected 134/134. HF02 tests: 22 + 7. See `REGRESSION_DELTA.md`.

## 5. Assembly

- Candidate `AGPilot0017/dist/candidate/HDAI.app` (the existing `dist/HDAI.app` is not overwritten): AGCore `1042037`, AGTools `a3fa49a`, DTA `bbc97e8`, engine `3b94659`, Frontend `705e8aa` (VITE flags and base `/` unchanged, `npm ci` from the pinned `package-lock.json`, vite 8.3.5), CPython 3.12.15 arm64, 75 packages, editable installs 0. See `ASSEMBLY_PROVENANCE.json`.
- Reproducibility: two independent assemblies produced identical component trees, frontend dist and package set.
- **Dependency contract finding:** the AGCore and AGTools `requirements.lock` files pin 9 shared packages differently: fastapi 0.162.2/0.165.0, uvicorn 0.54.0/0.55.0, pydantic 2.14.3/2.14.4, pydantic-core, certifi, packaging, pyyaml, pytest-asyncio, annotated-doc. Both locks are also written for Pi Linux / Python 3.11. They were **not merged**. The validated Desktop environment (the one the current B0.1 app runs on: the AGCore set plus numpy 2.5.5 and networkx 3.7) was preserved as `runtime/python-runtime.lock` and installed with `--no-deps`. Reconciling the two component locks is a decision for the PO and the component owners.
- QA-09 (real candidate app, no LLM): 20/20 PASS. Start, runtime sources, Workspace/Binding, R-01/R-02 through the API, clean stop with 0 orphans, user data unchanged. Model, probe and capability calls: 0.

## 6. Known limitations

1. The bundle venv still depends on the base Homebrew CPython 3.12 (standalone Python is out of scope).
2. The Desktop lock is a macOS environment snapshot and is not hash-pinned (`==` pins + `--no-deps` + `pip check`). `npm ci` and `pip` need registry access at assembly time.
3. Agent runs with an LLM were not executed: the in-app display of `workspace.<op>` and a real tool call through the agent entry remain for the PO scenario. Frontend `TOOL_LABELS` are keyed by `workspace_<op>` and never matched the SSE names before or after the rename (frozen, no change).
4. Rule patterns: a rule pattern written as `builtin.*` no longer matches workspace tools, and `workspace.*` now does. No shipped rule uses either form.
5. `validate_name` silently strips leading spaces and edge control characters in filesystem names (pre-existing, unchanged).
6. HF02-B1..B4 dormant bare-name paths (see §3).
7. Pi Beta stored data was not scanned for old tool names (SSH denied this session). The archive stores only user/assistant text, so no stored tool-call names are expected.

## 7. O-2 status

**OPEN with Pickle** (`reports/defects/NET01-O2.md` §5). The Pickle branches have not moved since `5806381` / `d3838bb`. Claude did not touch the Gateway or DTA and ran no model tests.

## 8. NET01 status

Pre-Cutover qualified and isolated. **Cutover not executed; NET01 SHAs not applied to the assembly** (DTA `bbc97e8` / engine `3b94659` kept on purpose). This waits for a separate Integration/Cutover approval.

## 9. PO UAT checklist (candidate HDAI.app)

- [ ] Start `dist/candidate/HDAI.app` (quit the running B0.1 app first, or use alternate ports). Check that the UI loads and the session is authenticated.
- [ ] Create a Workspace named " Project A " and check that it shows as "Project A". Check that a whitespace-only name is rejected.
- [ ] Open a folder workspace, list and read files, and write a file.
- [ ] Disconnect the folder workspace. Check that no source file is deleted (the deletion option is refused).
- [ ] Run one PO-approved agent scenario that reads a workspace file. Check that the tool trace shows `workspace.read_file` and that the answer cites the file. (This is the only LLM step.)
- [ ] Quit the app and check that no HDAI processes remain.
- [ ] Decide on HF02-B1..B4, the lockfile reconciliation, and promoting the candidate to `dist/HDAI.app`.

## 10. Stage 01 closure request

HF02 is implemented, audited, verified and pushed. Claude asks the PO to review the Checkpoint 1 / Stage 01 closure with this report. **Status remains HOLD**; Stage 01 is not self-declared CLOSED. S02, NET01 Cutover, main merge and production deployment remain HOLD.
