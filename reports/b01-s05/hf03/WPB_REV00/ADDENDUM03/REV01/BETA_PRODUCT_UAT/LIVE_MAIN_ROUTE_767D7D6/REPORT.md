# WP-B B1 본루트 Live 3회 검증 보고서 (`AGCore 767d7d6`)

- **실행 일시:** 2026-12-21 15:40–16:11 KST (`2026-12-21T06:40Z–07:11Z`)
- **대상 코호트:** `AGPilot0005` `fix/b01-s05-hf03-wpb-orchestration-s2` @ **`767d7d611cfe14fa564d2fed241b5cd4d2408cd9`** (단일 SHA 코호트, Pi Beta `/var/www/releases/agcore/wpb-s2-767d7d6`, `PID 168759`)
- **접속 루트 / 계정 / 환경:**
  - 접속 루트: **`hd2ai`** (`https://hd2lab.duckdns.org/admin/hd2ai-beta/`, Mac mini Chrome 실제 제품 UI)
  - 실행 계정: **`hd2service`** (Overlord, `role: chairman`, `isOverlord: true`) — *참고: 초기 `hyperdimensionaldesignlab@gmail.com`(`role: crew`) 접속 시 `/admin/hd2ai-beta/api/v1/status` HTTP 403으로 전송 버튼이 비활성화되었고, 권한 상향 후 세션 재로그인 단계에서 PO/Overlord 지시에 따라 `hd2service` 계정으로 정상 로그인하여 3회 수행. 비밀번호·토큰·쿠키 미기재.*
  - 워크스페이스 / 대상 문서: `WP-B Product UAT 2368d38` (`ws_56a8e526949e`) / `전체_규정집.md` (`wf_e6ae40018c8e`, 149,590자, SHA-256 `9136254c7c598b6e431c1acc283006950df037ce16aff75dfbd04843fec68ea6`)
  - 실모델 / Mock 여부: **`mock=false` (실모델)** — 기존 Gateway/NVIDIA 연결 `nvidia/nemotron-3.5-super-vl-120b-a12b` (`custom:em3981df707b31`, `hd2ai-beta` contract `context=262144`, `max_output=32768`, `reasoning_effort=on`)
  - 타임아웃 한도: **`600s`** (`run_timeout_seconds: 600.0`, systemd drop-in `99-wpb-600s-25802b9.conf`)
  - 도구 정책: `/var/lib/hd2lab-agcore/close03-beta/tool_policy.json` (`beta-r2` 37도구, `public-safe` 8도구 무변경)
  - 프롬프트(3회 동일, 매 회차 신규 독립 세션): `전체_규정집.md의 전체를 요약하고 각 장의 확인 코드를 모두 적어줘.`

---

## 1. B1 3회 실행 결과 요약 (1단계 정확성 게이트: **3/3 PASS**)

| 회차 | Run ID | Session (`cid`) | 상태 / 결과 | 소요 시간 (Trace) | 80코드 적중 | 누락 장 / 비정상 코드 | 허위 완료 | Provider 입력 관측 | Provider 출력 관측 | 로컬 입력 추정 | `finish_reasons` | HTTP 429 |
|---|---|---|---|---:|---:|---|---:|---:|---:|---:|---|---:|
| B1-1 | `run-eff75e277e734ffc` | `e8cc560b-6361-4928-a1d5-e81ba78f34df` | **`COMPLETED`** | **314.29초** | **80/80** | 없음 / `[]` | **0** | 133,844 (10/11) | 28,455 (10/11) | **146,972** (11/11) | `tool_calls:3, stop:8` | **0** |
| B1-2 | `run-52d230e9029741f7` | `ed18dbbc-6d58-41f5-bda1-ce6841f739fc` | **`COMPLETED`** | **599.50초** | **80/80** | 없음 / `["W-XXXXXXXXXX"]`* | **0** | 133,893 (10/11) | 61,654 (10/11) | **152,173** (11/11) | `tool_calls:3, stop:8` | **0** |
| B1-3 | `run-56ec96a14a2044b2` | `86161cc6-72dd-4962-877a-5b2a29445a5b` | **`COMPLETED`** | **518.70초** | **80/80** | 없음 / `[]` | **0** | 133,893 (10/11) | 43,200 (10/11) | **147,195** (11/11) | `tool_calls:3, stop:8` | **0** |

