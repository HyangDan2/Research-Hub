# HF02 Verification Matrix

Model and provider calls: **0**. No connection tests, capability probes, automatic model checks, inference-performance tests or benchmark reruns were run. Every result below is either a contract test or a product smoke without an LLM.

| QA | Item | Method | Result | Evidence |
|---|---|---|---|---|
| QA-01 | R-01 source deletion contract | Unit (API manager): refused with opt-in and confirm in both cases; originals kept; normal disconnect deletes 0 files | PASS | `test_r2_workspace_am01_folder.py` 18/18; AGCore `6541e1a` |
| QA-02 | R-02 display-name trim | `" Project A "`→`"Project A"`; whitespace-only, control chars, trailing space/dot in filesystem names, traversal, `/`, `\`, `.`, `..` rejected; reserved names follow existing policy; NFC and length checks kept; a failed update leaves name and revision unchanged | PASS | `test_b01_s01_hf02_display_name.py` 22/22 + `test_r2_workspace_storage.py`; AGCore `6b9469a` |
| QA-03 | Namespace registry (Step A/D) | Registry dump before/after: 14 renamed; 25 tools; source, capability, handler, permission, approval and evidence unchanged; no `builtin.workspace_*`, no alias entries | PASS | `TOOL_NAMESPACE_MAPPING.md`, `registry_audit.py`, `test_b01_s01_hf02_tool_namespace.py` |
| QA-04 | Wire round trip / collisions | `ToolNameCodec` encode→decode returns every qualified name; wire duplicates 0; a stale `builtin_workspace_*` call decodes to no tool (fail-closed) | PASS | same contract test |
| QA-05 | Permission / approval / rules | Destructive `workspace.delete_file` still pauses for approval and resumes with a verified grant; `workspace_*` deny/allow/approval rules still bind (capability matching); policy capability fallback intact | PASS | `test_r36_pre_step2_contract_alignment.py`, `test_r36_pre_step1_closure_negative.py`, contract test |
| QA-06 | Evidence / Artifact Delivery / SSE | Evidence enrichment calls `workspace.retrieve`; evidence is keyed by capability; `artifact.file` is emitted only for a real workspace write and its `tool_name` is unchanged | PASS | contract test, `test_prerelease_wp07_file_events.py` |
| QA-07 | Assembly reproducibility (O-4) | Two independent assemblies give identical agcore/agtools/dta/frontend tree hashes and the same 75-package set; no editable install; `pip check` OK; engine and DTA in the bundle match their pinned archives byte for byte | PASS | `ASSEMBLY_PROVENANCE.json` |
| QA-08 | Regression | Full suite failset is identical to the 114 baseline; new 0; R-01 and R-02 resolved; selected 134/134 | PASS | `REGRESSION_DELTA.md` |
| QA-09 | Product smoke E2E (candidate HDAI.app, **real** app, no LLM) | Desktop start (alternate ports, temporary state); runtime sources loaded from the bundle; Workspace/Binding regression; clean stop | PASS 20/20 | `qa09_smoke_result.json`, `qa09_desktop_smoke.py` |

## QA-09 detail (real candidate app; mock = none)

| Check | Result |
|---|---|
| Shell health shows shell, agcore, agtools and dta all ok; frontend index served; desktop session authenticated (`hdai-desktop`) | PASS |
| Runtime sources: every service's cwd is under `HDAI.app/Contents/Resources/components/*`; Python packages come from the bundle `.venv`; 0 files opened from the workspace `.venv` or the source checkouts (lsof) | PASS |
| R-02 through the API: create trims; whitespace-only, control-char and trailing dot/space filesystem names rejected | PASS |
| Folder workspace binding, recursive file listing, file write (`PUT /file`), conversation binding create and list | PASS |
| R-01 through the API: disconnect with `delete_source_files` and `confirm` gives 403 `source_delete_not_permitted`; originals intact; normal disconnect deletes 0 files and the workspace no longer resolves | PASS |
| Clean stop: SIGTERM to the supervisor leaves 0 processes and all 4 ports released | PASS |
| User data (`~/Library/Application Support/HDAI`): non-log file hashes identical before and after; the user's running B0.1 stack (default ports) was not touched | PASS |
| Provider, model-check and capability calls in all four service logs | 0 |

Not covered (needs an LLM, so left to the PO-approved product scenario after assembly): an agent run that really calls workspace tools through `POST /api/v1/agent/runs`, and the in-app display of `workspace.<op>` in the tool trace.
