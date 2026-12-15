# Muse Independent QA Handoff — `b01-s05-native-uat-hf02-qa3`

- **Work Order**: `WO-B01-S05-UAT-HF02-CLOSE-02 — REV.01 FINAL` + `FIX-06`
- **Target Candidate**: `b01-s05-native-uat-hf02-qa3`
- **Audit Mode**: **Single Diff-Focused Independent QA** (audit QA2 -> QA3 diffs & binary provenance; do not re-run full historical QA)

## 1. Exact Diff Scope (QA2 -> QA3)

| Repo | QA2 SHA | QA3 Target SHA | Focus |
|---|---|---|---|
| `AGPilot0005` (AGCore) | `2c31ef460f9451be7857f5cef1edd9c98f88b9f1` | `6a5369a0dc1b83c89c8227448253ac1d7c583bdb` | FIX-03 (`langgraph_r1.py`, `graph.py`), FIX-04 (`registry.py` `context_inputs`), FIX-05 (`omni.py`, `runner.py`, `tools.py`, `api/agent.py`, `schemas/agent.py`), FIX-06 (`validator.py` `RECOVER_TOOL_ARGS`, `ag_policy.py` arg-aware signature, `constraints.py` `max_fallback_depth=3`, `runner.py` Adaptive product budget) |
| `AGPilot0011` (Frontend) | `5f4baf5ff20363b1beb62c50b48697bdff139892` | `8497c21c3863d2b1a46df56d7d272038c1292488` | FIX-05 (`agentClient.ts`, `AgentRunPanel.tsx` structured preview, `App.tsx` Composer-pinned Approval Card + `getAgentRun` refresh restore) |
| `AGPilot0017` (Desktop) | `00cb0825f0644e283e5793dea9723b0920858b83` | `b75508d204fe3e5a74e52330b1632c3cfcaac773` (Windows EXE built at `77fbf824...`) | FIX-01 (`src-tauri/build.rs` `AppManifest`, `capabilities/default.json` 10 `allow-hdai-*`, `test_uct07` drift guard) |

## 2. Recommended Muse Diff-Audit Checks

1. Verify `HDAI-B0.1-win-x64.zip` embeds `HDAI.exe` (`9a9ed274...`, Run `49527088149`) with `allow-hdai-*` permissions restricted to `windows: ["main"]` and loopback origins only.
2. Verify `side_effects_require_approval=True` in both `omni.py` and `runner.py`, no approval bypass flag added to product code, and `test_b01_s04_control.py` update matches §9 Intentional Policy Change.
3. Verify `project.*` managed authoring tools bind `workspace_id` via `context_inputs=("workspace_id",)` and enforce `draft=True, active=False`.
4. Verify FIX-06 `RECOVER_TOOL_ARGS` stays strictly bounded (`max_fallback_depth=3`, `RETRY_LOOP_PREVENTED` on identical repeat) while keeping `AUTH_FAILURE`, `PERMISSION_VIOLATION`, `SAFETY_POLICY_VIOLATION`, and exhausted hard budgets fail-closed.
5. Verify byte-identical `component-pins.json` (`8dcb46a4...`) across SSoT, Release, and all 5 archives, with `external_provider_calls = 0`.
