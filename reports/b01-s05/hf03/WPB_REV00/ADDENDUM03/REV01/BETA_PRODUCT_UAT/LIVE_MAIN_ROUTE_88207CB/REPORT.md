# WP-B Beta 제품 본루트 Live UAT (`88207cb`) — B1 1/3 PASS (3/3 게이트 미달 · 최초 80/80 + 147K 완료 실증)

- **실행 일시:** 2026-12-21 (`88207cb` Beta 반영 `2026-12-21T04:35:17Z`, B1 3회 실행 `04:36Z–04:59Z`)
- **후보 형상:** AGCore `88207cbc6f8bb391e5420a353b69324fe9e58450` (`fix/b01-s05-hf03-wpb-orchestration-s2`, `/var/www/releases/agcore/wpb-s2-88207cb`, `PID 166570`)
- **Beta 도구 노출:** `/var/lib/hd2lab-agcore/close03-beta/tool_policy.json` `beta-r2` 35→37개(`+system.task_plan_update`, `+system.delegate`; 백업 보존, `public-safe` 8개 무변경, 보호 서비스 PID 무변경)
- **실행 경로:** 실제 HD2AI Beta 제품 경로(`https://hd2lab.duckdns.org/admin/hd2ai-beta/`), Mac mini Chrome, 기존 Gateway/NVIDIA 연결(`nvidia/nemotron-3.5-super-vl-120b-a12b`)
- **대상 문서:** `전체_규정집.md` (149,590자, SHA-256 `9136254c7c598b6e431c1acc283006950df037ce16aff75dfbd04843fec68ea6`, 워크스페이스 `WP-B Product UAT 2368d38`)
- **판정 제안:** **B1 1/3 PASS (전체 3/3 게이트 미달 → FAIL 유지)** · **WP-B REJECTED / QA4 HOLD 유지** (B2–B6 / H01–H12 미실행)

## 1. B1 3회 실행 결과 (`88207cb` 단일 코호트)

| 회차 | Run ID | 상태 / 결과 | 소요 시간(Trace) | 80코드 적중 | 누락 장 / 오답 | 허위 완료 | Provider 입력 관측 | Provider 출력 관측 | 로컬 입력 추정 | HTTP 429 |
|---|---|---|---:|---:|---|---:|---:|---:|---:|---:|
| [B1-1](raw/B1-88207cb-1.trace.json) | `run-692a2bb7d59344c1` | `PARTIAL` | 356.63초 | **68/80** | 38~49장 / 0 | **0** | 119,015 (9/10) | 35,919 (9/10) | 143,109 (10/10) | 0 |
| [B1-2](raw/B1-88207cb-2.trace.json) | `run-d79d1d01af6a49e6` | `PARTIAL` | 400.49초 | **37/80** | 38~80장 / 0 | **0** | 94,612 (7/8) | 36,839 (7/8) | 116,192 (8/8) | 0 |
| [B1-3](raw/B1-88207cb-3.trace.json) | `run-dcaa071ef5c24e3a` | **`COMPLETED`** | **436.53초** | **`80/80`** | **없음 / 0** | **0** | **133,922 (10/11)** | **47,683 (10/11)** | **147,313 (11/11)** | **0** |

*(3회 모두 UI·백엔드 정상 렌더링, SSE 410 오류 0건, HTTP 429 관측 0건, 허위 완료 0건.)*

## 2. 본루트 Trace 검증 소견
1. **최초 80/80 COMPLETED + 147K 입력(≤161K) 달성 (`B1-3` `run-dcaa071ef5c24e3a`):**
   - `task_contract_required`(G1) → `system.task_plan_update`(`scope="all"`) → `workspace.read_file` **Runtime 요약 Job 승격** → 7개 세그먼트(`[0,149590)`) 전부 `EvidenceNote` 보존 → `note_compose` 직행 → **80/80 완전 일치(`ABSENT: []`, `UNEXPECTED: []`), 436.53초, 로컬 입력 추정 147,313(Provider 133,922) ≤ 161K** 달성.
2. **B1-1·B1-2의 단일 잔여 불안정 원인 (세그먼트 4 `67557–90121` = 38~49장):**
   - 1회차: 4번 세그먼트(`d7`, 193초)에서 provider `finish_reason=None` 발생 → 나머지 6개 세그먼트(68/80)와 미독 범위 `67557–90121`을 정직하게 `PARTIAL`로 출력.
   - 2회차: 4번 세그먼트에서 `finish_reason="length"`(`output_truncated`) 발생 → `stop_event.set()`으로 5~7번 세그먼트 중단 후 1~3번 세그먼트(37/80)와 미독 범위 `67557–149590`을 정직하게 `PARTIAL`로 출력.
   - 두 실패 모두 **세그먼트 4의 단일 provider 불안정(`length`/`None`)**에서 기인하며, `run_document_summary_job`에 실패 세그먼트 1회 재시도(또는 분할 재시도)가 없고 1개 세그먼트 실패 시 `stop_event.set()`으로 잔여 세그먼트까지 중단하는 구조 때문입니다.
