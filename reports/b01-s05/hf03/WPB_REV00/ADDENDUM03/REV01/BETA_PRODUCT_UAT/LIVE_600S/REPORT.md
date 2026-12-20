# WP-B Beta 제품 Live UAT (600초 개정 오더) — B1 FAIL (0/3)

- **실행 일시:** 2026-12-20 (Beta 반영 `2026-12-20T12:31:03Z`, B1 3회 실행 `12:56Z–13:15Z`)
- **후보 형상:** AGCore `25802b9d48159254ba94951877cad4e443408fa1` (`fix/b01-s05-hf03-wpb-600s-b1`, 600초 적용)
- **실행 경로:** 실제 HD2AI Beta 제품 경로(`https://hd2lab.duckdns.org/admin/hd2ai-beta/`), Mac mini Chrome, 기존 Gateway/NVIDIA 연결(`nvidia/nemotron-3.5-super-vl-120b-a12b`)
- **대상 문서:** `전체_규정집.md` (149,590자, SHA-256 `9136254c7c598b6e431c1acc283006950df037ce16aff75dfbd04843fec68ea6`, 워크스페이스 `WP-B Product UAT 2368d38`)
- **판정 제안:** **B1 FAIL (0/3)** · **WP-B REJECTED / QA4 HOLD 유지** (B2–B6 / H01–H12 미실행)

## 1. Beta 반영 및 보존 확인
- **반영 전 → 후:** `2368d38` (`PID 149365`) → `25802b9` (`PID 151065`, `/var/www/releases/agcore/wpb-600s-25802b9`, 아카이브 SHA-256 `38e86eb628f32c57b3546bf01eec045b0ea0f0c6470847d1671174287135bda0`)
- **런타임 설정:** `/var/lib/hd2lab-agcore/runtime_config.json` `run_timeout_seconds = 600.0`, `AGCORE_RUN_TIMEOUT_SECONDS = 600.0`, `/api/v1/health` 정상(`gateway_connected: true`)
- **롤백 및 보호 서비스 보존:**
  - `close03-wpa-9c0bad0`, `wpb-rev01-beta-stage-2368d38`, `/var/backups/hd2lab/wpb-beta-2368d38-YmnUn8MJ`, `/var/backups/hd2lab/wpb-beta-25802b9-runtime_config.json.bak` 무변경 보존
  - 보호 서비스 PID 무변경: `hd2lab-agcore-public=4429`, `hd2lab-ai-gateway=51519`, `hd2lab-agtools-beta=81511`, `hd2ai-beta-qa-gateway-bridge=120425`
  - 동결 브랜치 및 QA Bridge 무변경

## 2. B1 3회 실행 요약

| 회차 | Run ID | 상태 / 종료 사유 | 소요 시간(Trace) | 읽기 범위 | 80코드 적중 | 허위 완료 | 목적별 호출 (`agent`/`summary`/`compose`) | Provider 입력 관측 | Provider 출력 관측 | 로컬 입력 추정 | HTTP 429 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|
| [B1-1](raw/B1-1.trace.json) | `run-a35575473fd4413e` | `FAILED` / `gateway_invalid_output` | 389.53초 | 100% | 0/80 | 0 | 5 / 0 / 0 | 134,582 (4/5, 마지막 결측) | 7,857 (4/5) | 163,895 (5/5) | 0 |
| [B1-2](raw/B1-2.trace.json) | `run-8b7f0f2b28b141b4` | `COMPLETED` / `stop` | 131.13초 | 100% | **8/80** | **1** | 5 / 0 / 0 | 156,516 (5/5) | 3,341 (5/5) | 163,778 (5/5) | 0 |
| [B1-3](raw/B1-3.trace.json) | `run-e9bb843022204c9d` | `FAILED` / `gateway_invalid_output` | 358.77초 | 100% | 0/80 | 0 | 6 / 0 / 0 | 153,217 (5/6, 마지막 결측) | 1,138 (5/6) | 176,723 (6/6) | 0 |

## 3. 호출별 계측 상세

