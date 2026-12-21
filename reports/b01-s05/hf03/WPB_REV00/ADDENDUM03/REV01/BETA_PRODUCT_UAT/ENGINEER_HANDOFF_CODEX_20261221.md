# Engineer Handoff — Antigravity(나래) → Codex (`B0.1 S05 HF03 WP-B`)

- **인계 일시:** 2026-12-21 22:48 KST (`2026-12-21T13:48Z`)
- **인계 범위:** `WO-B01-S05-HF03-WPB-REV00` (B1–B6 본루트 Live 및 맥 HDAI `AGPilot0017` 이관 재실행 현상태 일체)
- **SSoT / 보고 이슈:** `HyangDan2/Research-Hub#10` (및 `#12`)
- **현재 공식 판정:** **`WP-B REJECTED / QA4 HOLD` 유지 · `H01–H12 NOT RUN` 유지**

---

## 1. 브랜치·SHA·격리 작업 디렉터리 현황 (전부 `dirty: 0`, 푸시 완료)

원본 동결 저장소(`/Users/jhshim/AGWS/HDAI/AGPilot0005`, `AGPilot0006`, `AGPilot0010`, `AGPilot0011`, `AGPilot0017`, `CDXPilot0007`, `Research-Hub`) 및 `main` / 동결 브랜치(`fix/b01-s05-hf03-wpb-addendum03-rev01`)는 **무변경 보존** 상태입니다.

| 구성요소 | 격리 작업 경로 | 브랜치 | HEAD SHA | 배포/실행 대상 SHA | 비고 |
|---|---|---|---|---|---|
| **AGCore (`AGPilot0005`)** | `/Users/jhshim/AGWS/HDAI/Antigravity-WPB/agcore-ro` | `fix/b01-s05-hf03-wpb-orchestration-s2` | `6f640439619d979a4e6c3003a2f6a3f5d4a8602a` | **`767d7d611cfe14fa564d2fed241b5cd4d2408cd9`** | `6f64043`은 `767d7d6` + L1 보완 E2E 테스트 전용(+144줄, `app/` diff 0줄) |
| **DTA (`CDXPilot0007`)** | `/Users/jhshim/AGWS/HDAI/Antigravity-WPB/dta-ro` | `fix/b01-s05-hf03-wpb-dta-stream-taxonomy` | `2e65d05966c550d7c88c626198a7073c73e0fad2` | **`2e65d05966c550d7c88c626198a7073c73e0fad2`** | 2파일 +17/−1 (`api.py` 스트리밍 터미널 청크 + `service.py:179` `taxonomy.status_for`), DTA 테스트 114/114 passed. **PO 공식 이슈 승인 미결(§4.1)** |
| **Research-Hub** | `/Users/jhshim/AGWS/HDAI/Antigravity-WPB/rh-ro` | `fix/b01-s05-hf03-wpb-600s-b1` | `4ff85f8` (+ 본 문서 커밋) | — | B1–B6 본루트 + 맥 HDAI 1차(1K) + 맥 HDAI 2차(32K) 원시 증적 전부 포함 |
| **HDAI (`AGPilot0017`)** | `/Users/jhshim/AGWS/HDAI/Antigravity-WPB/hdai-wpb-767d7d6` | (격리 실행본) | `b5862d1538cc501067ca833f3f444423ad48cd67` | `b5862d1` | `HDAI_STRICT_COMPONENTS=1`, `AGCore 767d7d6` + `DTA 2e65d05` + `AGTools 33561cd` + `FE c05d341` |

---

## 2. 게이트별 검증 현황 (HTTP 429 전 구간 0건)

