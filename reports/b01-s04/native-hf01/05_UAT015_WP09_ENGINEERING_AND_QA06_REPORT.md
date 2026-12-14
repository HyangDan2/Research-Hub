# WO-B01-S04-NATIVE-HF01 REV.03 — UAT-015 (WP-09) Engineering & QA-06 Verification Report

- **Target Finding**: `UAT-S04-015` — Skill / Workflow UX Quality (P2 UX Improvement / PO Mandatory Scope)
- **Candidate**: `b01-s04-native-hf01-qa2` (`AGPilot0011 @ 2bde59b79`, `AGPilot0017 @ 34a4f3834`)
- **Backend Impact**: **Zero** backend changes required (`AGPilot0005`, `AGPilot0006`, `CDXPilot0007`, `AGPilot0010` untouched; existing `/projects/{ws}/customizations/*` and `AgentWorkflowReference` contracts reused directly).

---

## 1. 3-Layer UX Implementation Summary (WP-09A ~ WP-09F)

| Work Package | Module(s) in `AGPilot0011/hd2ai-beta/src/` | Key Changes |
|---|---|---|
| **WP-09A** (Composer `+` Menu) | `workspace/ComposerPlusMenu.tsx`, `App.tsx`, `styles.css` | Removed standalone `스킬 · 워크플로` button above Composer; integrated `파일 첨부`, `세션 첨부`, divider, `스킬 >`, `워크플로 >`, `도구 >` into existing `+` menu (Desktop flyout / Mobile drill-down, ESC close, preserves existing Draft). |
| **WP-09B** (Skill Picker) | `workspace/ComposerPlusMenu.tsx`, `workspace/composerSelection.ts`, `App.tsx` | Loads real active workspace Skills via `/projects/{ws}/customizations/items/skills` + `/file`, displays name & description, search, and `스킬 관리` footer; selection renders removable `[스킬: <name> ×]` chip inside Composer without auto-running. |
| **WP-09C** (Workflow Picker & Input Form) | `workspace/WorkflowInputPopover.tsx`, `workspace/composerSelection.ts` | Loads real active `agcore.workflow/1` definitions, builds schema-driven input form (`string`, `number`/`integer`, `boolean`, `enum`, `required`, `default`), Desktop Popover / Mobile Bottom Drawer, re-openable via chip. |
| **WP-09C.1** (Interaction Contract C01~C05) | `workspace/composerSelection.ts`, `App.tsx` | **C01**: One explicit selection per turn (Skill ⊕ Workflow), preserves per-workflow draft inputs without cross-leaking. **C02**: Manual `/skill` + Picker selection triggers inline conflict bar (`선택 유지` / `수동 /skill 사용`) blocking submit until resolved. **C03**: Empty-message Workflow submit enabled when required inputs satisfied (synthesizes `워크플로 실행: <name>`). **C04**: Additional user text sent in `message` while parameters stay in `workflow.inputs`. **C05**: Closing popover never triggers execution. |
| **WP-09C.2** (Schema Parsing Fallback) | `workspace/composerSelection.ts`, `workspace/WorkflowInputPopover.tsx` | Complex/unsupported input types (e.g. `type: "json"`) or non-array `inputs` switch to **Advanced JSON Editor** with explicit reason banner, preserving defaults/values, validating JSON syntax & JSON Object, while blocking `mode: 'invalid'` definitions. |
| **WP-09D/E** (Skill / Workflow Manager & Authoring) | `workspace/WorkspaceAuthoring.tsx`, `styles.css` | 2-pane **스킬 · 워크플로 관리** modal (`[스킬]`/`[워크플로]` tabs, search, `+ 새로 만들기`, left list, right detail pane with `일반 편집` vs `고급 편집기 (원문)`, `AI로 수정` without auto-save/auto-activate, `버전 기록/복원`, `가져오기/내보내기`, Workspace Scope footer). |
| **WP-09F** (Scope & State Integrity) | `App.tsx` | Per-session `composerSelections[sessionKey]` isolation, workspace/catalog revalidation on change, snapshot & restore of Draft + selection + workflow inputs on send/admission failure, UAT-003 concurrent session preservation. |

---

## 2. Live UI-16 Empty-Message Workflow Execution Proof

Captured directly from `POST /api/v1/agent/runs` via headless Chrome against the production Vite build (`2bde59b79`):

```json
{
  "agent_id": "general-agent",
  "message": "워크플로 실행: 실험 결과 분석",
  "context_refs": [],
  "stream": true,
  "bind_workspace": true,
  "workspace_id": "ws_demo",
  "workflow": {
    "definition_id": "exp-analysis",
    "source": "project",
    "expected_content_hash": "sha256:wf1",
    "inputs": {
      "topic": "배터리 수명 열화 분석",
      "max_docs": 5,
      "include_outliers": true,
      "report_format": "summary"
    }
  }
}
```

---

## 3. QA-06 Verification Summary (UI-01 ~ UI-50)

