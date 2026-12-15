# PO UAT Checklist — `b01-s05-native-uat-hf02-qa3`

- **Candidate**: `b01-s05-native-uat-hf02-qa3`
- **Primary Package**: `HDAI-B0.1-win-x64.zip` (`SHA-256: a38753e8964d06f071332ba77cc34ca5a63074d7ce02a99b45a14e122633a18e`)
- **Compiled Windows `HDAI.exe`**: `8,398,848` bytes, `SHA-256: 9a9ed274c5b6083ad669e90ac31643f28f7c50d37a13ef5c50375dc68888a693` (built on `windows-latest` Run `49527088149` with Tauri v2 `AppManifest` + 10 `allow-hdai-*` ACL permissions)

## A. CLOSE-02 + FIX-06 Mandatory Windows UAT Gates

- [ ] **G01 — Native Folder Picker (Tauri v2 ACL)**: Launch `HDAI.exe`, open Workspace Folder dialog, pick a local folder (Korean/space path) -> confirm **NO `not allowed by ACL` error** and writable workspace binding succeeds.
- [ ] **G02 — Native File Attachment (1 MiB Chunked, Zero Base64)**: Attach single & multiple files via Native Picker -> confirm upload succeeds and Agent reads content.
- [ ] **G03 — Enterprise Write Approval Card Above Composer**: Ask Agent to create/edit a workspace file -> confirm **Approval Card appears pinned directly above Composer** with operation, target path, and structured preview; 0 disk writes before approval; approve -> file written.
- [ ] **G04 — Non-workspace Attachment Read**: Without connecting a workspace, attach a file and ask Agent to summarize -> confirm Session Attachment reader works cleanly.
- [ ] **G06 — Constraint Diagnostics & Argument Recovery**: Confirm no sudden generic `"실행 제약 조건에 의해 중단되었습니다."` on normal tasks; if a hard limit triggers, accurate reason is displayed.
- [ ] **G07 ~ G09 — `Hello! -> Yay!` Skill E2E**:
  1. In a Workspace, ask: `"Hello!라고 입력하면 Yay!라고 응답하는 Skill을 만들어 줘."`
  2. Approve Draft save in the Composer-pinned Approval Card -> verify Draft saved (stays **inactive**).
  3. Open Skill Manager (opaque Light/Dark modal) -> separately **Activate** the Skill.
  4. Start a new Session (and again after app restart), select the Skill, send `Hello!` -> confirm `Yay!`.
- [ ] **G10 — Approval Refresh / Reconnect**: While an Approval Card is pending, press F5 / reload -> confirm the Approval Card restores above Composer from Backend state and Approve/Reject still works.
- [ ] **G11 — Approval Reject / Cancel**: Click **거부** -> confirm 0 files written and next prompt in the same thread works normally.
- [ ] **G12 — Multiple Writes**: Ask Agent to create 2 files -> confirm each write requires its own individual approval.
- [ ] **G13 — Managed Memory / Workflow Save**: Confirm Memory & Workflow Draft saves require approval and persist cleanly.
- [ ] **G14 — HF01 Preservation**: DTA Settings window, Model Readiness refresh, Queue, Canonical Termination, Clarification, Output Format Verification, Server Web Host (`/admin/hd2ai-beta/`).
