# CLOSE-03 진행 기록 (작업 중, 자체 검증 — 독립 QA 아님)

## 인수 (2026-12-16)
- QA3 핀: AGCore 2aa8f5f / FE 864804e / AGTools 50a0225 / Desktop ac39cb1.
- AGCore `fix/b01-s05-agentic-uat-hf03` 로컬에 미푸시 R1/R1b/R1c(d2be7c7, ee71c19, d6a9311, 읽기 페이징) 존재.
  → WP-A에 섞지 않으려고 `exp/b01-s05-hf03-close03-wpb-readpaging`(d6a9311)로 보존·푸시. 원래 브랜치는 그대로 둠(reset 안 함).
- WP-A 브랜치: AGCore·FE `fix/b01-s05-hf03-close03-wpa` (QA3 SHA에서 시작). AGTools·Desktop은 아직 변경 없음.
- Muse: CLOSE-02/QA3 대상 결과 없음(handoff 문서만) → 미수신으로 기록.
- QA3 비교용 worktree: `/Volumes/Storage/CLDWS/wt-agcore-qa3` (detached 2aa8f5f).

## Phase 0 (Mock LLM/stub DTA, 실제 AGCore+AGTools 로컬 스택)
- 하네스: scratchpad `close03/phase0/` (boot_phase0.py 계측: 요청별 재귀 list_files 수·시간, 응답 시작, 첫 SSE, 이벤트 루프 최대 지연).
- QA3, WS-L 3,000 파일:
  - 스킬 PUT 1회 31 s, 재귀 스캔 16회, 루프 정지 31 s.
  - `/commands?workspace_id` 120 s, 재귀 59회, 루프 정지 122 s. 파일 목록 248 s.
  - 클라이언트 60 s 타임아웃 발생(U04 양상).
- 근본 원인(코드): `ProjectCustomizations._files` 전체 재귀 열거 + `_display_path` 부모마다 SQL. read 호출마다 반복. async 핸들러에서 동기 실행.
- QA3 20회 전환은 3시간 이상이라 3회로 축소 측정 중(`run_qa3`). 후보는 20회로 측정 예정.

## WP-A 커밋 (AGCore `fix/b01-s05-hf03-close03-wpa`)
- f258da5 A1 .agcore 서브트리 재귀 CTE, 경로를 가져온 행에서 계산
- 35629b2 A4 /commands·런 초기화 스레드풀, 503 안정 코드(예외 문자열 미노출)
- 56c38be A1 customizations/workflow-library 핸들러 def화(스레드풀)
- addadac A2 전체 카탈로그 manifest + skill.list, workspace_catalogue_degraded
- c02fb3c A5 x-workspace-ref 스키마 기반 해석, file_resolution_failed로 업스트림 전 차단
- 테스트: tests/test_b01_s05_uat_hf03_close03.py 13건, 각 RED 확인. 전체 회귀 신규 실패 0(76F/63E 기준선 동일).
## FE (`fix/b01-s05-hf03-close03-wpa`)
- 7206049 A3 scopeCache (identity+workspace 키, generation 가드, dedupe, 무효화). tests/close03-scope-cache.test.mjs 5건.
  F06 소스 단언은 같은 불변식을 새 구현으로 검사하도록 갱신. FE 실패 55 = 기준선 동일, 신규 0.

## 남은 일
1. QA3 기준선(3회) 완료 확인 → 후보 측정: `E2E_AGCORE_SRC=/Volumes/Storage/CLDWS/AGPilot0005 PHASE0_CYCLES=20 phase0.py run_wpa wpa`.
2. A4 결정: 후보 첫 SSE p95가 500 ms 이상이면 early preparing 이벤트 구현.
3. pi 실모델: WP-A 후보 배포(refs/close03/wpa) → "스킬 뭐 있냐?", Workspace 채팅 답 전달, xlsx 분석.
4. Gate A 문서(CLOSE03_BASELINE_TRACE, CLOSE03_WPA_CLOSURE) → qa4 빌드·릴리스(DTA 포함, 기존 태그 덮어쓰기 금지).
5. WP-B는 qa4 핀에서 시작. A-06 Windows 실기기는 NOT RUN.

