# PO UAT Checklist — `b01-s05-native-uat-hf02-qa2`

- **Candidate**: `b01-s05-native-uat-hf02-qa2`
- **Primary Package**: `HDAI-B0.1-win-x64.zip` (`SHA-256: a95bc7f2e6b7be92c0d9316479366d41a7d319a51935a088e2ecb5e86da2b1cd`)
- **Compiled Windows Native Binary**: `HDAI.exe` (`8,310,272` bytes, `SHA-256: b2e8b4f3c48878f20e999d2e9381429bd914475f6a2ac1f97a5bd932551a1ca8`, built on `windows-latest` Run `49514703999` from `AGPilot0017 @ 00cb0825...`)

## A. HF02 + CLOSE-01 Priority Windows Native Checks

- [ ] **UAT-HF02-01 — Native Folder Picker & IPC Error Clarity**: Open Workspace Folder dialog, select a local folder (Korean/space path), verify **Writable** binding, and confirm cancel vs OS/IPC errors are clearly distinguished.
- [ ] **UAT-HF02-02 — Windows UNC / Disconnected Network Drive**: Test reachable UNC share and unreachable/disconnected UNC path; confirm UI stays responsive and fails cleanly within ~5s (`root_probe_timeout`) without hanging.
- [ ] **UAT-HF02-03 — Chunked Native File Attachment (Zero Base64)**: Attach single, multiple, and larger files (up to 50 MiB limit, TXT/CSV/PDF); confirm UI stays responsive during 1 MiB chunked transfer and Agent reads attached content.
- [ ] **UAT-HF02-04 — General Workspace File Write**: Ask Agent to create and edit a Markdown file in the bound workspace; confirm file is persisted on disk.
- [ ] **UAT-HF02-05 — Managed Memory / Skill / Workflow Save**: Ask Agent to save Workspace Memory, Skill Draft, and Workflow Draft; confirm saved via managed authoring tools, Skill/Workflow stay Draft/inactive until user approves, and raw `.agcore/**` writes remain blocked.
- [ ] **UAT-HF02-06 — S05 Adaptive Active by Default**: Verify `system.delegate` is visible without manual env vars and read-only parallel delegation creates Child Runs with aggregated evidence.
- [ ] **UAT-HF02-07 — Policy Persistence on Restart**: Disable a tool manually, restart HDAI Desktop, and confirm the disabled setting is preserved.
- [ ] **UAT-HF02-08 — Skill / Workflow Manager Modal**: Open in both Light and Dark themes; verify opaque surface, readable inputs/buttons, and scrolling.

## B. HF01 Preservation Checks (11/18 Prior PASS)

- [ ] Native Desktop launch & clean shutdown (Job Object, 0 orphan processes).
- [ ] DTA Settings Window open / save / close / re-open without freeze + immediate Readiness refresh.
- [ ] Persistent Message Queue (serial A/B/C, cap 5, pause on failure, no unattended run on restart).
- [ ] Transmission State, Canonical Termination, Internal Config Boundary, Output Format Verification, Explicit Clarification Reply, Multi-session isolation, Server Web Host (`/admin/hd2ai-beta/`).

## C. Real Provider Performance Evaluation (PO Authenticated Only)

- [ ] Sign in to approved Provider / Model, verify Ledger, run frozen S04 vs S05 cohort (stop on first HTTP 429; no paid tier switch), and evaluate 15% reference cost reduction target.
