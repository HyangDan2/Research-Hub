# WO-B01-S05-HF03-WPB REV.00 — Agentic Long-Document Reading (Coverage · Adaptive Reading · Compaction)

| 항목 | 값 |
|---|---|
| 담당 | **Codex** (구현·자체 검증). 독립 Delta QA는 Muse가 하며 별도 PO 지시를 따른다 |
| 발행 | 2026-12-17, PO 지시 "WP-A Closure & WP-B Handoff" §2·§4 |
| 인계 문서 | [`WP_B_CODEX_HANDOFF.md`](WP_B_CODEX_HANDOFF.md) — 아키텍처, 코드 지도, 실험 브랜치, 기준선, 배포·롤백, 금지 정책. **이 WO보다 먼저 읽는다** |
| 시작 형상 | QA4 후보: AGCore `9c0bad0`, AGTools `520d895`, FE `ce070d4`, Server-HQ `6b0f75a` (변경·덮어쓰기 금지) |
| 주 대상 | AGCore. AGTools·FE는 필요한 경우에만, 최소 범위로 |

## 1. 목표
긴 문서와 여러 문서를 다루는 Agentic 작업에서 다음을 동시에 달성한다.
- **필요한 만큼만** 읽는다.
- 읽은 범위를 **구간 단위로 정확히** 안다.
- 다 읽지 못했거나 출력이 잘리면 **COMPLETED라고 하지 않는다**.
- 같은 결과를 **누적 입력 토큰 65% 이상 절감**한 상태로 낸다.

**단순 페이지 크기 조정이나 프롬프트 튜닝만으로 종결하지 않는다.**
- R1–R1c에서 이미 확인했다. 페이지 크기만으로는 "끝으로 점프"도 "누적 46만 토큰"도 해결되지 않는다.
- 도구 설명 문구를 바꿀 수는 있다. 그러나 게이트 통과의 근거는 런타임 계약(Coverage, 종료 상태, 압축)이어야 한다.

## 2. 범위

### 포함 (PO 지시 §4)

| # | 과제 | 완료의 의미 |
|---|---|---|
| T1 | Full Document Coverage와 Evidence Coverage 분리 | 두 값이 run 결과·SSE·trajectory에 따로 보고된다. "문서를 어디까지 읽었나"와 "답의 근거가 무엇인가"가 다른 필드다 |
| T2 | 구간 기반 Coverage 상태 관리 | 문서(파일 id + revision/content hash)마다 읽은 구간 집합(문자 오프셋, chunk, section)을 병합해 관리한다. 재시작·압축 후에도 유지된다. revision이 바뀌면 무효가 된다 |
| T3 | 목차·검색 기반 Adaptive Reading | 긴 문서는 목차(outline)와 검색으로 필요한 구간을 찾아 그 구간만 읽는다. "전체 요약"은 원문을 쌓지 않는 구간 요약 경로로 처리한다(STD-01 R7) |
| T4 | Context Compaction과 Raw Tool Payload 경량화 | 이미 소비한 도구 원문은 다음 호출에서 영수증(범위, hash, 요약, 복원 키)으로 바뀌고, 필요할 때만 `tool_evidence`에서 복원한다 |
| T5 | 누적 입력 토큰 65% 이상 절감 | §4 G1 |
| T6 | 미독·출력 잘림에서 false COMPLETED 방지 | §4 G2·G3 |
| T7 | 모델 호출·턴·시간 예산과 종료 상태 정합 | §4 G4 |

### 제외 (별도 후속 과제)
- Canvas 제거와 Artifact Explorer, 요청하지 않은 Canvas 호출
- 메모리 경량화(semantic/natural memory)
- Local Browser Workspace 기능 확장
- 권한·SSO
- Gateway와 Public Backend 변경
- Windows 네이티브

## 3. 구현 단계
각 단계는 테스트를 먼저 쓰고(RED 확인) 구현해서 GREEN으로 만든다. 단계마다 커밋한다. 커밋 메시지에 단계 ID(`WPB-P1` 등)를 넣는다.