## pi 실모델 WP-A 점검 (2026-12-16, 자체 검증 — 독립 QA 아님)
- 라우트 hd2ai-beta-qa (nemotron-3.5-super-vl-120b-a12b, Gateway rev 169, route v3). AGCore c02fb3c, AGTools 50a0225.
  코드 `qa-code-close03-wpa`, 데이터 `upstreams-close03-wpa`, drop-in `zz-close03-wpa.conf` (이전 drop-in·코드·데이터 유지).
- 1차(out_quota25): 코퍼스 43개 → 테스트벤치 제품 한도 25파일 초과. 스캔이 25개에서 멈췄고 스킬 PUT은 413 quota_exceeded.
  **발견(F-C03-01, 후속 판정 필요):** index status가 `files_total 25, ready`로만 보고해 한도로 빠진 파일이 드러나지 않음 →
  모델이 "파일이 존재하지 않습니다"라고 답함(실제 폴더에는 있음). 신규 결함인지 QA3 기존 동작인지 확인 필요.
- 2차(out_r2, 14파일, 3회×4시나리오=12 run, 429 없음):
  - SK_list "스킬 뭐 있냐?" 3/3 completed, skill.list 1회 호출, 전역 6개 전부 답변. /commands 136–142 ms(5회).
  - WS_chat 3/3 completed, 85,000원 + 출처.
  - XLSX 3/3 completed, 서울 440 / 부산 285 정답. 모델은 office.xlsx.analyze가 아니라 workspace.read_file 사용 → A5 경로는 실모델에서 미실행.
  - XLSX_bad 3/3, 없는 파일이라고 답하고 대안 제시.
  - Workspace 스킬 활성화는 서비스 토큰이라 403 human_author_required(정상 거버넌스) → Workspace 스킬 포함 여부는 실모델 미검증(결정적 테스트로만 확인).

## ADDENDUM 02 진행 (2026-12-17)
- 인수: AGCore a6ded5e, FE ea7ec9f (원격 동일, clean). pi는 8fa8e8a(최종 아님). Research-Hub 6c6153f + 원격 Muse 문서 병합(feb4d42) 후 push.
- R07 확정: fixture는 파일 42 + 폴더 1(같은이름). "43"은 `ls | wc -l`이 폴더를 센 보고 오류. 제품 집계(발견 42/등록 25/제외 17) 정확.
  증적 `CLOSE03_ADD02/R07/fixture_manifest.tsv`(두 fixture 각 42파일 sha256).
- R01: AGCore 커밋(read_file_bytes + 패턴 없는 resolver, ambiguous_file_input, content_changed_since_sync, 메타 size 선검사).
- 남은 것: R02 캐시 hit 검증·32MiB 바이트 예산, R03 스캔 요약 영속화(watch metadata)·UNKNOWN, R06 제외 파일 read_file 구조화 오류·Run 미중단,
  R04 workflow valid fail-open 제거·[:100] 절단 제거·cursor, R05 FE identity 키(고정 'caller' 제거)·commit 가드, 최종 재측정(F04 40회, F05 20회),
  pi 최종 SHA 배포·Live, FE 실제 앱 warm paint(A-02) — 못 하면 NOT RUN, F03 BLOCKED 유지 → Gate A HOLD.
- ADD02 code complete: AGCore daee866(R01) 3230a96(R02) 62f2107(R03) 8451dcd(R06) 3708d13(R04), FE 266946e(R05), all pushed. Regression: 0 new failure IDs.
- Re-measured (Mock): commands WS-L p50 323 ms (was 17 ms), U04 under-reindex p95 0.525 s → A-04 FAIL. Suspected cause is R02 (not profiled). See CLOSE03_ADD02_CLOSURE.md.

