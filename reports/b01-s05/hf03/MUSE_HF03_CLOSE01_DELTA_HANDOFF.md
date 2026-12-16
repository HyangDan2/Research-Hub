# Muse — Independent Delta Check Request: HF03 QA1 → QA2 (CLOSE-01)

Claude's results are an engineering self-audit. This request asks for an independent check of the delta only. H11 also needs a check: no Muse QA5 or HF03 report was received.

## Scope (diffs)

| Repo | Diff | Area |
|---|---|---|
| AGPilot0005 | `f3783ad..bc59460` | `app/runtime/runner.py` (approval_decisions), `app/api/commands.py` (catalogue_status, rules parity, skill checksum/conflicts), `app/runtime/truthfulness.py` (path-exact claims), `app/library/managed_authoring.py` (unbound preview), `app/api/agent.py`, `app/schemas/agent.py` |
| AGPilot0011 | `8f897ed..da712e7` | `hd2ai-shared/agentClient.ts` (submitApprovalDecision), `hd2ai-beta/src/App.tsx`, `AgentRunPanel.tsx`, `services/tools/toolGuide.ts` (commandSupport), `workspace/*` |
| AGPilot0017 | `6fcf34d..092fd81` | pins only |

Release: `b01-s05-native-uat-hf03-qa2` (SHA256SUMS in the release and in `CHECKSUMS_QA2.sha256`).

## What to check (expected result)

1. **F01** Approve, then cut the network after the POST: the card shows "applied" only when `GET /agent/runs/{id}` has `approval_decisions` with that approval_id. Otherwise it shows "결과를 확인할 수 없습니다" and nothing is re-sent. Total wait is no more than about 30 s. Cancel → no read, no re-send. The same holds for a restored card and a child-run card.
2. **F02** Add a Workspace rule that denies a tool: `/commands?workspace_id=` shows `rule_denied`, and a run in that Workspace cannot use the tool.
3. **F03** Type `/rules`, `/mcp`, `/verify`, `/canvas` or an alias: the command is refused with a reason and nothing is sent to the agent. `/workflows` and `/skills` open the picker.
4. **F04** A skill's `checksum` in `/commands` equals the runtime package checksum. A Workspace skill with a Library name appears in `skill_conflicts` and as a notice.
5. **F05** The answer claims `folderA/report.md` but the write was `folderB/report.md` → warning. Ambiguous → "확인할 수 없습니다". A real write to the same path → no warning.
6. **F06** Stop AGTools: `catalogue_status.state` is partial or unavailable, the UI shows an error and retry, never an endless "loading". Switch Workspaces: the old catalogue is not shown.
7. **Q11 / H11** Activation preview: per-file name, size and sha256; >800 characters; reference files added, edited or deleted after the request → "changed" and no activation; no bound checksum → "unbound" and no activation.
8. **Regression** 0 new failures by test ID vs QA1 (AGCore 139 IDs, FE 55 IDs).

## Not yet verified (call these out)

Windows GUI, Linux hosts, live provider runs, the Q13 duplicate-read trace, and a non-loopback AGTools URL (unsupported by contract).