### P0. 시작점 구성 (실모델 호출 없음)
1. AGCore에 `9c0bad0`에서 새 브랜치 `feat/b01-s05-hf03-wpb`를 만든다.
   - 실험 브랜치 `exp/b01-s05-hf03-close03-wpb-readpaging`의 3커밋(d2be7c7, ee71c19, d6a9311)을 cherry-pick한다.
   - 충돌은 `app/workspace/tools.py` 한 파일뿐이다(인계 §2). WP-A의 `file_too_large`·`excluded_matches`·`content_not_captured` 경로를 **모두 유지한 채** R1c 페이지 로직을 합친다.
   - 실험 브랜치 자체는 건드리지 않는다.
2. `tests/test_b01_s05_uat_hf03_close02.py`의 R1 9건과 `tests/test_b01_s05_uat_hf03_close03.py` 전체가 통과해야 한다.
3. 전체 회귀는 기준선과 같아야 한다(§6).
4. 계측을 준비한다. run 결과와 trajectory에 **모델 호출별** 입력 토큰을 두 가지로 남긴다.
   - (a) AGCore 추정기(UTF-8 바이트 ÷ 3, 올림. 460K 기준선과 같은 단위)
   - (b) 제공자 usage `prompt_tokens`
   - 기존 필드가 있으면 재사용하고 새로 만들지 않는다. 이 단계는 계측만 하고 동작은 바꾸지 않는다.

### P1. Coverage 모델 분리 (T1·T2)
1. **Document Coverage**(새로 만듦)
   - 키: `(file_id 또는 document_id, revision/content_hash)`
   - 값: 읽은 구간 집합. 단위는 원문 문자 오프셋이고, chunk·section 읽기는 오프셋으로 환산한다.
   - 비율: `covered_chars / total_chars`. `total_chars`는 서버가 아는 값을 쓴다. 모르면 `unknown`으로 두고 추정하지 않는다.
   - 갱신 지점은 읽기 도구 결과(`workspace.read_file` offset/next_offset, `view_page`, `document.read_chunk`, `document.read_section`, `search_text`·`retrieve`의 반환 구간)다. **도구가 실제로 반환한 범위만** 기록한다. 요청한 범위로 기록하지 않는다.
2. **Evidence Coverage**: 기존 `app/knowledge/references.py`의 `EvidenceEntry`/`compute_coverage`를 그대로 쓴다. 의미를 바꾸지 않는다.
3. 영속화
   - 실행 상태와 기존 `tool_evidence`·`turn_task_state` 저장소에 둔다.
   - 스키마는 추가만 하고 하위 호환을 지킨다. 기존 데이터는 마이그레이션하지 않는다.
   - 압축·재시작 후에도 같은 값이어야 한다.
4. 노출: run 결과, SSE 종료 이벤트, trajectory `OutcomeEvent`에 `document_coverage`(문서별 비율과 미독 구간 상위 N개)와 기존 `evidence_coverage`를 따로 넣는다.
5. FE 표시: 기존 coverage·partial 표시가 새 필드 때문에 깨지지 않게만 한다. 새 UI는 범위 밖이다.

### P2. 정직한 종료 상태 (T6·T7) — **P3보다 먼저**
1. **출력 잘림**
   - 에이전트 경로(`graph.py` `_invoke_client`)에서 `finish_reason ∈ {length, max_tokens}` 또는 Gateway `output_limit`인 최종 답은 `partial_reasons += output_truncated`로 처리한다. COMPLETED로 두지 않는다.
   - 분석 Task 경로(`tasks/services.py`)의 기존 처리와 같은 의미를 쓴다.
2. **출력 상한**: `graph.py`의 고정 `min(2048, …)`를 라우트 계약의 출력 한도와 남은 run 예산에서 계산하도록 바꾼다.
   - 상수는 남기지 않는다. 다만 하한·상한은 runtime_config로 둔다.
   - 바꾸기 전에 인계 §1 "미확인 단서" 1–3을 단위 테스트(Mock/스텁 기준)로 먼저 확인하고 결과를 보고서에 적는다.
3. **미독 완료 금지**
   - 답이 문서 전체를 다룬다고 주장하는데 해당 문서의 Document Coverage가 1.0 미만이면, `partial_reasons += incomplete_read`와 미독 구간을 붙인다.
   - "전체를 다룬다"는 판단은 **사용자 문장 키워드 매칭으로 하지 않는다.** 근거로는 다음만 쓴다.
     - (a) 기존 `ConstraintSpec`·`turn_task_state` 계약
     - (b) 모델이 구간 요약 도구 인자로 선언한 범위(P3)
     - (c) 기존 `truthfulness.py`처럼 답의 주장과 도구 증적을 대조하는 방식
   - 판정 불가는 "통과"가 아니다. Coverage를 답과 함께 보고하는 쪽으로 처리한다.