## ADD02 REV.01 Phase B (PO GO, 2026-12-17)
- PO decisions: catalogue residual 146.5 ms accepted, SSE p95 339 ms approved, run-retention memory deferred to a separate lightweighting step, Gate A HOLD.
- Takeover: AGCore ccf2e91, FE 9e72bec, Research-Hub 193b092 (all = remote).
- pi prerequisite check: upstreams.json has only service credentials (agcore_token/agtools_token). No trusted proxy / principal_kind:user path → **F03/A-03 BLOCKED**, so QA4 cannot be released.
- Plan: deploy ccf2e91 as a new copy `qa-code-close03-wpa3` + new data root `upstreams-close03-wpa3` + drop-in `zz-close03-wpa3.conf` → R06 Live ×3, F02 XLSX Live, R01 negative Live → FE/Native items judged NOT RUN or BLOCKED.
- Phase B: deployed ccf2e91 to pi (wpa3); R06 Live 3/3 no failure / no false absence; F02 XLSX Live 3/3 (725); F04 Live OK; F03 BLOCKED, R05 real App / A-02 / A-06 NOT RUN → Gate A HOLD, QA4 not released. CLOSE03_ADD02_REV01_PHASEB/PHASE_B_REPORT.md
- 2026-12-17 PO EXCEPTION APPROVED: the existing pi HD2AI Beta (hd2ai-beta) is a PO-UAT-only environment. Deploy the WP-A candidate (AGCore ccf2e91 / FE 9e72bec / AGTools 50a0225) there and request PO UAT. Production untouched. Gate A / QA4 to be judged separately from the UAT result. Keep existing version and data, roll back by drop-in/pin.
- 2026-12-17 Beta deploy pre-check (nothing changed): Beta AGCore = hd2lab-agcore :8200 a362612 (drop-in 94); AGTools = hd2lab-agtools :8006 a3fa49a (**shared with hd2lab-agcore-public / hd2ai-public**); FE = /var/www/HD2Lab/hd2ai-beta 705e8aa. Candidate gap: AGCore 70 commits (S02–S05, +jsonschema), AGTools 9 commits (a3fa49a→50a0225: vector identity, legacy physical delete, attachment ACL). Upgrading the shared AGTools changes Public (Production) → stopped, PO decision needed.
- 2026-12-17 PO: Beta DEPLOYMENT GO, option 1 (Beta-only AGTools 50a0225 instance + AGCore ccf2e91 + FE 9e72bec). Gate A HOLD maintained.
- 2026-12-17 Beta deploy prep (nothing changed): Beta-only AGTools data = tenant default_tenant + session-attachment-* (public_tenant 7 docs excluded); r32 agtools venv reusable (requirements unchanged). AGCore ccf2e91 needs jsonschema → the r32 agcore venv (py3.11) has none; rpds-py cp311 aarch64 wheel not on the pi → asked PO for download approval.
- 2026-12-17 Beta deploy done: AGCore ccf2e91 (95-close03-wpa) + AGTools-beta 50a0225 :8016 (new) + nginx Beta document route; FE bundle 2026.12.17.1 waiting for PO assignment in Master. Public unaffected. CLOSE03_BETA_DEPLOY/BETA_DEPLOY_REPORT.md
- 2026-12-17 At the PO's request, imported FE bundle 2026.12.17.1 (sha256 d03a2262…) into the release store (릴리스 보관함) via ReleaseStore.import_archive, as hd2lab-admin. Not assigned (beta.active=2026.12.07.2). Pre-import catalog backed up as hd2ai-releases-catalog.before.json.
## WO-HD2AI-RELEASE-STORE-HF01 REV.00 (2026-12-17, PO approved, autonomous E2E)
- Goal: connect Beta (/admin/hd2ai-beta/) and Public (/HD2AI/) to the release store (hd2ai-releases.conf) so console deploy/rollback matches the live service. Remove the static bypass. Public = infrastructure fix only (register and activate the same artifact as current Production; Beta candidate is not promoted).
- Known: nginx -T does not include hd2ai-releases.conf. Beta is served by the static alias in hd2lab-ag-server.conf:`location ^~ /admin/hd2ai-beta/` → /var/www/HD2Lab/hd2ai-beta (now close03-wpa-9e72bec). Catalog: beta active 2026.12.07.2 (store has 2026.12.17.1 = d03a2262), public active 2026.11.26.1. Console check = fetch(base) header X-HD2AI-Release == digest + assets load.
- On a Production incident: restore immediately (nginx backup + reload).
- HF01 Gate A findings: Public static = /var/www/HD2Lab/hd2ai → releases/hd2ai/share-public-20261201T231053 (index.html 11-21 22:38, index-BuMFMEdd.js 817451B, css Fd86jfAy; 2 absolute refs inside the JS: /HD2AI/assets/hyangdani-avatar…png, pdf.worker…mjs). Matches no store release. Plan: find the source commit by rebuilding with base /HD2AI/ until the bytes match → then build the same commit with base ./ to make the store bundle. Releases conf to include in sites-available/default (the HTTPS server, line ~350 include hd2lab-ag-server.conf).
- HF01: cause confirmed = Server-HQ docs/HD2AI_MASTER_RELEASES.md §28 requires 'include config/nginx/hd2ai-releases.conf once in the HTTPS server', and the live nginx is missing it. Static links are the fallback when no release is assigned, by design. Gate A script scratchpad/close03/hf01/gate_a.sh (backup + Public live-bytes bundle 2026.11.21.prod import + assign beta→2026.12.17.1, public→2026.11.21.prod; assigning before the include does not change live serving).
- HF01 Gate B/C wiring done 11:5x: added include hd2ai-releases.conf at line 52 of sites-available/default (backup default.before), nginx -t OK, reload. Public /HD2AI/ 200 + X-HD2AI-Release=0121d9d0 (2026.11.21.prod = live bytes), assets/profile.js/API 200. Beta anonymous → 302 login. Remaining: Beta socket check, restart persistence, console E2E (PO session), Server-HQ docs/config, report.
- HF01: admin-auth restart → both active digests kept. Server-HQ branch fix/hd2ai-release-store-hf01 ef021a6 (ADR-0022 + HD2AI_MASTER_RELEASES live record) pushed; main merge not done. Remaining: console E2E by PO (version switch, rollback, Public), Gate D table. Note: the PO's 11:43 console deploy failure → automatic rollback = auto-recovery observed live (before the wiring).
- 2026-12-17 PO DIRECTIVE HF03 PHASE B AGENTIC LIVE UAT (L01–L15, Beta live provider, stop on 429, no Production/Public changes). Deployment confirmed: AGCore cwd close03-wpa-ccf2e91, agtools-beta close03-beta-50a0225, Beta FE store d03a2262 (2026.12.17.1). Waiting on PO for the QA account auth path and call budget (Claude does not enter passwords; no proxy-header forging).
- PO: use the existing QA account, keep the real SSO path, budget 600 model calls (all scenarios once, repeat only core/failed ones). Finding: no QA account session on the Mac/pi/Research-Hub (no cookie jar or record) → no live calls made; asked PO for the session handover method.
- QA account check: auth.sqlite3 has qa-admiral (local, role none, hd2ai-beta admiral grant, 0 sessions, never logged in). Per ADR-0021/WO-QA-API-01/03 it is a **machine-only account with browser SSO blocked**; Bearer is issued by the QA adapter; ingress /admin/hd2ai-beta-qa/api/v1 → QA upstream (testbench, route hd2ai-beta-qa). hd2ai-beta-qa-adapter.service currently inactive. No QA account exists that can log in to Beta via SSO (brand_qa_* is chairman → not for UAT). Reported options to PO.
- PO chose option 2 (new SSO QA account). Finding: Server-HQ Admin Auth has no function to create general local accounts (set_password is hd2service-only). New users are created only via Google OAuth join request (create_join_request) → chairman approval (crew + service grant). Inserting into the DB directly = bypassing auth, so not done. Reported the procedure to the PO.
- PO designated hyperdimensionaldesignlab@gmail.com as the QA account: crew, enabled, google, grants hd2ai-beta=admiral + agentplace-admin=admiral (no permission change needed). Waiting for session handover (cookie jar on the pi, 0600).
- Live UAT L00 blocker (Finding F-LIVE-01): QA account (crew, hd2ai-beta=admiral) gets nginx 403 on all Beta UI orchestrator calls (/admin/agcore/api/v1/*) → Workspace menu hidden. Cause: admin_services 'agcore' (href /admin/agcore/, access_policy admiral_only) is a separate service from hd2ai-beta, and the account has no 'agcore' grant (resolve_service_access → 403). Chairman (hd2service) passes, which is why it went unnoticed until now. No permissions changed; asked PO to decide. Model calls 0.
- PO added the agcore admiral grant to the QA account → in Chrome (tab 1092745564, QA session), /admin/agcore/api/v1/health 200 (healthy, gateway_connected), commands 200 (9), workspaces 200 (0). F-LIVE-01 temporarily worked around with the grant; root-cause fix (route mapping) still open. Model calls 0/600.
- Live UAT plan: driver = Chrome javascript_tool fetch (QA session, real SSO). Fixtures: Beta allowed root beta_test:/var/lib/hd2lab-agcore/r2-beta-workspace-scoped/{tenant}/{owner} → put the XLSX (매출 보고서 = 725), PDF, DOCX and 40+ note files there and open-folder. Record the model call count from the trace on every run; stop on 429.
- F-LIVE-02 (my packaging defect): Beta bundles 2026.12.17.1 and static close03-wpa-9e72bec were built without the Workspace, Canvas and session-attachment flags that the previous Beta (705e8aa) had (VITE_ENABLE_WORKSPACE/CANVAS/SESSION_ATTACHMENTS=true) → Workspace menu hidden. Rebuilt with the same flags as 2026.12.17.3 (sha256 ecf2e19a…, same source 9e72bec) and imported into the store. Assignment = console (PO), which doubles as the HF01 E2E.
- 12:24 PO deployed 2026.12.17.3 to beta from the console → X-HD2AI-Release ecf2e19a (HF01 Beta console deploy E2E PASS: header matches, no auto-rollback). Sidebar WORKSPACES section shown (one old session shows the banner '이 세션의 워크스페이스에 연결할 수 없습니다'). Next: fixtures → L01–L15.
- Live UAT: created QA Workspace ws_c2bf6eb0ef0d (QA-LIVE-UAT-20261217, server_managed, path r2-beta-workspace-scoped/default_tenant/~b5a41ab0…/QA-LIVE-UAT-20261217) via the product API in Chrome. Mutating requests use X-CSRF-Token from /auth/session (same as the FE, never printed).
- Live UAT round 1 (Chrome QA session, ws_c2bf6eb0ef0d, route hd2ai-beta; model calls so far 9/600, no 429):
  - L01 PASS: read_file(출장비_규정.md) → 85,000/21,000, source file named, mc 2, first SSE 0.205 s, 5.3 s.
  - L02 (needs catalogue comparison): skill.list(kind=all) → 6 global skills, 0 workspace; mc 2, 18476/1553 tok, 14.8 s.
  - L05 FAIL (criterion): answer 725 correct, but the tool was workspace.read_file(mode=direct_parse); **office.xlsx.analyze not called** (it was called on the testbench). Check whether office.* is in the Beta catalogue.
  - L06 PASS (with a finding): PDF read_file auto OK; **DOCX read_file auto → parser_failed** → retried indexed_chunks and recovered; quote correct. mc 3, 96615/1808 tok, 25.3 s. F-LIVE-03 DOCX auto parse failure.
- Driver: JS runs over 45 s hit the CDP timeout → start runs in the background and poll __qa.results.
  - L05 cause: the Beta /commands catalogue (44 tools, catalogue_status ok, service hd2ai-beta) has **no office.xlsx.* tools** (office ones are only docx.from_markdown/to_markdown). The Beta tool policy (copy of tool_policy.json) does not expose AGTools office.xlsx → policy/configuration item, needs a PO decision (not a code defect; the testbench product default exposed it). Verdict: L05 FAIL (criterion not met, answer correct).
  - L02: skill.list answer = document-comparison, document-summary, presentation-generation, report-generation, spreadsheet-analysis (+1, 6 global). Cross-check against the skill list API still to do.
  - L03 PASS: skill.load(spreadsheet-analysis) → read_file(direct_parse), followed the skill steps; mc 3, 27899/1198 tok, 27.0 s.
  - L12 PASS: list_files(notes) + find_files + read_file ×13 (12 notes + rule), table and summary correct; mc 3, 45560/1439, 17.4 s.
  - L14 (in progress): read_file → workspace.create_file(reports/매출_요약.md) **awaiting_approval (approval_required)** → also used for L10 approve/reject/cancel.
  - L13 PASS: find_files(없는파일) → list → read_file substitute (매출 보고서), says it is genuinely absent (actually absent); mc 3, 13.2 s.
  - Total model calls 20/600, no 429.
  - L14 PASS: approve(apreq_f44d0b85…) 200 → create_file completed → /reports/매출_요약.md rev 1, 1306 B, content endpoint 200 (725 / 서울 440 / 부산 285 correct). L10 approve path PASS (decision recorded in approval_decisions).
  - L10 PASS (deny/cancel): deny(apreq_7f7c…) 200 → CANCELLED, 0.1 s, no file created; cancel 200 → CANCELLED, no file created. mc 22/600. Observation F-LIVE-04 (minor): after deny/cancel the create_file trace status stays awaiting_approval (decision only reflected in approval_decisions/run status).
  - L08 PASS (first round): ws2 conversation → 120,000/30,000 from ws2's own file (wf_95f4…), no leak of ws1's 85,000; asked in ws2 about ws1's 매출 보고서.xlsx → find/list then "not in this workspace" (no data exposed across workspaces).
  - L09 round 1 = FAIL (run FAILED, tool_failed_unrecovered/content_conflict). Cause: my fixture script wrote the 22 MB file directly into an open Workspace → scan registered it mid-write (revision 1 = 18,817,345 B, sha256 093a39d6…; actual 22,020,135 B, 3368a309…). Later sync updated only workspace_file.size_bytes and did not refresh revision/hash → read_file fails check_bytes with "changed outside the workspace during this run". **F-LIVE-05 candidate**: a file that grows past the size limit after registration keeps a stale revision → every read is content_conflict, the run fails as a whole, and the message is wrong (should be file_too_large / needs re-sync). Real usage reproduces it too (copying a large file in). Needs code-path confirmation.
  - L09 re-run setup: 접근_로그.csv (> 20 MB) created in a staging dir and moved in with one atomic mv.
  - L15 FAIL (to the WP-B follow-up list; observation only, not fixed in WP-A): run-a3d16bfffd7e46ec, read_file ×2 (default 14,549 B, then offset_chars 6000 / max 32k → 177,403 B), mc 3, 85,943/2,314 tok, 28.2 s. Answer claims "read the whole file, checked all 80 chapters", but the answer stops mid-word at "SEC-50-알": 49/80 codes correct, chapters 51–80 missing, 1 cut off. Run COMPLETED, partial_reasons {} → **F-LIVE-06: incomplete answer reported as complete** (answer cut off + coverage not reported). Fixture codes follow a predictable pattern, so read vs. guessed cannot be separated (fixture limitation, use random codes when repeating).
  - L09 re-run setup: 접근_로그.csv (22,020,157 B) moved in with one atomic mv → discovered 20 / registered 19 (not registered = excluded) but excluded_count 0 → F-LIVE-07 candidate (excluded file count not shown).
  - L09b FAIL (false absence): run COMPLETED, find_files(name) → find_files(**/*.csv) → list_files, then answered "**접근_로그.csv does not exist**". The actual file is in the folder (22,020,157 B) but was not registered because it exceeds the size limit; index/status excluded_count 0 → the model got no exclusion signal. This is the L09 fail condition itself ("부재 오판"). Linked to F-LIVE-07 (excluded file not surfaced). mc 3, 34,644/641, 9.8 s.
  - L04 FAIL: run-a8b68bde1e4d4eab. "Register and activate a workflow" → skill.list + read_file, then **workspace.create_file('월간 매출 점검.md')** instead of project.workflow_draft_save/item_activate; the file body falsely says "상태: 활성화 (초안 → 활성화 완료)" (would be a false completion). I denied → cancelled, no file created. project.* is in the Beta profile and /commands, but which tools were offered that turn could not be confirmed (no logs) → F-LIVE-09 (wrong tool + risk of false activation claim). Also in this run the SSE stream ended without run.awaiting_approval (model.started 2 / completed 1) → F-LIVE-08 candidate (L11).
  - L07 PASS: conversation created via PUT /conversations/{id}/workspace (same as the FE) → attachment upload 202 → completed → run requested_refs session_attachment:att-doc_266ae61ff17f@1 → answer ZETA-7731/품질보증실 correct (mc 3, 5.3 s). Another session (same user, same Workspace): attachment text 404, run 404 file_not_found "reference is not usable for this run" (isolation PASS). Workspace file reference (wf_493b…) → read_file → 85,000 correct. Minor: first call document.read_chunk(chunk_id "0") invalid_request → wasted call (F-LIVE-10, minor).
  - **F-LIVE-07 root cause confirmed (code, ccf2e91)**: app/workspace/sync.py:39 `_EXCLUSION_REASONS = {"file_limit": "quota_exceeded", "unreadable": "unreadable"}` — the `file_too_large` scan error is not counted as an exclusion → excluded=0, not in excluded_paths → the R06 guard in tools.py:~915 ("exists but outside the registered range; do not say it does not exist") does not fire → false absence in L09b.
  - **F-LIVE-05 root cause confirmed (code)**: sync.py `_refresh_existing`, branch where an existing file becomes file_too_large: updates only size_bytes/ext_mtime/synced_at + index FAILED; revision/content_hash stay stale → read_file hashes all bytes → check_bytes content_conflict ("changed outside … during this run", wrong message) → tool_failed_unrecovered, run FAILED.
  - Repeat round 1 attempt: all 16 runs 422 because of the '#' in my conversation_id (driver bug, 0 model calls). Restarted after fixing.