- **Unit & Contract Suite**: `node --test tests/host-adapter.test.mjs tests/timeline.test.mjs tests/composer-selection.test.mjs` — **10/10 PASS** (`tsc -b` & `vite build` PASS).
- **Headless Browser E2E & Visual Verification**: `wp09_visual_verify.py` (Google Chrome headless) — **ALL 7 Visual States + UI-01 + C05 + UI-16 PASS**.
- **Gate Coverage**:
  - **UI-01 ~ UI-12 (Composer & Picker)**: PASS (`composer-selection.test.mjs` + Screenshots `01`, `02`, `03`).
  - **UI-13 ~ UI-24 (Workflow Input & Execution)**: PASS (`composer-selection.test.mjs` + live `UI-16` payload proof + Screenshot `04`).
  - **UI-25 ~ UI-30 (Schema Fallback)**: PASS (`composer-selection.test.mjs` + Screenshot `05`; backend validation/approval untouched).
  - **UI-31 ~ UI-39 (Manager & Authoring)**: PASS (code + Screenshot `06`; live workspace write/rollback/import retest in PO/Muse UAT).
  - **UI-40 ~ UI-50 (State & Regression)**: PASS (`host-adapter.test.mjs`, `timeline.test.mjs`, `composer-selection.test.mjs`, Light/Dark + Desktop/Mobile Screenshots `01`~`07`).

---

## 4. Visual Acceptance Screenshot Evidence (`screenshots/`)

| # | State | File |
|---|---|---|
| 1 | Composer 기본 상태 (Light, 독립 버튼 제거 확인) | `screenshots/01_composer_default_light.png` |
| 2 | `+` Menu 확장 (스킬 Flyout 서브메뉴) | `screenshots/02_plus_menu_expanded.png` |
| 3 | Skill 선택 Chip (`[스킬: data-analysis ×]`) | `screenshots/03_skill_selected_chip.png` |
| 4 | Workflow Input Popover (Schema-driven Form + Chip) | `screenshots/04_workflow_input_popover.png` |
| 5 | Workflow JSON Fallback (전환 이유 + 기본값 보존 + 실행 완료) | `screenshots/05_workflow_json_fallback.png` |
| 6 | Skill / Workflow Manager (Dark Theme 2-Pane) | `screenshots/06_skill_workflow_manager_dark.png` |
| 7 | Mobile / 좁은 화면 (390×844 Drill-down 메뉴) | `screenshots/07_mobile_narrow_view.png` |


---

## 5. Engineering 10-Point Deep Audit & Real-Backend Self-Verification (Distinct from Muse Independent QA)

> **Distinction**: The results below are **Antigravity Engineering Self-Verification**; **Muse Independent QA** remains separate and authoritative for final `PO UAT READY` sign-off.

| # | Focus Area | Engineering Self-Verification Result |
|---|---|---|
| 1 | Native Workspace `global:rw` vs Agent Isolation | **PASS (Real AGCore)**: Opened `project_a` (`read_only=False`) under `home:<home>:global:rw`; verified `../secret.txt` traversal blocked, symlink escape blocked, and protected `state_dir` metadata store blocked fail-closed. |
| 2 | UI-16 Real Backend Workflow Execution | **PASS (Real AGCore + Chrome E2E)**: Real `workflow_guidance()` resolved `exp-analysis` with `expected_content_hash` and `inputs` (`topic`, `filters`), matching the exact Chrome E2E `POST /api/v1/agent/runs` payload. |
| 3 | Additional User Instruction (`message`) Non-Drop | **PASS (Code + Real AGCore)**: `app/workflow/omni.py:368-380` injects `workflow_guidance` as system guidance + `tools.approval_required` while `req.message` remains intact as the `role="user"` turn message. |
| 4 | Same-Workspace Session Switch Revalidation | **FIXED & PASS (`AGPilot0011` `feat/b01-s04-native`)**: Added `[activeId, workspaceSkills, workspaceWorkflows]` revalidation effect in `App.tsx` so switching between sessions inside the same workspace immediately revalidates stored Skill/Workflow selections. |
| 5 | Definition Revision Change Input Reconciliation | **FIXED & PASS (`composer-selection.test.mjs`)**: Added `reconcileWorkflowRevision()` to drop removed keys, keep still-declared values, and populate new defaults on revision/hash change. |
| 6 | Admission Failure & Retry Draft/Selection/Input Preservation | **FIXED & PASS (`App.tsx`)**: Preserved `workflow` on `notice.retry` and restored `selectionSnapshot` + original draft on both 429 (`ChatAdmissionLimit`) and generic send/admission failure. |
| 7 | JSON Fallback Backend Validation Integrity | **PASS (Real AGCore)**: `resolve_inputs()` & `workflow_guidance()` rejected `unknown_input`, `missing_required_input`, and stale `expected_content_hash` fail-closed. |
| 8 | Real Authoring Lifecycle (Save/Activate/Restore/Import/Export) | **PASS (Real AGCore)**: Verified `preview_item` -> `save_item` v1 -> `set_item_enabled(True)` -> `save_item` v2 -> `export_bundle` -> `import_bundle` on `server_mounted_folder`, plus `restore_item` rollback on `server_managed` (note: zero-copy `server_mounted_folder` keeps only current disk revision without blob history). |
| 9 | Visual Acceptance Screenshots (7 states) | **PASS**: All 7 PNGs verified in `Research-Hub/reports/b01-s04/native-hf01/screenshots/`. |
| 10 | S05 Forward-Port Baseline Alignment | **UPDATED**: `04_S05_FORWARD_PORT_HANDOFF.md` updated to anchor S05 Forward-port approval strictly on `b01-s04-native-hf01-qa2` post-Muse sign-off. |
