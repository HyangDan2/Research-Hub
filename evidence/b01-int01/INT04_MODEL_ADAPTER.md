# INT-04 — Model Adapter Qualification

- 일시: 2026-12-08 · 범위: PO 정정 지시에 따라 실제 Provider·LAN 모델 호출, Capability Probe, 자동 Model Check를 모두 금지한 상태에서 수행했다.
- 판정: **Model Management 호환성 PASS** (운영 데이터 사본 + Candidate 실코드) · Network Adapter **Mock·loopback PASS** · 실제 추론 검증 **NOT VERIFIED**

## 1. Model Management — 운영 데이터 호환성

방법:
- Pi에서 `systemd-run IPAddressDeny=any`로 외부 통신을 막았다.
- Candidate `5806381`과 운영 `3b94659`을 각각 in-process ASGI로 띄웠다.
- 입력은 운영 `gateway.json`(rev 141)·`model-checks.json`·`registry-requests.json`·`custom-keys.json`의 **사본**이다. 사본은 unit 전용 PrivateTmp에 두고 실행 후 삭제했다.
- 관리자 인증은 mock(204)으로 대체했다. Provider transport는 호출이 오면 기록하도록 설정했다.

| 항목 | 결과 | 근거 |
| --- | --- | --- |
| 7종 Capability 등록 | PASS | `capability_names` = chat, reasoning, vision, tool_calling, structured_output, embedding, reranking |
| Declared / Verified 분리 | PASS | 모델마다 `declared`와 검증 상태(`supported/unsupported/unverified/not_probeable`)가 따로 표시된다. 운영 Model Check 결과가 그대로 반영된다(예: nvidia/configured는 reasoning·vision·tool_calling 모두 supported). |
| Probe 미구현 Capability | PASS | structured_output·embedding·reranking = `not_probeable` |
| Reranking 미지원 유지 | PASS | 모든 모델에서 `not_probeable`이다. `unsupported` 선언은 422로 거부된다(INT-01 Mock). |
| 기존 설정·Registry Persistence | PASS | `settings`·`profiles`·`engines`·`model-checks`·`embedding-profiles`·`hd2ai-beta/status`의 응답이 운영 코드와 timestamp를 빼고 같다. |
| 읽기 시 암묵적 Migration·쓰기 | PASS | 정책·상태 파일 sha256이 실행 전후로 같다. 새로 생긴 파일은 `usage.sqlite3`(사본 디렉터리)뿐이다. |
| 신규 관리 API | 확인 | `service-profiles`·`registry`: 운영 404 → Candidate 200 (NET01 추가분) |
| 비밀값 노출 | PASS | 9개 응답 어디에도 API key·custom key 문자열이 없다. |
| Provider 호출 | 0회 | |
| 서비스 할당 화면 UI, 선택 제한 UI | PASS (jsdom) / 실브라우저 NOT VERIFIED | INT-01 `gw_panel_smoke` 17/17 |
| Invalid Model 진단 | PASS (Mock) | INT-01 Gateway pytest (프로브 오류 분류) |
| Gateway Embedding Profile 호환 | PASS (읽기) | `embedding-profiles` 응답이 운영과 같다. 실제 임베딩 호출은 NOT VERIFIED. |

## 2. Network Adapter (DTA `d3838bb`)

| 항목 | 결과 |
| --- | --- |
| Loopback 연결 | PASS (실 loopback 소켓, INT-01 DTA pytest 105) |
| 승인된 Private Network, External HTTPS | PASS (Mock) / 실제 NOT VERIFIED |
| 비인가 Private 차단, DNS Rebinding·SSRF, Redirect 차단 | PASS (Mock + loopback) |
| 평문 HTTP Credential 차단 | PASS (`plaintext_credential_transfer_refused`) |
| Inbound Listen Address | PASS (`127.0.0.1`) |
| 실제 LAN 모델 등록·추론 | **NOT VERIFIED** (PO 지시로 실제 LLM 호출 금지) |

## 3. Inference Qualification

| 항목 | Contract (INT-03 캡처) | 실제 Provider |
| --- | --- | --- |
| Chat Completion | PASS | NOT VERIFIED |
| Streaming | PASS (`stream=true` 전달) | NOT VERIFIED |
| Tool Calling | PASS (tools·tool_choice·tool 이력 보존) | NOT VERIFIED |
| Vision | — | NOT VERIFIED |
| Structured Output | PASS (`response_format` 전달) | NOT VERIFIED |
| Embedding | — | NOT VERIFIED |

실제 호출 검증은 PO 지시에 따라 조립 완료 후 제품 E2E에서 수행한다.

증적: `int03-capture/int04_admin_read.py` (응답 본문은 내부 주소가 포함돼 Pi `/var/lib/hd2lab-int03-cand/contract/int04_*.json`에만 보관한다)
