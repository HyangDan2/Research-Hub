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