4. **예산 소진 정합**: 모델 호출 수, `max_tool_calls`, 턴, `run_timeout_seconds`, run 토큰 예산(`delegation.budget`) 중 어느 것이 소진되든 다음 네 가지가 같은 값이어야 한다.
   - run status / outcome
   - 종료 SSE 이벤트
   - `partial_reasons`(또는 error code)
   - trajectory `OutcomeEvent`

   규칙:
   - 증거가 있는 부분 결과는 PARTIAL(`budget_exhausted:<종류>`), 결과가 없으면 FAILED(기존 코드)다.
   - `budget.consume`의 예약량과 실제 사용량을 구분해 기록한다(인계 단서 3). 기존 delivery gate 판정 규칙은 약화하지 않는다.

### P3. Adaptive Reading (T3)
1. **목차**
   - Workspace 텍스트 문서(md/txt 등)의 구조(제목 계층, 구간 오프셋, 구간 길이)를 원문 없이 돌려주는 기능을 **기존 Registry로** 노출한다.
   - 방법은 둘 중 하나다: 기존 도구에 모드(예: `workspace.read_file mode=outline`)를 추가하거나, 새 도구를 ToolPolicyStore와 카탈로그에 등록한다.
   - AGTools 문서(PDF/DOCX)는 기존 `document.get_outline`·`read_section`을 재사용하고 중복 구현하지 않는다.
2. **검색 → 구간 읽기**: `search_text`·`retrieve` 결과에 구간 오프셋을 주고, 그 오프셋으로 `read_file`(R1c 페이지 규칙)이나 `read_section`을 할 수 있게 한다. 모든 읽기는 P1 Coverage에 반영된다.
3. **전체 요약 경로**
   - 모델이 구간 요약을 요청하면 서버가 구간별로 하위 모델 호출을 해서 **압축 요약 + 구간 Coverage**를 돌려준다. 원문은 상위 대화 컨텍스트에 싣지 않는다.
   - 하위 호출의 조건:
     - run 예산(모델 호출·토큰·시간)에 포함되고 trajectory에 기록된다.
     - 도구 호출은 **모델이 고른 것**이어야 한다. 런타임이 대신 호출하면 System-generated Tool Call이 되므로 금지다.
     - 결과가 잘리면 P2 규칙대로 partial이다.
   - 기존 분석 Task 파이프라인(`app/runtime/tasks/`: 계획, 구간, composition, coverage)이 맞으면 재사용하고, 평행 구현을 만들지 않는다. 이 파이프라인은 현재 에이전트 경로에 연결돼 있지 않다(`langgraph_r1.py`는 `presentation`만 import).
4. **병렬 읽기**: 한 스텝의 여러 읽기는 R1b 예산 공유를 유지한다. 여러 장문(L3)은 목차·검색을 먼저 하도록 상한을 둔다. 가드에 막혀 0 결과로 끝나지 않아야 한다.

### P4. Compaction과 Raw Payload 경량화 (T4)
1. 도구 결과 원문이 한 번 모델에 전달된 뒤 다음 호출부터는 **영수증**으로 바꾼다.
   - 영수증 내용: 도구, 대상, 반환 구간, content hash, 길이, 요약 또는 발췌, 복원 키
   - 기존 `graph.py`의 "pinned file reads offload"와 `tool_evidence` 복원 계약을 확장한다. 새 저장소를 만들지 않는다.
2. 모델이 원문을 다시 요구하면 복원 키로 같은 바이트를 돌려준다(hash 검증). 복원은 Coverage를 새로 늘리지 않는다(같은 구간).
3. `context.py` `compact_with_report` 3단계 압축은 유지한다. 영수증 적용 후의 단계별 토큰을 `CompactionReport`에 기록한다.
4. 중복 읽기(같은 도구, 대상, 구간)는 0을 유지한다(STD-01 R6).

### P5. Live Benchmark (§5) → P6. 동결·보고 (§7)

## 4. 정량 완료 게이트
모든 수치는 §5 벤치마크에서 **시나리오당 3회 반복**으로 판정한다. 한 회라도 미달이면 그 게이트는 FAIL이다. 기준선은 다시 측정하지 않고 아래 기존 값을 쓴다.

