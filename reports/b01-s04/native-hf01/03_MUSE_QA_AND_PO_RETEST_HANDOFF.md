# WO-B01-S04-NATIVE-HF01 — Muse Final QA Handoff & PO UAT Retest Guide (`qa3`)

## 1. Muse Single-Pass Final QA Handoff (PO Closure Amendment)

- **Final Candidate Tag**: `b01-s04-native-hf01-qa3` (preserves `b01-s04-native-hf01-qa2`, `b01-s04-native-hf01-qa1`, and `b01-s04-native-qa1`)
- **Release URL**: https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-s04-native-hf01-qa3
- **Package Asset**: `HDAI-B0.1-win-x64.zip` (`184,367,954` bytes, SHA256: `b11c56356162e8214a218335915a28834aa8c4b6f719f11c3b5a66c0e2448605`)
- **Closure Policy**:
  - Muse performs **one final QA pass** on the frozen `b01-s04-native-hf01-qa3` candidate.
  - **No infinite fix/reverify loop**: any remaining FAIL is recorded as-is (never promoted to PASS) and routed to `06_DEFERRED_FINDING_REGISTER.md` (next Hotfix or S05 Backlog) according to severity (P0/P1/P2/P3/NOT RUN/BLOCKED).
  - Feature development and additional UX changes on the S04 track are **frozen / closed**.
- **Rollback Baselines Preserved**: `b01-s04-uat-hf01-qa1`, `b01-s04-core-hf02-qa1`, `b01-s04-core-hf01-qa1`
- **S05 Isolation**: Zero commits made to any `feat/b01-s05-adaptive` branch.

### Recommended Muse QA Verification Commands
1. **DTA (`CDXPilot0007 @ ed8dfdc8`)**: `pytest -q` (114 tests incl. `test_b01_s04_native_hf01_vision.py`)
2. **AGTools (`AGPilot0006 @ 33561cd8`)**: `pytest tests/test_auth.py tests/test_knowledge_vision.py tests/test_knowledge_vision_runtime.py tests/test_api.py tests/test_b01_s04_native_hf01.py -q`
3. **AGCore (`AGPilot0005 @ 1c851cd1`)**: `pytest tests/test_b01_s04_native_hf01.py tests/test_b01_s01_u11_workspace_crud.py tests/test_b01_s02_u21_attachment_registry.py tests/test_b01_s02_u23_attachment_reference.py tests/test_b01_s03_hf01_retrieval_policy.py tests/test_b01_s03_u34_b3_validator.py tests/test_gateway_adapter.py tests/test_r2_workspace_am01_folder.py tests/test_r2_workspace_indexing.py tests/test_r2_workspace_retrieval.py -q`
4. **Frontend (`AGPilot0011 @ c05d341a`)**: `cd hd2ai-beta && node --test tests/host-adapter.test.mjs tests/timeline.test.mjs tests/composer-selection.test.mjs && npx tsc -b && npx vite build`
5. **Desktop (`AGPilot0017 @ b5862d15`)**: `python -m hdai.cli check-contract && pytest tests/test_upstream_compatibility.py tests/test_shell_contract_r1.py -q`

## 2. PO UAT Retest Guide (Windows 11 Closed-Network / Corporate PC)

1. **Extract & Launch**: Unzip `HDAI-B0.1-win-x64.zip` and launch `HDAI.exe`.
2. **UAT-010 (Native DTA Settings Window) & UAT-001 (Model Readiness)**:
   - Click **Model Settings (DTA)** pill (bottom-left) OR open Settings → **모델 설정 창 열기**.
   - Verify a separate native Tauri window opens immediately (no freeze/hang, no external browser).
   - Assign **Chat** (DeepSeek), **Embedding** (Qwen 8B), and optionally **Vision** (VLM) models.
   - Close the DTA window and verify the main UI immediately refreshes readiness without needing a restart.
3. **UAT-002 / 004 / 005 / 006 / 008 (Native Workspace & Attachments)**:
   - Click workspace connect → **로컬 폴더** → **찾아보기** → pick a local folder containing PDF/DOCX/XLSX/MD files.
   - Verify files index without `content_not_captured`, Hybrid Retrieval returns results, path requests (`/` or subfolder) succeed without `invalid_path`, and approved file creation/export succeeds (not `read_only_workspace`).
   - Upload a session attachment directly and verify it reads cleanly with no ACL error.
   - Restart `HDAI.exe` and verify the workspace remains accessible.
4. **UAT-012 (Available vs Requested Reference)**:
   - With an attachment active in the session, ask an unrelated question (e.g., `"오늘 점심 메뉴 추천해줘"`). Verify **zero** document tool calls occur.
   - Ask a question about the attachment. Verify the agent reads the needed chunks and cites them.
   - Run `/전체분석` (or `/full`) and verify full document analysis runs.
5. **UAT-003 (Concurrent Sessions)**:
   - Start a long prompt in Session A; while streaming, create Session B (or click Home) and send a prompt in Session B.
   - Verify Session A continues running in the background (spinner in sidebar) and completes with an unread indicator while Session B runs independently.
6. **UAT-007 (Independent Vision Routing)**:
   - Assign a Vision model to the new **Vision** slot in DTA Settings, attach an image, and ask to describe it.
   - Unassign the Vision model (with a text-only Chat model) and verify a clear fail-closed error (`vision_not_assigned` / `vision_not_declared`).
7. **UAT-011 / 013 (Safe Response & Timeout) & UAT-009 (Compact Timeline)**:
   - Verify tool executions collapse into a single transparent line showing latest status, count, and elapsed time, expanding cleanly on click.
   - On budget/time exhaustion, verify the response terminates cleanly as `partial` with zero `<think>` / internal reasoning monologue in the final answer.
8. **UAT-015 / WP-09 (Integrated Skill / Workflow UX & Composer Contract)**:
   - Verify no standalone `스킬 · 워크플로` button appears above Composer.
   - Click `+` → `스킬 >` / `워크플로 >` → select a Skill (verify `[스킬: <name> ×]` chip, no auto-run) and switch to a Workflow (verify mutual exclusion, Input Popover, empty-message submit when required inputs are filled, and JSON Fallback for complex `json` inputs).
   - Open `스킬 관리` / `워크플로 관리` from the `+` submenu and verify the 2-pane Manager (`일반 편집` / `고급 편집기` / `AI로 수정` / `버전 기록` / `가져오기·내보내기`).