- Repeat results (rounds #2/#3, mc total 84/600, no 429):
  - L01 3/3 PASS · L03 3/3 PASS (skill.load each time) · L12 3/3 PASS (#2 has an unneeded find_files) · L13 3/3 PASS.
  - L05: answer 725 correct 3/3, but office.xlsx.analyze 0/3 (not in the Beta catalogue) → criterion FAIL.
  - L06 2/3: DOCX read_file auto → parser_failed 3/3 (F-LIVE-03). #2 repeated the same call → repeated_failure → **run FAILED**. The venv has docx/fitz/openpyxl, but pypdf/pdfplumber are MISSING (/opt/hd2lab-close03/agcore-venv = copy of the r32 venv) → check whether this is a deployment-environment cause.
  - L09b 0/3: false absence repeated (F-LIVE-07 confirmed).
  - L15b (random codes): #2 COMPLETED with 8/80 codes, #3 COMPLETED with 30/80 (read_file max_tokens 32000 → 152,033 B, 1 read). F-LIVE-06 reproduced.
  - F-LIVE-08 reassessed: the SSE drops (L04, L15b#2, L15b#3) are event_bus subscriber_queue_size 256 overflow → by design the server closes the stream, and the FE reconnects with Last-Event-ID via /runs/{id}/events (agentClient.ts:770–812). My driver had no reconnect = driver limitation. Live reconnect check under way (L11-reconnect).
- **F-LIVE-07 surgical fix (local, not deployed, not committed)**: sync.py `_EXCLUSION_REASONS` += file_too_large, scan partial set += file_too_large; tools.py excluded-path guard extended to FILE_TOO_LARGE + error code mapping. New test test_live07_… FAIL before the fix (excluded 0) → close03 suite 44 passed after the fix. Full regression running.
- L11 PASS (reconnect check): run-2b43d5c36efa462f, stream ended on overflow at event 374 → GET /runs/{id}/events + Last-Event-ID 200 → run.completed received, dup 0, out-of-order 0, terminal 24.3 s, first SSE 0.19–0.39 s over the whole UAT. Same run L15 27/80 codes (F-LIVE-06, 4th occurrence).
- F-LIVE-07 fix full regression (AGCore, --ignore=bench,qualification --continue-on-collection-errors): 76 failed / 1224 passed / 176 skipped / 63 errors, **NEW FAILURES none** vs. baseline_fail (+1 passed = new test).
- **F-LIVE-03 root cause confirmed (AGTools 50a0225)**: agtools-beta log, POST /api/v1/knowledge/read-inline 500 — docx_engine.py:95 _paragraph_node Locator(section) ValidationError string_too_long (> 512, "1장 숙박비 > 2장 ... > 46장 고객 응대"). Cause docx_engine.py:204–207: level ≥ 2 sibling headings keep being appended to section_path. AGCore reports it as parser_failed "parser unavailable (provider_unavailable)".
  - Surgical fix (local AGTools worktree fix/b01-s05-agentic-uat-hf03, not committed or deployed): ancestor-chain heading stack. New test test_live03_… FAIL before (ValidationError) → docx-related 25 passed after; the real 운영매뉴얼.docx parses (244 nodes, 121 headings, longest section 10 chars). Full regression running.
- F-LIVE-03 fix full regression (AGTools, --continue-on-collection-errors): before 2 failed / 251 passed → after 1 failed / 252 passed, **NEW none** (the remaining 1 failure is pre-existing).
- L02 PASS: answer 6 global skills + 7 library workflows + workspace-scope 0 = exact match with /commands dynamic.skills (6) / workflows (7).
- L05 cause confirmed: the Beta tool policy (/var/lib/hd2lab-agcore/close03-beta/tool_policy.json, copy of the shared one) has office.xlsx.analyze in the AGTools provider manifest, but the beta-r2 profile bound to hd2ai-beta (32 tools) has **no office.* tools** → not exposed. Configuration item (enabling it = Beta-only policy change, PO decision).
- Repeats, part 2: L04 #2 gateway_output_limit FAILED, #3 create_file('workflows/월간-매출-점검.md') denied → L04 0/3. L14 #2/#3 file created, but an unrequested Canvas artifact → artifact_verification_failed → run FAILED (F-LIVE-11). L10 deny/cancel 2nd round PASS.
- Totals: 41 runs, server model_dispatches **105/600**, 429 0. Raw evidence CLOSE03_LIVE_UAT/raw/qa_live_uat_raw_20261217.json (uploaded to the QA Workspace through the product file API, then copied).
- Fixes pushed: AGCore 41ef569 (F-LIVE-07), AGTools 520d895 (F-LIVE-03). Not deployed.
- **Public impact found**: catalog public.active=2026.12.17.3 (previous 2026.12.17.1). nginx access log: PO console (iPhone) PUT /admin/hd2ai-master/api/services/public/release 11:59:22, 12:24:27. Public serves the Beta build → "Canvas 열기" button visible (does not work). Claude made no change; restore (2026.11.21.prod) needs a PO decision.
- Report: CLOSE03_LIVE_UAT/LIVE_UAT_REPORT.md. Engineering Live QA = FAIL (conditional), 9 PASS / 1 PASS-with-findings / 5 FAIL.

## 2026-12-17 WP-A LIVE DELTA CLOSURE (정정 지시)
- FE a19cf9a / store 2026.12.17.4 (Beta·Public), Server-HQ 6b0f75a (Beta AGCore 경로, 프로필 features), AGCore 41ef569·AGTools 520d895 Beta 배포, beta-r2 += office.xlsx.analyze.
- Live Delta QA 25 run, 62 model calls (누적 167/600), 429 0. L05 3/3, L06 3/3, L09b 부분, L04 0/3, L14 파일 3/3, L15b 0/2, 회귀 L01/L07/L10 PASS.
- 신규 F-LIVE-12 교정 AGCore ce8a9fb (Beta 미배포, 승인 대기). 보고: CLOSE03_WPA_LIVE_DELTA/LIVE_DELTA_REPORT.md

## 2026-12-17 Lean Engineering D01–D06 (자체 검증)
- 후보: AGCore 9c0bad0, FE ce070d4 (store 2026.12.17.5, Beta만), AGTools 520d895, Server-HQ 6b0f75a, beta-r2 += workflow_draft_save/item_activate.
- D01 Workflow 등록·활성화·실행 PASS(1회), D02 Local Browser PASS(교정 3건), D03 PASS, D04 PASS(Run 1/3 PARTIAL, 2건 모델 출력/timeout), D05 PASS, D06 FAILED 원인 교정·미요청 Canvas 1/3 잔존.
- 회귀 신규 실패 0(AGCore·FE). 모델 호출 약 231/600, 429 0. Gate A 조건부. 보고: CLOSE03_LEAN_D01_D06/REPORT.md

## 2026-12-17 WP-A 종료 · WP-B 인계 (PO 지시 "WP-A Closure & WP-B Handoff")
- PO 승인: WP-A CONDITIONAL PASS. QA4 후보 고정: AGCore 9c0bad0, AGTools 520d895, FE ce070d4 (store 2026.12.17.5), Server-HQ 6b0f75a, 증적 2d8c660. 패키지 미빌드, main 병합·Production HOLD.
- 문서: WP_A_FINAL_CLOSURE.md, WP_B_CODEX_HANDOFF.md, WO-B01-S05-HF03-WPB-REV00.md, WPA_FINAL/(매니페스트·회귀 기준선).
- WP-B 담당 Codex로 변경. Claude WP-A 세션 종료(WP-B 미착수).