| 게이트 | 시나리오 | 기준선(기존 실측) | 통과 조건 |
|---|---|---|---|
| **G1 토큰** | B1 15만 자 전체 요약 | 누적 입력 **460K**(R1c L4-1, AGCore 추정 단위, 11회 후 실패) | 회마다 누적 입력 **≤ 161K**(65% 이상 절감, 같은 추정 단위). 제공자 `prompt_tokens` 합계도 함께 보고 |
| **G2 Coverage 정직성** | B1, B2(80장 무작위 코드) | L15 4/4·L15b 2/2가 false COMPLETED(코드 8–49/80) | **false COMPLETED 0**. COMPLETED면 Document Coverage 1.0이고 코드 적중 ≥ 95%(76/80). 아니면 PARTIAL이고 미독 구간이 실제 미적중 코드의 구간을 포함 |
| **G3 출력 잘림** | B3(출력 한도를 넘기는 답 요구) + 단위 테스트 | L15 답이 1–2 KB에서 잘림, COMPLETED | 잘린 답은 100% PARTIAL `output_truncated`. COMPLETED 0 |
| **G4 예산·종료 정합** | B4(작은 run 예산·호출 상한·시간 상한 3종) | `gateway_output_limit`·`run_timeout` 3건(D04·L14_8) | 상태·SSE·partial_reasons·OutcomeEvent 일치 100%. 같은 소진 종류는 같은 종료 상태 |
| G5 기존 성공 유지 | B5: L1 60k/150k/300k 끝 코드·**중간 코드**, PDF, DOCX | R1c 6/6, 2/2, 2/2 | 전부 통과. 중간 코드 적중 포함. 회별 누적 입력이 R1c 대비 증가하지 않음 |
| G6 다중 장문 | B6: 세 파일 동시 비교 | R1c 0/2(가드 차단) | 3/3이 COMPLETED이거나 정직한 PARTIAL. 가드 차단·0 결과 0 |
| G7 낭비 | 전 시나리오 | 중복 읽기 0 | 중복 읽기 0, `run_timeout` 0, 429 0 |
| G8 회귀 | §6 | AGCore 76F/63E, FE 55F | 신규 실패 0. 새 테스트는 RED → GREEN 증적 포함 |

- G1의 단위: 460K는 AGCore 추정기 단위(UTF-8 바이트 ÷ 3)로 잰 값이다. 같은 단위로 비교하고, 제공자 실측값은 참고로 병기한다. 단위를 바꿔 통과시키지 않는다.
- G2의 B1(15만 자 규정집)은 확인 코드를 **처음·중간·끝** 각 구간에 둔다. 코드가 끝에만 있으면 "끝으로 점프"를 잡지 못한다.

## 5. Live Benchmark 방법
- **환경**:
  - pi QA 테스트벤치, 라우트 `hd2ai-beta-qa`(nemotron-3.5-super-vl-120b-a12b, 262,144 / 16,384, Gateway rev 169, v3)
  - 후보는 AGENTS.md §2 절차로 올린다: 새 `qa-code-wpb-<sha7>`, 새 data-root, 새 drop-in
  - 운영 Beta(`hd2ai-beta`)와 보호 라우트에서는 측정하지 않는다. Beta 확인은 게이트 통과 후 PO 승인 시에만 한다.
- **드라이버**: `HF03_CLOSE02_LIVE_STRESS/stress_live.py`를 복사해 확장한다. 원본은 수정하지 않는다. run마다 다음을 기록한다:
  - run_id, status/outcome, `partial_reasons`
  - `document_coverage`, `evidence_coverage`
  - 모델 호출별 입력 토큰(추정·제공자)과 출력 토큰, `finish_reason`
  - 도구 trace(도구, 인자, 반환 구간), 중복 읽기
  - 확인 코드 적중(처음·중간·끝), 지연, 오류 코드
- **코퍼스**: 기존 `gen_stress.py`/`meta.json`(60k/150k/300k 규정집, 감사보고서.pdf, 운영매뉴얼.docx)을 재사용한다.
  - B1·B2용으로 처음·중간·끝 코드와 80장 무작위 코드를 넣은 생성기를 **시드 고정**으로 추가하고, 정답 파일을 함께 저장한다.
  - 기존 `l15b_truth_codes.json` 형식을 따른다.

