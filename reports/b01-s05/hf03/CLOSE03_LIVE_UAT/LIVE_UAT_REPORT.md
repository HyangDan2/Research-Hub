# HF03 Phase B — Agentic Live UAT Report (HD2AI Beta, Live Provider)

- Date: 2026-12-17 (KST). Executed by: Claude (Engineering self-verification, **not independent QA**).
- Verdict: **Engineering Live QA = FAIL (conditional)** — 9 of 15 scenarios PASS, 5 FAIL, 1 PASS-with-findings. Two confirmed product defects got surgical fixes (not yet deployed to Beta).
- Human PO UAT and the final Gate A approval stay with the PO; QA4 is not issued.

## 1. Environment and conditions

| Item | Value |
|---|---|
| Service / URL | HD2AI Beta `https://hd2lab.duckdns.org/admin/hd2ai-beta/` |
| FE | Release Store `2026.12.17.3` (sha256 `ecf2e19a…`, source FE 9e72bec, Workspace/Canvas/session attachment flags on — see F-LIVE-02) |
| AGCore | `ccf2e91` (`hd2lab-agcore`, :8200) |
| AGTools | `50a0225` (Beta-only `hd2lab-agtools-beta`, :8016) |
| Route / model | `hd2ai-beta` — nvidia `nemotron-3.5-super-vl-120b-a12b`, gateway contract rev 171 / v5, context 131,072 / output 32,768, reasoning on |
| Account | Existing QA account (Google SSO, crew). Real SSO path; no auth bypass or trusted-header forgery. One PO-added grant: `agcore=admiral` (F-LIVE-01) |
| Driver | Page-context `fetch` in Chrome with that session. Same headers and body as FE `agentClient` (`X-HD2Lab-Service`, `X-CSRF-Token` from `/auth/session`; values not recorded) |
| Fixtures | QA Workspace `ws_c2bf6eb0ef0d` (XLSX 725, PDF, DOCX, 12 meeting notes, rules file, 22 MB CSV ×2, 80-chapter document ×2) + isolation Workspace `ws_5097d34877fd`. No other user data touched |
| Model calls | **105 / 600** (server `usage.model_dispatches` total, 41 runs). Plus 19 requests rejected before the model (0 calls). **HTTP 429: 0** |
| Production/Public | No changes by Claude (Public impact is in §5) |

## 2. Scenario results

