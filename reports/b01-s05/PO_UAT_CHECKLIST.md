# PO UAT Checklist — `b01-s05-native-uat-hf02-qa1`

- **Candidate**: `b01-s05-native-uat-hf02-qa1`
- **Primary Package**: `HDAI-B0.1-win-x64.zip` (`SHA-256: 70a986f4d2a44de3410fd346481c0e0c188bb939d67b2acca6c3f306b573dcb4`)
- **Prerequisite Note**: Python/AGCore/Frontend/Modal/Policy/Managed-Write/Adaptive fixes are live in this ZIP. To also exercise the new Rust binary attachment transport (`hdai_read_staged_file` zero-Base64 IPC) and `localhost:*` Tauri capability, rebuild `HDAI.exe` from `AGPilot0017 @ a0a46b49f6b0fe05dab31376bb48712305461a82` on a Windows runner.

## A. HF02 Priority Recovery Checks (Previously 7/18 NG + Additional Findings)

- [ ] **UAT-HF02-01 — Native Folder Picker & Error Clarity**: Open Workspace Folder dialog, pick a local folder (including Korean/space path), verify it binds as **Writable** (not read-only / browser snapshot), and verify cancel vs OS/IPC error are clearly distinguished.
- [ ] **UAT-HF02-02 — Windows UNC / Disconnected Network Path**: Attempt binding an unreachable UNC share or disconnected mapped drive; confirm UI stays responsive and returns a bounded timeout error (~5s) without hanging.
- [ ] **UAT-HF02-03 — Native File Attachment**: Attach single and multiple files (TXT/CSV/PDF), confirm upload succeeds and Agent reads the attached content.
- [ ] **UAT-HF02-04 — General Workspace File Write**: Ask Agent to create and edit a normal Markdown file in the bound workspace; confirm file exists on disk (not just chat text).
- [ ] **UAT-HF02-05 — Managed Memory / Skill / Workflow Save**: Ask Agent to save a Workspace Memory, a Skill Draft, and a Workflow Draft; confirm actual files are saved via managed authoring tools, Skill/Workflow remain Draft/inactive until user approves, and raw `.agcore/**` writes remain blocked.
- [ ] **UAT-HF02-06 — S05 Adaptive Active by Default**: Without setting any manual env var, verify `system.delegate` is visible to the model and read-only parallel delegation creates Child Runs with aggregated evidence.
- [ ] **UAT-HF02-07 — Policy Persistence on Restart**: Restart HDAI Desktop; confirm custom tool disables are preserved and not overwritten by migration.
- [ ] **UAT-HF02-08 — Skill / Workflow Manager Modal Visibility**: Open Skill / Workflow Manager in both Light and Dark themes; confirm opaque background, readable inputs/buttons, and smooth scrolling.

## B. HF01 Preservation Checks (Previously 11/18 PASS)

- [ ] **UAT-HF01-01**: Native Desktop launch & clean shutdown (no orphan processes).
- [ ] **UAT-HF01-02**: DTA Settings Window open / save / close / re-open without Main UI freeze.
- [ ] **UAT-HF01-03**: Model change refreshes Main UI Readiness without restart.
- [ ] **UAT-HF01-04**: Persistent Message Queue (A/B/C serial execution, cap 5, pause on error, no unattended run after restart).
- [ ] **UAT-HF01-05**: Transmission State (`QUEUED / SENDING / ACCEPTED / PAUSED / SEND_FAILED`) matches backend.
- [ ] **UAT-HF01-06**: Canonical Termination (`COMPLETED / PARTIAL / CANCELLED / INTERRUPTED / FAILED`).
- [ ] **UAT-HF01-07**: Internal Configuration Boundary (no structured internal metadata or token leakage).
- [ ] **UAT-HF01-08**: Output Format Verification (JSON / Markdown Table / CSV, max 1 correction, no side-effect replay).
- [ ] **UAT-HF01-09**: Explicit Clarification Reply vs Queue separation.
- [ ] **UAT-HF01-10**: Multi-session concurrent isolation.
- [ ] **UAT-HF01-11**: Server Web Host (`/admin/hd2ai-beta/`) & Web DTA Console.

## C. Real Provider Performance Evaluation (PO Authenticated Only)

- [ ] Sign in to approved Provider / Model via PO credentials and verify Ledger.
- [ ] Run frozen S04 vs S05 comparison cohort (stop on first HTTP 429; no paid tier switch).
- [ ] Record Task Success, Accuracy Non-regression, Delegation/Workflow/Learning benefit, and 15% Reference Cost Reduction target.