| 시나리오 / 게이트 | 환경 | 최종 상태 | 핵심 결과 및 원시 증적 |
|---|---|---|---|
| **B1 (G1/G2)** | Pi HD2AI Beta (`hd2ai`/`hd2service`) | **3/3 PASS (회귀 증거 확정)** | 전 회차 `COMPLETED` · 80/80 · ≤600초 (314.29 / 599.50 / 518.70초) · 허위 완료 0 · 429 0. [`LIVE_MAIN_ROUTE_767D7D6/`](./LIVE_MAIN_ROUTE_767D7D6/REPORT.md) (`#7904620223`) |
| **B2 (G2)** | Pi HD2AI Beta (`hd2ai`/`hd2service`) | **3/3 PASS (Duet PASS)** | 전 회차 `COMPLETED` · Coverage `1.0` · 80/80 · 허위 완료 0 (329.75 / 150.80 / 320.71초). [`LIVE_MAIN_ROUTE_767D7D6_B2_B6/`](./LIVE_MAIN_ROUTE_767D7D6_B2_B6/raw) (`#7906447826`) |
| **B4 (G4)** | Pi HD2AI Beta (`hd2service`) | **9/9 조건부 PASS (Duet)** | `steps(2)` · `tools(2)` · `time(30s)` 각 3회 REST·`OutcomeEvent` 100% 일치(SSE·UI 캡처 미첨부로 조건부). 원래 예산(`20/16/600s`) 원복 완료. (`#7907360303`) |
| **B3 (G3)** | 맥 HDAI (`AGPilot0017`) | **BLOCKED (FE 가로채기)** | `AGPilot0011/hd2ai-beta/src/services/tools/toolGuide.ts:150–157`의 `isToolGuideQuery()`가 표준 B3 프롬프트의 `"설명"` + `"도구"`를 `/tool-guide`로 가로채 백엔드 호출 0건. 최소 교정안(153–156행 키워드 휴리스틱 제거) `#7913287511`에 제출, **PO 승인 대기**. |
| **B5 (G5)** | 맥 HDAI 32K (`max_output_tokens=32,768`) | **FAIL (Markdown 9회) + 6회 NOT RUN** | `60k`: 2/2 · 0/2(`PARTIAL`/본문 완료 주장) · 1/2(`COMPLETED` **허위 완료**), `150k`: **3/3 PASS**, `300k`: 2/2(`PARTIAL`) · 0/2(NVIDIA 503 `FAILED`) · 2/2(`COMPLETED`). `PDF` 3회·`DOCX` 3회는 MCP `upload_file` 제한으로 NOT RUN(Human Officer 개별 세션 수동 첨부 대기). [`LIVE_MAC_HDAI_767D7D6_32K/raw/`](./LIVE_MAC_HDAI_767D7D6_32K/raw) (`#7914121656`) |
| **B6 (G6)** | 맥 HDAI 32K (`max_output_tokens=32,768`) | **FAIL (0/3 완료)** | 32K 적용으로 1차(1,024 상한)의 HTTP 422 47건은 완전 해소(0건). `B6-1`: `tool_call_budget_exceeded` 0/3 정직 고지, `B6-2`: `PARTIAL` **2/3 코드** 포함(요약 `16,384`/에이전트 `32,768` 자동 선택 확인, 세그먼트 NVIDIA 503 2건), `B6-3`: NVIDIA 503 `FAILED` 0/3. (`#7914121656`) |
| **임베딩 (`nvidia/nemotron-3.5-embed-8b`)** | 맥 HDAI (`ws_fe8ace66f742`) | **불성립 (422, `active_vectors=0`)** | `keyword_only=3`, `missing_vectors=386`. DTA `inference.py:57–64`가 비-200 응답 본문을 폐기해 NVIDIA 원문 오류 JSON 미확보(코드 수정 금지 오더 준수). (`#7913287511`) |
| **L1 보완 테스트** | 로컬 pytest (Mock/스텁) | **77 passed / 0 failed (참고 증거)** | `tests/test_wpb_stage2_offload_job_routing.py::test_l1_e2e_langgraph_runtime_segment_retry_split_on_length_completes` (`6f64043`, `app/` 0줄 변경) |

---

## 3. 실행 중인 로컬/서버 환경 상태 (비밀·키·토큰 미기재)