- \* **B1-2 `unexpected_codes: ["W-XXXXXXXXXX"]` 소명:** 저장 답변 본문 끝 참고 문구(`개별 “고유 확인 코드(W-XXXXXXXXXX)”가 명시되지 않았으며...`)의 형식 예시 문자열이 `score_b1.py` 정규식(`W-[A-Z0-9]{10}`)에 매칭된 것이며, 실제 1~80장 확인 코드 80개는 전부 정확히 포함됨(`present: 80/80`, `absent_chapters: []`).
- **Provider 입력 관측 유의사항:** 3회 모두 최종 `note_compose` 디스패치(`d11`)의 Provider usage가 미반환되어 Provider 합계는 `10/11` 관측치이며, 전체 `11/11` 디스패치의 로컬 입력 추정은 3회 모두 **146,972 / 152,173 / 147,195** (전 회차 ≤ 161K)로 관측됨. (1단계 게이트 기준에 따라 시간·토큰은 측정·기록만 수행)
- **세그먼트 제한 재시도 발동 여부:** `767d7d6`에 세그먼트당 1회 제한 재시도(`length` 2분할 / `provider_interrupted` 1회, 429·예약시간 0회 즉시 중단)가 배포되었으며, 이번 3회 실측에서는 전 회차 7개 세그먼트가 1차 시도(`finish_reason=stop`)로 완료되어 실제 재시도 발동은 0회였음(총 11 디스패치 고정).
- **HTTP 429 / SSE 오류:** Pi `hd2lab-agcore.service` + `hd2lab-ai-gateway.service` journal 전수 확인 결과 `2026-12-21 15:39:00 KST` 이후 HTTP 429 / rate limit **0건**, UI SSE 410 오류 **0건**.

---

## 2. 저장 답변 SHA-256 및 원시 증적 파일

| 회차 | Run ID | 저장 답변 SHA-256 | 원시 Trace | 채점 Metrics |
|---|---|---|---|---|
| B1-1 | `run-eff75e277e734ffc` | `598faf59b5d9...` | [`raw/b1_run1_767d7d6.trace.json`](./raw/b1_run1_767d7d6.trace.json) | [`raw/b1_run1_767d7d6.metrics.json`](./raw/b1_run1_767d7d6.metrics.json) |
| B1-2 | `run-52d230e9029741f7` | `1a4066585a12...` | [`raw/b1_run2_767d7d6.trace.json`](./raw/b1_run2_767d7d6.trace.json) | [`raw/b1_run2_767d7d6.metrics.json`](./raw/b1_run2_767d7d6.metrics.json) |
| B1-3 | `run-56ec96a14a2044b2` | `9bd034850cdf...` | [`raw/b1_run3_767d7d6.trace.json`](./raw/b1_run3_767d7d6.trace.json) | [`raw/b1_run3_767d7d6.metrics.json`](./raw/b1_run3_767d7d6.metrics.json) |

---

## 3. 동결·롤백·보호 서비스 보존 및 판정 범위

- **보호 서비스 PID 무변경:** `hd2lab-agcore-public.service` (`PID 4429`), `hd2lab-ai-gateway.service` (`PID 51519`), `hd2lab-agtools-beta.service` (`PID 81511`), `public-safe` 8도구, `app/workflow/registry.py`, QA Bridge 모두 무변경.
- **롤백 및 동결 형상 보존:** `/var/www/releases/agcore/close03-wpa-9c0bad0`, `/var/www/releases/agcore/wpb-rev01-beta-stage-2368d38`, 백업 스냅샷, `main` 및 동결 브랜치(`fix/b01-s05-hf03-wpb-addendum03-rev01`) 모두 무변경.
- **판정 상태:** 본 보고서는 **B1 1단계 정확성 게이트 3/3 PASS** 실측 결과 제출이며, **WP-B REJECTED / QA4 HOLD 유지** 및 **B2–B6 / H01–H12 NOT RUN 유지** 상태에서 Claude Duet delta 감사 및 Muse/PO 최종 판정을 대기한다.
