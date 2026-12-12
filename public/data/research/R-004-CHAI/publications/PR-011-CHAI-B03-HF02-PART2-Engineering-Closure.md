# PR-011 — CHAI B0.3 HF02 PART 2: Engineering Closure

- 연구: R-004 CHAI (Phase 4 — Productization)
- 브랜치: `wo-chai-b03` · Baseline `b62ed5f` · HF02 구현 `9a195b6` · 문서 `2cb86b5`
- RC 계약 확인·버전 동결 후보: `6bac1d0`
- 범위: HF02 PART 2/2 — D01/D02/FIX-03B/05/06/07, 그리고 패키징 전 제한 계약 확인 2건
- 판정 등급: 자동 검증 **MOCK_PASS** · Live LLM **NOT-RUN** · Windows Native UAT **PENDING** · Final Acceptance **PENDING**

## 요약

HF02 PART 2/2는 PO 조건부 승인에서 지정한 6개 항목을 실제 Host·Store·Checkpoint·MCP 프로세스에서
교정·검증한 라운드다. LLM만 Mock으로 대체했고, Runtime(LangGraph/deepagents), SQLite, MCP stdio/
Streamable HTTP/SSE, FastAPI Host, 실제 Web 번들은 실물이다. 자동 검증 FAIL은 0이며,
Live LLM과 Windows 실기 조작은 완료로 선언하지 않는다.

## 1. 결과

| 스위트 | 결과 |
|---|---|
| D01 Event Mapping | 1/1 PASS (복원 UI 포함) |
| D02 Catalog 동시성 | 16/16 + 144 동시 복원 500=0 |
| FIX-03B 세션 복원 | 13/13 + 9/9 + 2-tab 8 rounds 불일치 0 |
| FIX-05 Workspace Memory | 35/35 |
| FIX-06 Subagent 경계 | 24/24 |
| FIX-07 E01–E05 | 40/40 |
| UI PART 2 회귀 | 23/23 |
| RC 제한 계약 확인 | 2/2 PASS |

## 2. D01 — Event Mapping

Subgraph namespace의 텍스트와 내부 `tool.call`/`tool.result`를 부모 타임라인에서 제외하고,
부모의 native `task` ToolMessage만 위임 결과의 단일 출처로 남겼다. `task` 결과 상한은 8000자,
다른 도구는 기존 500자 미리보기를 유지한다. 승인 인터럽트와 Token Usage는 namespace와 무관하게 보존한다.

수정 전후(같은 주입 스트림): 부모 delta 3→2, 부모 tool.call 2→1, task 상세 500→910자.
실제 UI 11행은 모두 28px, 인접 간격 4px, 기본 접힘 0이며 복원 후에도 같다.

## 3. D02 / FIX-03B — Catalog 원자성과 복원 500

`set_catalog`의 `DELETE`+`executemany INSERT`가 동시 복원에서 교차해
`UNIQUE constraint failed: mcp_tool_catalog.thread_id, mcp_tool_catalog.tool` 500을 냈다.
`BEGIN IMMEDIATE` + 공유 커넥션 lock + 동일 Cache Key single-flight + generation guard로 교정했다.
Catalog 저장 성공 후에만 Graph를 캐시하며, 설정 세대가 바뀐 조립은 캐시에 재등록되지 않는다.

144 동시 복원에서 500=0, 오류 0, Catalog 6 thread × 3 tools 일치, 승인 대기 유지.
복원 불가는 422/409/503으로 명시하며 200으로 위장하지 않는다.

## 4. FIX-05 — Workspace Memory Scope

LangGraph Store 단일 원본 위에서 `/memories/`는 User/Profile, `/workspace-memory/`는
`chai.workspaces.<workspace_id>.memories`로 분리했다. Workspace 바인딩이 있을 때만 route와
memory sources가 추가되며, Recall index·Recall tool·관리 API가 같은 Scope 집합을 쓴다.
A의 기억은 B의 recall·prompt 주입·API 검색에 나타나지 않고, 미바인딩 세션은 Workspace Memory에
접근하지 못한다. 기존 `/memories/` 데이터는 user namespace에 그대로 남아 이관하지 않았다.

