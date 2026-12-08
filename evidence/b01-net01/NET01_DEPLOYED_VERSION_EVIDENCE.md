# NET-01 — 배포 버전 vs GitHub 기준 버전 조사 증거

- 조사일시: 2026-12-08 (KST)
- 목적: `WO-B01-NET01` NET-01 "실제 배포 버전과 GitHub 기준 버전 불일치 조사 및 증거 기록" (공유 Gateway 교체 금지)
- 조사자: 인수 작업 실행 세션 (호스트 접근 없음, 외부 관측만 가능)

## 1. GitHub 기준 버전

| 항목 | 값 |
| :--- | :--- |
| 저장소 | `https://github.com/HyangDan2/AGPilot0010` |
| 최신 개발 브랜치 | `recovery/r34-desktop` |
| HEAD | `3b9465972a4d9bf365c2f5567c19de842ac5624e` ("Extract shared neutral hd2-inference-engine package (ADR-0005)") |
| HEAD 커밋 시각 | 2026-12-06 14:00:31 +0900 |
| `main` HEAD | `aed05d9f46ff43af84eef4cf309ccfda1f9bc253` ("Fail over on rate limits in provider streams") |
| `main` 커밋 시각 | 2026-11-21 10:10:03 +0900 |
| `main` 대비 차이 | `recovery/r34-desktop`이 **28 커밋 앞섬**, 뒤처짐 0 (merge-base = `aed05d9`) |

`recovery/r34-desktop`가 `main`보다 앞선 커밋에는 이번 NET-01의 전제가 되는 변경이 모두 포함된다:

- `3b94659` 공유 추론 엔진 패키지 분리(ADR-0005)
- `c244249` "Verify prompt preservation across provider fallback"
- `86102a0` "Add caller-owned prompt passthrough and explicit context rejection"

즉 **`main`을 배포한 상태라면** passthrough/Caller-prompt 보존·history overflow 거부가 배포본에
없다. 이번 작업은 `recovery/r34-desktop`을 기준으로 분기했으므로 그 위에서 회귀를 고정했다.

## 2. 배포본 관측 (외부)

| 관측 | 요청 | 응답 |
| :--- | :--- | :--- |
| 관리자 화면 | `GET https://hd2lab.duckdns.org/admin/ai-gateway/` | `302` → `/auth/login?next=/admin/ai-gateway/` |
| 정적 자산 | `GET /admin/ai-gateway/app.js`, `/style.css` | `302` → 동일 로그인 게이트 |
| 관리자 API | `GET /admin/ai-gateway/api/capabilities` | `401` |
| 관리자 API | `GET /admin/ai-gateway/api/profiles` | `401` |
| 관리자 API | `GET /admin/ai-gateway/api/registry` (이번 작업에서 추가된 경로) | `401` |
| 관리자 API | `GET /admin/ai-gateway/api/service-profiles` (이번 작업에서 추가) | `401` |
| 공개 상태 | `GET https://hd2lab.duckdns.org/health` | `404` (Gateway `/health`는 공개 프록시 아님) |

해석:

- Gateway는 **TCP 리스너가 없고** Unix socket(`/run/hd2lab-ai-gateway/api.sock`)만 사용하며
  nginx는 `/admin/ai-gateway/` 프리픽스만 노출한다(`AGPilot0010/docs/API.md` §2, `README.md`).
  따라서 외부에서 버전 문자열·라우트 목록·asset hash를 판별할 수 있는 표면이 없다.
- `/admin/ai-gateway/api/*`는 인증 게이트에서 `401`로 끊겨 라우트 존재 여부(예: 404 vs 401)조차
  구분되지 않는다. 따라서 **외부 관측으로 배포 SHA를 특정할 수 없다.**

## 3. 문서 상 배포 버전 주장

