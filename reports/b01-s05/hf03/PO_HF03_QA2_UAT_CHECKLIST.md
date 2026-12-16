# PO UAT Checklist — `b01-s05-native-uat-hf03-qa2`

- **Candidate**: `b01-s05-native-uat-hf03-qa2` (Prerelease; QA1 and every earlier candidate preserved unchanged). Run this **after the Muse delta check of QA1 → QA2**.
- **Primary package**: `HDAI-B0.1-win-x64.zip` (SHA-256 `7ef2f04f1e321b1d5796a701d422baa003584974e2ce7ea45fa2aa7ad3e4cc60`)
- **Windows `HDAI.exe`**: the QA3 binary is reused (`9a9ed274…a693`). The CLOSE-01 FE and AGCore are in the package under `app/components/`.
- **Install**: same as before — unzip and run `HDAI.exe`. Existing user data is kept (no reset, no new migration).
- **Real providers**: only within the approved closed-network scope. External provider calls during engineering verification: 0.
- The QA1 checklist (`PO_HF03_UAT_CHECKLIST.md`, P01–) is still valid; run it with the qa2 package. CLOSE-01 adds:

## C. CLOSE-01 additions
- [ ] **C01 — Approval when the connection is lost (F01)**: in a run that needs approval, cut the network right after pressing Approve (or slow the server). Within about 30 s the card says the decision was applied (only if the server recorded it) or "승인 결과를 확인할 수 없습니다 … 다시 보내지 않았습니다". It never re-approves on its own. Reopen the conversation (restored card) and check a sub-agent approval the same way.
- [ ] **C02 — Commands this app cannot run (F03)**: type `/rules`, `/mcp`, `/verify`, `/canvas` and press Enter. A reason is shown and nothing is sent to the agent. Show the same commands in `/` and the `+` menu (disabled, with the reason). `/workflows` and `/skills` open the picker.
- [ ] **C03 — Tool list failure (F06)**: stop AGTools (or simulate a failure). The `+` menu shows "도구 목록을 불러오지 못했습니다" or "일부 도구 목록…" with retry, never endless "불러오는 중". When there are no commands it says "사용할 수 있는 명령이 없습니다". Switching Workspaces does not show the previous Workspace's list.
- [ ] **C04 — Workspace rules in the list (F02)**: deny a tool in a Workspace rule. In that Workspace the tool shows as unavailable ("규칙에서 허용되지 않았습니다"), and a run does not use it.
- [ ] **C05 — Skill identity and conflicts (F04)**: add a Workspace skill with the same name as a Global skill. A notice says it is not used (same name as a Global skill). Edit a skill's content without changing its version; the selection follows the new content.
- [ ] **C06 — Save claims (F05)**: ask the agent to save `folderA/report.md` when `folderB/report.md` already exists. A warning appears unless that exact path was written. A real save shows no warning.
- [ ] **C07 — Activation preview (Q11/H11)**: during activation approval, the card lists every file (name, size, SHA-256). Change a reference file after the request → the card says "changed" and activation is refused.

## D. Not covered by engineering
Windows GUI, live provider behaviour, Linux hosts, duplicate `workspace.read_file` (Q13), and a remote AGTools address (unsupported by the deployment contract).