| ID | Scenario | Runs | Verdict | Trace / output evidence |
|---|---|---|---|---|
| L01 | Workspace general question | 3/3 | **PASS** | `read_file(출장비_규정.md)` → 85,000 / 21,000, source file named. 2 mc, 5–7 s |
| L02 | Global/Workspace Skill discovery | 1/1 | **PASS** | `skill.list(all)` → 6 skills + 7 workflows + workspace 0 = exact match with `/commands dynamic` |
| L03 | Skill execution | 3/3 | **PASS** | `skill.load(spreadsheet-analysis)` → `read_file(direct_parse)`, followed the skill steps. 3 mc, 17–27 s |
| L04 | Workflow register / select / run | 0/3 | **FAIL** | #1, #3 `workspace.create_file('월간 매출 점검.md' / 'workflows/…md')` (not `project.workflow_draft_save`). The body falsely says "활성화 완료" (activation done) → denied, no file. #2 `gateway_output_limit` FAILED (F-LIVE-09) |
| L05 | Excel data analysis | 3/3 answers correct | **FAIL (criterion)** | Answer 725 correct 3/3, but `office.xlsx.analyze` **0 calls**: not in the Beta `beta-r2` tool profile (configuration) |
| L06 | PDF/DOCX read & search | 2/3 | **FAIL** | PDF OK. DOCX `read_file(auto)` **parser_failed 3/3** (F-LIVE-03). #1/#3 recovered via `indexed_chunks`; #2 retried the same call → `repeated_failure` → run FAILED |
| L07 | File & session attachments | 1/1 | **PASS** | Attachment upload → `session_attachment:att-doc_266ae61ff17f@1` → answer correct. Another session: text 404, run 404 `reference is not usable for this run`. `wf_` reference OK |
| L08 | Switching sessions across Workspaces | 1/1 (2 runs) | **PASS** | ws2 → its own file 120,000/30,000 (no leak of ws1's 85,000); ws1's xlsx asked from ws2 → "not here" |
| L09 | Querying a quota-excluded file | 0/4 | **FAIL** | #0 (fixture race) content_conflict → run FAILED (F-LIVE-05). #1–3 (`접근_로그.csv` > 20 MB, atomic mv) **"file does not exist" 3/3 = false absence** (F-LIVE-07) |
| L10 | Approval-required actions | approve 3 · deny 3 · cancel 2 | **PASS** | approve → file created; deny → CANCELLED, no file; cancel → CANCELLED, no file. Decisions recorded in `approval_decisions` |
| L11 | Streaming | all runs + reconnect 1 | **PASS** | First SSE 0.19–0.39 s. Queue overflow (256) closes the stream → `/runs/{id}/events` + `Last-Event-ID` reconnect 200 → `run.completed`, duplicates 0, out-of-order 0 |
| L12 | Multi-step task | 3/3 | **PASS** | `list_files(notes)` + `read_file` ×13 → table / summary correct (#1 has one unneeded `find_files`) |
| L13 | Recovery from a mid-run failure | 3/3 | **PASS** | `find_files` → `list_files` → substitute file read, says the target truly does not exist (it really doesn't). No false completion |
| L14 | Output creation | 3/3 files created | **PASS with findings** | #1 COMPLETED. #2/#3 created a Canvas artifact nobody asked for → `artifact_verification_failed`, **run FAILED** even though the requested file was created (F-LIVE-11, Canvas follow-up) |
| L15 | Full summary of a large document | 0/4 | **FAIL (WP-B follow-up)** | 80 chapters, 1–2 reads (152–177 KB). Answers cut off: 49 / 8 / 30 / 27 of 80 codes. Says "read all 80 chapters", COMPLETED, no partial (F-LIVE-06) |

## 3. Findings

| ID | Severity | Summary | Root cause / status |
|---|---|---|---|
| F-LIVE-01 | High (configuration) | Every `/admin/agcore/api/v1/*` call is nginx 403 for a non-chairman Beta user → Workspace menu hidden | `/admin/agcore/` = service `agcore` (`admiral_only`); Beta users only have `hd2ai-beta`. Worked around with a grant for the QA account only. **Route mapping fix needed (PO decision)** |
| F-LIVE-02 | High (my packaging defect) | Beta bundle 2026.12.17.1 built without Workspace/Canvas/attachment flags | Fixed by rebuilding `2026.12.17.3` with the same flags as the previous Beta (705e8aa). The static release `close03-wpa-9e72bec` has the same defect (not served) |
| **F-LIVE-03** | High (defect, confirmed) | DOCX `read_file(auto)` parser_failed every time | AGTools `docx_engine.py:204` appends sibling headings to the path → `Locator.section` > 512 → read-inline 500. **Fixed: AGTools `520d895`** (not deployed) |
| F-LIVE-04 | Low | After deny/cancel the `create_file` trace status stays `awaiting_approval` | Decision only shows in `approval_decisions` / run status. Recorded |
| F-LIVE-05 | Medium (defect, confirmed) | A file that grows past the size limit after registration keeps a stale revision/hash → every read is `content_conflict` ("changed outside the workspace" — wrong message), run FAILED | `sync.py _refresh_existing` file_too_large branch updates only size. Not fixed (needs a read-path change). Proposed for the next surgical fix |
| **F-LIVE-07** | High (defect, confirmed) | A file over the size limit is reported as "does not exist" (false absence) | `sync.py _EXCLUSION_REASONS` lacks `file_too_large` → excluded 0. **Fixed: AGCore `41ef569`** (not deployed) |
| F-LIVE-06 | High (WP-B follow-up) | Long answer cut off but COMPLETED, says "read all of it", no partial flag | Answer stops around ~1–2 KB. Linked to the output-limit path (`gateway_output_limit` in L04#2). **Not fixed in this WP-A per the directive** |
| F-LIVE-08 | — | SSE ended early (3 runs) | **Not a product defect**: by design the stream closes on queue overflow and the FE reconnects with Last-Event-ID. Driver limitation, confirmed live (L11) |
| F-LIVE-09 | High | Workflow registration uses the wrong tool (`create_file`) + body falsely claims "activation done" | Could not confirm which tools were offered that turn (no logs). Risk of false completion. Next step needs an exposure trace |
| F-LIVE-10 | Low | `document.read_chunk(chunk_id "0")` invalid_request → one wasted call | Recorded |
| F-LIVE-11 | Medium (Canvas follow-up) | "Save as a file" request also creates a Canvas artifact nobody asked for → artifact_unverified → run FAILED even though the file was created | Canvas exposure / verification mismatch → Artifact Explorer / WP-B follow-up |

Duplicate tool calls: L12#1 extra `find_files` and L07 failed `read_chunk` (minor). No hardcoding, workaround execution or system-generated tool calls observed. False completions: L04 (activation-done text in the file body — denied, so not executed) and L15 (cut-off answer reported as complete).

## 4. Surgical fixes (confirmed defects only; Live re-test not yet done)

| Fix | Repo / SHA | Change | Verification |
|---|---|---|---|
| F-LIVE-07 | AGCore `fix/b01-s05-hf03-close03-wpa` **41ef569** | `sync.py` exclusion reason + partial set; `tools.py` R06 guard includes FILE_TOO_LARGE + error-code mapping | New test FAIL before (excluded 0) → PASS after. close03 44 passed. Full suite 76F/1224P/63E, **no new failures** |
| F-LIVE-03 | AGTools `fix/b01-s05-agentic-uat-hf03` **520d895** | `docx_engine.py` ancestor-chain heading stack | New test FAIL before (ValidationError) → PASS after. The real 운영매뉴얼.docx parses. Full suite before 2F/251P → after 1F/252P, **no new failures** |

Both are pushed. Not deployed to the pi QA bench or Beta (needs approval).

## 5. Public impact observed during the UAT (not caused by Claude)

- `catalog.json` assignments: `public.active = 2026.12.17.3`, `previous = 2026.12.17.1`. `/HD2AI/` serves header `ecf2e19a…`.
- nginx access log: the PO's console session (iPhone) issued `PUT /admin/hd2ai-master/api/services/public/release` at **11:59:22** and **12:24:27**, each right after a Beta deployment.
- Effect: Public serves the Beta build (public profile, `isPublic` = true, so Workspace sessions and admin paths are off), but the profile has no `features`, so the build flags apply and a non-working **"Canvas 열기" button** is shown.
- Recovery: "직전 복원" (restore previous) goes to `2026.12.17.1`, also a Beta build, so the console must explicitly deploy **`2026.11.21.prod`**. Claude made no Public change per the directive.

## 6. Remaining Human PO UAT items

1. Restore Public to `2026.11.21.prod` (console) and re-check.
2. F-LIVE-01 route-mapping decision (give Beta users AGCore access, or map `/admin/agcore/` to `hd2ai-beta`).
3. Approve deploying the fix SHAs (41ef569, 520d895) to the QA bench → Beta, then re-run L06 / L09 three times each.
4. L05: add `office.xlsx.analyze` to the Beta `beta-r2` tool profile (Beta-only policy file).
5. HF01 Gate D console E2E (Beta: deploy and restore; Public: deploy and restore; independence check).
6. PO's own hands-on UAT (Windows Desktop and real UI flows) and the final Gate A decision.

## 7. Evidence

- `raw/qa_live_uat_raw_20261217.json` — per run: run_id, conversation_id, status / outcome / error, server model_dispatches, first SSE / terminal time, input/output tokens, tool trace (args ≤ 100 chars), answer head (300 chars). No tokens or cookies.
- `raw/l15b_truth_codes.json` — L15b random check codes (ground truth).
- `raw/agcore_live07_*`, `raw/agtools_live03_*` — regression summaries and failure lists.
- Running log: `../CLOSE03_PROGRESS.md`.
