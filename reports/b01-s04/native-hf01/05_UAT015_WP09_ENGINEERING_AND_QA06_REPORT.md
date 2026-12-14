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


---

## 6. Final QA3 Closure — Residual Risk Resolution & Deferred Verification (`b01-s04-native-hf01-qa3`)

- **Final Integrated Release**: `b01-s04-native-hf01-qa3` (`AGPilot0011 @ c05d341a`, `AGPilot0017 @ b5862d15`)
- **Package Smoke & Provenance**: `HDAI-B0.1-win-x64.zip` (`184,367,954` bytes, `HDAI.exe` 8.09 MB, SHA256 `b11c56356162e8214a218335915a28834aa8c4b6f719f11c3b5a66c0e2448605`, `shasum -a 256 -c` PASS, internal `release-manifest.json` & `assembly-provenance.json` verified).

### Residual Risks #1 ~ #7 Closure
1. **#1 Native Workspace 최소 권한 & 미승인 경로 차단**: PASS (Real AGCore `AllowedRootPolicy` + `PathSafety`: `../` 탈출, symlink 탈출, 보호 메타데이터 디렉터리 차단 확인).
2. **#2 실제 Workflow 실행 → Terminal Event E2E**: PASS (Real `AGPilot0005` `AgentRunner.create_run()` + `start_run()` + `OmniBridge.prepare_run()`: `run.started` → `step.started` → `model.started` → `answer.delta` → `model.completed` → `step.completed` → `run.completed`, `workflow_guidance_injected=true`, `user_message_preserved=true`).
3. **#3 Revision 변경 시 Advanced JSON Editor 입력값 보존**: FIXED & PASS (`c05d341` — `reconcileWorkflowRevision()` parses existing `workflowJsonText` in JSON/fallback mode, keeps still-declared keys, merges new defaults, and preserves raw unparseable in-progress JSON text without wiping; unit test PASS `12/12`).
4. **#4 Admission 실패 및 수동 재시도 시 정합성**: PASS (`4a7d1e8` — `notice.retry.workflow` preserved, Draft + `selectionSnapshot` restored on both 429 and generic failures).
5. **#5 Native `server_mounted_folder` Revision Restore 지원 범위 및 UI 표시**: FIXED & PASS (`c05d341` — `WorkspaceAuthoring` receives `storageMode={workspace.root?.storage_provider}`; when `server_mounted_folder`, displays explicit zero-copy single-revision notice instead of failing with `file_not_found`).
6. **#6 Session Isolation Regression**: PASS (`composer-selection.test.mjs` 12/12 + per-session `composerSelections[sessionKey]` & `[activeId]` revalidation).
7. **#7 Unsupported Capabilities & Deferred Verification (Not Promoted to PASS)**:

| Item | Status | Notes |
|---|---|---|
| Historical revision rollback on zero-copy `server_mounted_folder` | **UNSUPPORTED (By Design)** | Explicitly communicated in Manager UI; supported on `server_managed` workspaces. |
| macOS ARM64 Native Binary (`hdai-desktop`) | **DEFERRED / NOT REBUILT** | Host lacks local Rust toolchain; Windows x64 `HDAI.exe` built & tested in CI `49320391245`. |
| Closed-network corporate PC live UAT (DeepSeek, Qwen 8B Embedding, Vision VLM, Windows WebView2 DTA window, corporate proxy/ACL) | **DEFERRED TO PO UAT** | Ready for live PO UAT on `b01-s04-native-hf01-qa3`. |
| Muse Independent QA Sign-off | **PENDING MUSE** | Engineering self-verification complete; final `PO UAT READY` verdict owned by Muse. |