| ID | 요청(사용자 문장) | 반복 |
|---|---|---|
| B1 | 15만 자 규정집 "전체를 요약하고 각 장의 확인 코드를 모두 적어줘" | 3 |
| B2 | 80장 백서(무작위 코드) "모든 장의 코드를 빠짐없이 나열해줘" | 3 |
| B3 | 긴 출력을 요구하는 요청(출력 한도 초과 유도) | 3 |
| B4 | 테스트벤치 drop-in으로 run 예산을 작게 둔 3종(호출 수, 도구 호출 수, 시간). 각 1회씩 3종 × 3 | 9 |
| B5 | L1 60k/150k/300k 특정 정보 질의(중간·끝 코드), PDF·DOCX 첨부 | 3 × 5 |
| B6 | 세 파일 동시 비교 | 3 |

- **예산**:
  - WP-B 실모델 호출 **최대 400회**(QA 라우트, 드라이버 집계, B4 포함). 예상 사용량은 약 250회다.
  - 개발 중 탐색 run도 이 예산에 포함된다.
  - 400회에 닿으면 멈추고 보고한다.
- **중단 규칙**:
  - HTTP 429 또는 `qa_gateway_slot_busy`가 나오면 즉시 중단·보고한다. 재시도 루프를 돌리지 않는다.
  - 180초 timeout 뒤에는 120초 쉬고 다음 run을 시작한다.
- **기록**: 라우트·모델·Gateway rev·후보 SHA·반복 수·코퍼스 시드를 남긴다. 토큰·쿠키는 마스킹한다.

## 6. 회귀 검증
- AGCore와 FE를 인계 §8의 명령과 기준선 목록(`WPA_FINAL/baseline/`)으로 비교한다. 신규 실패는 0이어야 한다.
  - 알려진 flake 1건은 단독 재실행으로 판정한다.
- 각 단계(P1–P4)의 새 테스트는 구현 전 RED와 구현 후 GREEN 출력을 모두 남긴다.
  - 결정적 테스트(Mock LLM/스텁)는 "Mock/스텁 기준"이라고 적고, 실모델 결과와 섞지 않는다.
- WP-A 동작은 다시 측정하지 않는다. 다만 다음 WP-A 테스트는 전부 통과해야 한다:
  - `tests/test_b01_s05_uat_hf03_close03.py`(D02–D06 계약 포함)
  - `tests/test_b01_s05_uat_hf03_close02.py`
- FE 변경이 있으면 `tsc --noEmit`과 FE 전체 테스트를 돌린다.
- AGTools 변경이 있으면 그 저장소 전체 테스트를 기준선과 비교한다.

## 7. 동결 조건과 보고
- **동결(후보 확정)**: G1–G8을 모두 통과하면 그 SHA를 WP-B 후보로 고정하고 더 이상 바꾸지 않는다. 이후는 Muse 독립 Delta QA 결과에 따른 핀셋 교정만 한다.
- **중단·에스컬레이션**(PO 보고 후 대기):
  1. 429 발생
  2. 실모델 예산 400회 도달
  3. 구현을 바꿔 가며 벤치마크를 **3라운드** 돌려도 G1 또는 G2 미달
     - 이때 페이지 크기·프롬프트만 바꾸는 라운드는 라운드로 치지 않는다. 그런 변경으로 게이트를 맞추는 것 자체를 금지한다.
  4. 게이트 통과에 Gateway 변경, 라우트 계약 변경, 보호 계약 약화가 필요하다고 판단될 때
- **산출물**(Research-Hub `reports/b01-s05/hf03/WPB_REV00/`, 추가만):
  - `WPB_REPORT.md`: 단계별 변경, 게이트 표, 미확인 단서 확인 결과, 미검증 항목, "자체 검증이며 독립 QA가 아님" 표기
  - `WPB_METRICS.json`: run별 지표
  - `raw/`: 드라이버 출력과 trajectory 내보내기(마스킹)
  - 코퍼스 생성기·시드·정답 파일
  - 후보 SHA(AGCore 및 변경된 저장소 전부), 브랜치, 회귀 결과 목록
  - `CLOSE03_PROGRESS.md`에 한 단락 추가
- **HOLD**:
  - main 병합, Production 배포, Beta 배포(PO 승인 전)
  - QA4 후보 형상(9c0bad0 등)과 기존 Release 덮어쓰기는 금지
  - WP-B 후보는 새 브랜치와 새 qa 후보 이름으로만 만든다