## 5. FIX-06 — Native Subagent 경계

deepagents 0.7.46의 `task`는 병렬 실행·독립 context·중첩 방지·취소·승인 상속을 Native로 제공하지만,
provider/모델 예외는 부모 run 전체를 종료시킨다. 공식 `AgentMiddleware.wrap_tool_call` 확장점에서
`task`의 일반 예외만 `status="error"` ToolMessage로 바꾸는 최소 Adapter를 추가했고,
`GraphBubbleUp`(취소·승인)은 그대로 통과시킨다. Supervisor/Scheduler/Runtime은 만들지 않았다.

병렬 overlap 2.023s, 실패 시 statuses `["error","success"]`·부모 run completed·세션 정상,
Cancel 즉시 전파·잔여 0, 승인 상속, `Path traversal not allowed`, 중복 resume 재실행 0,
동시 파일 쓰기 torn 0을 확인했다.

## 6. FIX-07 — E01–E05

- **E01**: 자료 → memory → skill → MCP 승인·호출 → Markdown artifact → Preview/Download.
  API·디스크·다운로드 내용 일치, 원본 자료 불변.
- **E02**: Native delegation 경계는 FIX-06 증거를 재사용.
- **E03**: 재기동 → 새 Session → memory recall·pinned skill·기존 artifact·history 복원,
  memory 수정/삭제는 해당 Scope만, User Memory 보존, A→B 비노출.
- **E04**: stdio + Streamable HTTP + legacy SSE, 인증 실패→성공, 포트 종료→재기동+refresh 복구,
  Workspace override로 서버 숨김, A/B 조립 도구 차이.
- **E05**: 실행 중 MCP 장애 `run.error` 후 Host·다음 run 정상, Embedding 503에도 원문 보존·복구,
  Session/Artifact/Skill/User Memory 보존.

## 7. RC 패키징 전 제한 계약 확인

패키징 전 추가 HF 개발 없이 두 항목만 확인했고, 한 건은 최소 교정했다.

1. **Agent Assembly Generation 경합** — 조립 중 설정 세대가 바뀌면 옛 Graph는 캐시에 등록되지 않고,
   다음 요청은 새 세대로 다시 조립된다. 첫 요청은 자신이 시작한 세대의 Graph로 끝내되,
   Catalog/전역 MCP 상태를 새 세대에 덮어쓰지 않는다.
2. **Subagent 결과 Streaming/Restore 일관성** — 10,010자 task 결과에서 SSE는 8,000자,
   복원은 10,010자를 보여주던 불일치를 확인했다. `history_of`가 `task`에 대해 스트리밍과 같은
   8,000자 상한을 쓰도록 교정했고, `resultChars=10010`·`resultTruncated=true`로 원문 길이를 보존한다.
   교정 후 두 경로 모두 8,000자로 일치한다.

## 8. 데이터 보존과 제약

- Checkpoint/Session/Thread 감소 0, 144 동시 복원 중 pending 유지.
- Workspace 원본·User Memory·Artifact·Skill·History 보존.
- 신규 Dependency 0, Sole Runtime 유지, HF02 승인 UI 계약 유지.
- Intelligence Scorecard 값은 이 라운드에서 변경하지 않았다(기능·회귀 검증).

## 9. 남은 게이트

- **Live LLM UAT: PENDING** — NVIDIA 자격증명이 없어 실제 모델 호출은 수행하지 않았다.
- **Windows Native UAT: PENDING** — 실제 Windows 10/11 실기 조작·Native 다이얼로그는 Runner 밖이다.
- **Final Product Acceptance: PENDING** — UAT Candidate 준비는 최종 승인이 아니다.
- macOS DMG: DEFERRED.

## 증거

- `docs/B03_HF02_CLOSURE_REPORT.md`, `docs/B03_HF02_FIX_MATRIX.md`, `docs/B03_HF02_E2E_RESULTS.json`
- `docs/B03_HF02_UI_METRICS.json`, `docs/B03_HF02_VISUAL_EVIDENCE/`
- `benchmarks/b03/e2e/b03_rc_contract_check.py`
- Sanitized artifact: `evidence/artifacts/b03-hf02-part2-engineering-sanitized.json`