| 출처 | 주장 |
| :--- | :--- |
| `releases/B0.1-S01_RELEASE_MANIFEST.json` (`components.ai_gateway`) | repo `AGPilot0010`, branch `recovery/r34-desktop`, sha `3b9465972a4d9bf365c2f5567c19de842ac5624e`, `frozen: true` |
| `handoffs/HANDOFF_B01_S01_HF01_TO_CLAUDE_2026-12-08.md` §1 | "AGPilot0010 AI Gateway / `recovery/r34-desktop` / `3b94659` / Clean / **FROZEN**" |
| 같은 문서 §3.A Pi 백엔드 서비스 목록 (4/4 active) | `hd2lab-agcore.service`(8200), `hd2lab-agtools.service`(8006), `hd2lab-agcore-public.service`(8201, Production), `nginx.service` — **AI Gateway 유닛이 목록에 없음** |

## 4. 결론

- **일치 여부: NOT VERIFIED.** 문서는 `3b94659`를 배포본으로 선언하지만, 이를 확인할 수 있는 호스트
  증거(서비스 유닛 내용·체크아웃 SHA·소켓 응답)가 이 작업 환경에 없고, 외부 관측으로는 판별 불가다.
- **불일치 위험은 실재한다.** ① Pi 서비스 목록에 Gateway 유닛이 없어 "실행 중인 Gateway가 어느
  체크아웃인지" 불명, ② 저장소 `main`에는 R34 프롬프트/컨텍스트 계약 28커밋이 없다.
- **이번 작업은 배포를 바꾸지 않았다.** 공유 Gateway 교체 금지 제약에 따라 코드·정책·서비스를
  건드리지 않았고, `AGPilot0010`의 `feat/b01-net01` 브랜치는 푸시만 했다.
- 이번 브랜치의 신규 라우트(`/api/registry`, `/api/service-profiles`)는 **당연히 배포본에 없다.**
  배포본에서 이 경로가 열린다면 그 자체가 "다른 빌드가 배포됨"의 신호이므로, 배포 승인 후 확인 항목으로 둔다.

### 확인 명령 (PO/호스트 담당자, 배포 전 1회)

```bash
# 1) 서비스가 어떤 체크아웃을 실행하는지
systemctl cat hd2lab-ai-gateway.service
systemctl show -p ExecStart,WorkingDirectory hd2lab-ai-gateway.service

# 2) 그 체크아웃의 SHA와 dirty 여부
cd "$(systemctl show -p WorkingDirectory --value hd2lab-ai-gateway.service)" && git rev-parse HEAD && git status --porcelain

# 3) 실행 중 프로세스가 응답하는지 (소켓 직접)
curl --unix-socket /run/hd2lab-ai-gateway/api.sock http://localhost/health

# 4) 기준 SHA와 비교
#    기대값: 3b9465972a4d9bf365c2f5567c19de842ac5624e (recovery/r34-desktop)
```

## 5. NET-01 코드 검증(회귀 고정) 결과

| 항목 | 확인 방법 | 결과 |
| :--- | :--- | :--- |
| System Prompt Passthrough 정상화 | `tests/test_r34_prompt_ownership.py` (요청 본문 sentinel·역할·순서 보존, 3개 backend × stream/unary) | PASS |
| History Overflow Reject | 같은 파일 `test_authenticated_http_rejection_precedes_provider_dispatch`, `test_budget_accounts_for_schema_and_never_trims_passthrough` | PASS |
| Gateway의 System Prompt 재작성·임의 Override 방지 | 같은 파일 `test_policy_forbids_passthrough_trimming_without_changing_defaults` + 신규 `test_prompt_ownership_defaults_are_unchanged` | PASS |
| Public / Solver 호환성, Context/Inference 계약 보존 | `tests/test_gateway.py`, `tests/test_r32_local_engine_default.py`, `test_retired_routes.py`, `test_contract_fixes.py` 전체 통과 | PASS |
| 실행 경로 코드 변경 여부 | `git diff` — `engine.py`(프로브 함수 2개) 외 추론 경로 무변경. passthrough/trim 로직 변경 0건 | PASS |