### (1) 로컬 맥 HDAI (`AGPilot0017` 격리 스택 — 현재 실행 중)
- **URL:** HDAI UI `http://127.0.0.1:8780` · DTA 콘솔 `http://127.0.0.1:8767` · AGCore `http://127.0.0.1:8782` · AGTools `http://127.0.0.1:8781`
- **PID:** `dta=37515`, `agtools=37516`, `agcore=37531`, `shell=37538`
- **상태 디렉터리:** `/Users/jhshim/AGWS/HDAI/Antigravity-WPB/hdai-wpb-767d7d6-state`
- **바인딩 워크스페이스:** `ws_fe8ace66f742` → `/Users/jhshim/AGWS/HDAI/Antigravity-WPB/WP-B-Corpus` (`규정집_60k.md`, `규정집_150k.md`, `규정집_300k.md`, 3/3 키워드 `READY`)
- **B5 첨부파일 준비 경로 (Finder 표시 가능):** `/Users/jhshim/AGWS/HDAI/Antigravity-WPB/b5_attachments/` (`감사보고서.pdf` `DELTA-2619`, `운영매뉴얼.docx` `ECHO-3348`)
- **적용 설정:** `ready=true`, `context_tokens=262,144`, `max_output_tokens=32,768` (Human Officer API 키 메모리 유지 중 — **DTA 재기동 시 키 재입력 필요**)
- **기동/중지 명령:**
  ```bash
  CAND=/Users/jhshim/AGWS/HDAI/Antigravity-WPB/hdai-wpb-767d7d6
  STATE=/Users/jhshim/AGWS/HDAI/Antigravity-WPB/hdai-wpb-767d7d6-state
  HDAI_STRICT_COMPONENTS=1 HDAI_APP_DIR="$CAND" HDAI_HOME="$CAND/.venv" PYTHONPATH="$CAND" \
    "$CAND/.venv/bin/python" -P -m hdai.cli --state-dir "$STATE" status  # 또는 stop / start --no-open
  ```

### (2) Pi HD2AI Beta (`raspberrypi`, SSH ControlMaster `-S ~/.ssh/cm-pi@192.168.219.122:22`)
- `hd2lab-agcore.service`: `PID 172138` (`767d7d6`, `runtime_config.json` `20 / 16 / 600.0s` 원복 완료)
- **보호 서비스 PID 무변경:** `hd2lab-agcore-public=4429`, `hd2lab-ai-gateway=51519`, `hd2lab-agtools-beta=81511`, `public-safe` 8도구 및 모든 롤백(`close03-wpa-9c0bad0`, `wpb-rev01-beta-stage-2368d38`, 백업 스냅샷) 보존.

---

## 4. Codex 인수 후 즉시 확인·처리해야 할 PO 미결 4건

1. **DTA `CDXPilot0007` `ed8dfdc → 2e65d05` 교정 공식 승인 여부** (스트리밍 종료 청크 + `service.py:179` `taxonomy.status_for`, 2파일 +17/−1)
2. **FE `AGPilot0011` `toolGuide.ts:150–157` 교정 승인 여부** → 승인 시 FE 리빌드·SHA 경계 명시 후 **B3 (G3) 3회** 실행
3. **임베딩 422 원문 진단 및 교정 여부** (`inference.py` 비비밀 로깅 또는 단발 진단으로 NVIDIA `nemotron-3.5-embed-8b` 422 원인 확정)
4. **B5·B6 런타임 교정 및 B5 PDF/DOCX 6회 수동 첨부 진행 여부:**
   - B5: `규정집_60k.md` 답변 단계 오탐·허위 완료 방지 교정 + PDF 3회·DOCX 3회 개별 세션 실행
   - B6: 세 파일(513K자) 비교 시 `tool_call_budget_exceeded` / 예산 소진·일시적 503 시 보존 노트 부분 합성 안정화

---

## 5. 불변 규칙 (절대 준수)

- **QA Bridge 신설·증설·재활용 금지**, mock 결과를 Live 증거로 승격 금지.
- **Unified Tool Registry (`app/workflow/registry.py`) 무변경**, 추론 영역 deterministic(키워드 분기·전용 DAG·하드코딩) 금지.
- **HTTP 429 발생 시 즉시 전체 중단** (재시도·계정 전환·우회 금지).
- **`main` 병합·태그·Release·운영 배포·Pi 서버 이식 금지** (WP-B/QA4 PO 판정 전까지 `WP-B REJECTED / QA4 HOLD`, `H01–H12 NOT RUN` 유지).
- 이슈·코드·Git에 API 키·비밀번호·토큰·쿠키 기재 금지.