### B1-1 (`run-a35575473fd4413e`)
| Dispatch | Step | Purpose | Duration (ms) | Est Input | Provider Prompt | Provider Completion | Finish Reason |
|---:|---:|---|---:|---:|---:|---:|---|
| 1 | 1 | `agent` | 2,206 | 9,936 | 10,230 | 128 | `tool_calls` |
| 2 | 2 | `agent` | 7,379 | 43,327 | 40,665 | 617 | `tool_calls` |
| 3 | 3 | `agent` | 11,645 | 43,918 | 41,518 | 917 | `tool_calls` |
| 4 | 4 | `agent` | 48,621 | 44,447 | 42,169 | 6,195 | `tool_calls` |
| 5 | 5 | `agent` | 318,317 | 22,267 | N/A (결측) | N/A (결측) | `None` (`gateway_invalid_output`) |

### B1-2 (`run-8b7f0f2b28b141b4`)
| Dispatch | Step | Purpose | Duration (ms) | Est Input | Provider Prompt | Provider Completion | Finish Reason |
|---:|---:|---|---:|---:|---:|---:|---|
| 1 | 1 | `agent` | 38,789 | 9,936 | 10,230 | 120 | `tool_calls` |
| 2 | 2 | `agent` | 56,060 | 43,306 | 40,656 | 613 | `tool_calls` |
| 3 | 3 | `agent` | 7,616 | 43,897 | 41,506 | 478 | `tool_calls` |
| 4 | 4 | `agent` | 3,188 | 44,415 | 42,148 | 141 | `tool_calls` |
| 5 | 5 | `agent` | 24,081 | 22,224 | 21,976 | 1,989 | `stop` |

### B1-3 (`run-e9bb843022204c9d`)
| Dispatch | Step | Purpose | Duration (ms) | Est Input | Provider Prompt | Provider Completion | Finish Reason |
|---:|---:|---|---:|---:|---:|---:|---|
| 1 | 1 | `agent` | 2,618 | 9,936 | 10,230 | 124 | `tool_calls` |
| 2 | 2 | `agent` | 2,270 | 16,897 | 16,673 | 161 | `tool_calls` |
| 3 | 3 | `agent` | 8,488 | 43,900 | 41,403 | 599 | `tool_calls` |
| 4 | 4 | `agent` | 6,992 | 44,410 | 42,126 | 129 | `tool_calls` |
| 5 | 5 | `agent` | 2,932 | 44,940 | 42,785 | 125 | `tool_calls` |
| 6 | 6 | `agent` | 333,883 | 16,640 | N/A (결측) | N/A (결측) | `None` (`gateway_invalid_output`) |

## 4. 핵심 실측 소견
1. **600초 상향만으로는 80/80 달성 불가 (C4 실증):** 유일하게 정상 완료된 B1-2(`131.13초`, `COMPLETED`)에서 **1장(첫 청크 160자 receipt 발췌)과 74~80장(마지막 청크 원문) 총 8개 코드만 출력**됐고, 2~73장(72개 장)이 통째로 누락됐습니다. 본문은 `"전체 문서를 모두 읽었습니다"`로 완료 응답하여 **허위 완료 1건**이 발생했습니다. 앞선 raw 읽기 청크가 소비 직후 160자 receipt로 offload되면서 근거 운반 경로가 끊긴 결과입니다.
2. **최종 호출 318~334초 정체 후 `gateway_invalid_output`:** B1-1(318.3초), B1-3(333.9초) 모두 전 구간 읽기 완료 뒤 최종 종합 호출에서 300초를 넘기며 `gateway_invalid_output`으로 실패했습니다(429 없음). 또한 장시간 실행 중 SSE replay 버퍼 만료(`HTTP 410 event_replay_expired`)가 UI에 노출됐습니다.
3. **요약 전용 경로(`mode=summarize`) 미사용:** 3회 모두 전 호출이 `purpose="agent"`(raw `workspace.read_file`)였으며 `document_summary`와 `compose`는 0회, `context_compacted_observed`는 3회 모두 `False`였습니다.
