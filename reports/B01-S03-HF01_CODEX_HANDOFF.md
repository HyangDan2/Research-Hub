# B01-S03 / S03-HF01 → Codex 핸드오프 (2026-12-12)

**상태: WO-B01-S03-HF01 REV.01 완료, `b01-s03-hf01-freeze-v1`로 재동결, Final Gate에서 정지(STOPPED).**
- PO 결정 대기 중이다. Final Gate 결정 전에는 새 구현을 하지 않는다.
- Main 병합, Production 배포, S04 선행 구현 모두 하지 않은 상태이다.
- 상세 기록: `reports/WO-B01-S03-HF01_REPORT.md`, `reports/WO-B01-S03_CLOSURE_REPORT.md` §8–§9.

## 1. 작업 위치
- **Workspace.** `~/AGWS/HDAI-R36-PRE`.
- **Python.** `.venv` (Python 3.12.15). Gateway 테스트는 `.int01/venv-gw`를 쓰고, `NODE_PATH=../.int01/node/node_modules`를 지정한다.
- **Research-Hub.** 브랜치 `feat/b01-s03`, HEAD `7da9a78` 이후(이 문서 포함). 문서와 증빙은 모두 여기 있다.

## 2. 최종 SHA (Single Source of Truth)
| Repo | 역할 | Branch | SHA | Tag | 비고 |
|---|---|---|---|---|---|
| AGPilot0010 | Gateway (Server) | `feat/b01-s03-hf01` | `31b9de9` | `b01-s03-hf01-freeze-v1` | base `70eb0c3`. **미배포**: 공유 Gateway는 여전히 `b01-70eb0c3` |
| CDXPilot0007 | DTA | `feat/b01-s03-hf01` | `e1e5858` | `b01-s03-hf01-freeze-v1` | chat/credential 코드는 `d3838bb`와 AST 동일(scope guard PASS) |
| AGPilot0005 | AGCore | `feat/b01-s03-hf01` | `6853511` | `b01-s03-hf01-freeze-v1` | |
| AGPilot0006 | AGTools | `feat/b01-s03-hf01` | `7eeb4bc` | `b01-s03-hf01-freeze-v1` | |
| AGPilot0017 | Desktop | `feat/b01-s03-hf01` | `d21acb3` | `b01-s03-hf01-freeze-v1` | pin 전용. Pin의 SSoT는 `scripts/assemble_b01.sh`와 `release-manifest.json` |
| AGPilot0011 | Frontend | `feat/b01-s02` | `497facc` | (S02) | 변경 없음 |

이전 동결 태그도 그대로 유효하다. 이 태그들은 **삭제하거나 이동하지 않는다.**
- `b01-s03-freeze-v1`: AGCore `474686b`, AGTools `1f1096a`, DTA `12e516a`, Desktop `c569d38`
- `b01-network-freeze`: Gateway `70eb0c3`, DTA `d3838bb`

## 3. 산출물과 환경 상태
- **Desktop 후보(candidate).** `AGPilot0017/dist/candidate-s03-hf01/HDAI.app`.
  - 앱 안에 provenance 파일이 있다.
  - smoke 52/52 결과는 `evidence/b01-s03/hf01/candidate_s03_hf01_smoke.json`에 있다.
- **건드리지 않은 것.** 아래는 원래 상태 그대로이다.
  - `dist/HDAI.app`: 사용자가 실행 중인 앱이다(포트 8767, 8780–8782).
  - `candidate-s03`, `candidate-s02`, portable 빌드.
  - S02 UAT 스택: `.uat-s02`, 포트 18780–18782·18767·18768, PID 49144/49146/49147/49156/49163.
- **Pi 공유 Gateway**(raspberrypi, 192.168.219.122).
  - 운영 중인 release는 `b01-70eb0c3`이다.
  - state rev는 변경 전후 sha256이 같다. `embedding-profiles.json`이 없으므로 운영 중인 임베딩 프로파일과 route grant도 없다.
- **Pi 잔여물: `/home/pi/hf01-gw`.** HF01 후보를 격리해서 돌렸던 디렉터리이다.
  - 프로세스는 이미 종료했다.
  - 비밀 사본(callers, custom-keys, gateway.json)은 삭제했다.
  - code archive, `state/embedding-profiles.json`(테스트 사본), 로그는 남아 있다.
  - 필요 없으면 PO 승인을 받은 뒤 삭제한다.
- **External 요청 원장.** 경로는 `evidence/b01-s03/u36nv/pi_run/calls.jsonl`이다.
  - S03 누적 **30/100**이다. HTTP 429는 발생하지 않았다.
  - 한도 100은 상향하거나 리셋하지 않는다.

## 4. HF01에서 바뀐 계약 (코드 진입점)
- **Gateway** (`gateway.py::_embedding_contract`, `route_embeddings`).
  - `/internal/{route}/embedding-profile`에 다음 필드가 추가됐다: `input_types`, `input_type_required`, `input_type_source`, `embedding_identity`, `model_revision: REVISION_UNKNOWN`, `revision_available: false`.
  - role 값은 model check 결과에서만 가져온다. 모델 이름으로 분기하는 코드는 없다.
  - 필수 role이 빠진 요청은 provider를 호출하기 전에 422(`embedding_input_type_required`)로 거부한다.
  - Ollama로는 `input_type`을 보내지 않는다.
- **DTA** (`provider_adapter/api.py`). 같은 이름의 필드 3개를 추가했다(additive).
- **AGCore**
  - `app/workspace/retrieval_policies.json`과 `retrieval_policy.py`를 추가했다.
    - evidence gate threshold를 index fingerprint 문서에 바인딩한다. index key에는 들어가지 않는다.
    - NVIDIA 0.30은 `diagnostic_candidate`로만 등록돼 있다. 목록에만 나오고 적용되지 않는다.
  - `index_identity.reindex_required` / `authorize_reindex`: revision을 모르는 index는 재시작 후 다음처럼 동작한다.
    - state가 `reindex_required`가 된다.
    - 검색은 keyword-only로 떨어진다.
    - 자동 재임베딩은 0이다.
    - 기존 `POST /{ws}/index/reindex`로만 재구축한다.
- **AGTools**
  - `semantic_index.py`: 위와 같은 원칙이다. 재구축은 관리자 전용 `POST /api/v1/settings/embeddings/reindex`로만 한다.
  - `vector_index.gateway_embed`: Gateway 응답 `{"embeddings": [...]}` 형식을 지원하도록 고쳤다(이전 결함).

## 5. 검증 상태 (다시 돌리지 말고 재사용)
- **Full suite.**

  | Component | 결과 |
  |---|---|
  | Gateway | 193 passed / 2 skipped |
  | DTA | 110 passed |
  | AGTools | 250 passed / 1 skipped |
  | AGCore | failset 114, baseline과 동일 |

  - AGCore failset 비교 기준은 `evidence/b01-s01/hf02/suite_1042037_failset.ids`이다.
  - 로그는 `evidence/b01-s03/hf01/regression/`에 있다.
- **E2E.**

  | 경로 | 결과 |
  |---|---|
  | Server: AGCore/AGTools → HF01 Gateway 후보 → NVIDIA | PASS |
  | Desktop: AGCore/AGTools → DTA → Nano | PASS |
  | Desktop: DTA → NVIDIA | **NOT VERIFIED**. Desktop용 NVIDIA credential이 없다 |

- **Calibration.** K=4 stratified group CV, provider 호출 0.
  - 라벨: **PRELIMINARY DIAGNOSTIC — NOT FOR PRODUCTION PROMOTION.**
  - 보고서: `reports/b01-s03/HF01_PRELIMINARY_CALIBRATION_REPORT.md`.
- **C-5 Agent baseline Phase A/B: NOT VERIFIED.** S03에서부터 이어지는 미검증 항목이다.

## 6. PO 결정 대기 항목
1. NVIDIA nemotron-3.5-embed-8b를 기본 모델로 채택할지 여부. 현재 운영 기본값은 Nano / Local Hash이다.
2. NVIDIA calibrated policy 승격 여부.
   - 독립 검증이 필요하다: 새 corpus 또는 확장 corpus, 그리고 더 많은 missing-info 문항.
   - 승격 전까지 NVIDIA는 0.55 gate 때문에 evidence가 semantic-blind 상태이다.
3. Revision 선언 정책. 이 정책이 없으면 재시작할 때마다 명시적 reindex가 필요하고, 448 passage 기준 외부 호출이 약 15회 든다.
4. Gateway `31b9de9`를 공유 Gateway에 배포할지 여부. 배포는 별도 승인이 필요하다.
5. Desktop NVIDIA credential 경로 검증. 키는 PO가 직접 입력한다.
6. S03에서 이어진 항목들.
   - LARGE_SINGLE instruct −2/32 정책.
   - AGTools legacy endpoint 정리.
   - `_grounded_step` 제거.
   - GC 실제 삭제. 아직 승인되지 않았다.
7. Pi `/home/pi/hf01-gw` 잔여물 정리.

## 7. 재현 레시피 (필요할 때만)
- **Pi 접근.** ControlMaster 소켓으로만 접속한다.
  ```bash
  ssh -S ~/.ssh/cm-rpi -o ControlMaster=no raspberrypi '<cmd>'
  ```
  소켓이 없으면 PO에게 다시 열어 달라고 요청한다.
  ```bash
  ssh -M -S ~/.ssh/cm-rpi -o ControlPersist=yes -fN raspberrypi
  ```
- **격리 Gateway 후보.**
  1. 대상 commit을 `git archive`로 `/home/pi/hf01-gw/code`에 푼다.
  2. state 사본을 만들고, 그 사본에서만 프로파일과 grant를 만든다(`EmbeddingProfilesStore.replace`).
  3. runtime `/opt/hd2lab-ai-gateway/runtimes/b01-eb65ebc/venv/bin/python -m uvicorn gateway:create_app --factory --uds /home/pi/hf01-gw/api.sock`로 실행한다.
  4. Mac에서 포트를 포워딩한다.
     ```bash
     ssh -S ~/.ssh/cm-rpi -O forward -L 127.0.0.1:18990:/home/pi/hf01-gw/api.sock raspberrypi
     ```
  - 종료할 때는 uvicorn 자식 PID까지 kill한다. bash wrapper만 죽이면 uvicorn이 남는다.
- **격리 DTA.** `git archive e1e5858`로 받아 `127.0.0.1:18867`에서 띄운다. 등록 정보는 `evidence/b01-s03/u31/u31_live_parity.py`의 `NANO_MODEL`을 쓴다.
- **E2E harness.**
  ```bash
  python evidence/b01-s03/hf01/e2e/hf01_e2e.py <agcore|agtools> <gw|dta> <base_url> <route> <token_file> <state_dir> <out.json>
  ```
  - AGCore와 AGTools는 둘 다 `app` 패키지를 쓰므로 반드시 별도 프로세스로 실행한다.
  - 모든 요청은 원장에 사전 예약된다. 실행당 상한은 6이다.
- **Desktop 후보 조립과 smoke.**
  ```bash
  HDAI_ASSEMBLE_OUT=<dir> bash AGPilot0017/scripts/assemble_b01.sh
  ```
  ```bash
  python evidence/b01-s03/u36/smoke_alt_ports.py AGPilot0017/scripts/smoke_b01.py --app <app>/Contents/Resources --out <json>
  ```
  smoke는 대체 포트를 사용하므로 UAT 포트와 충돌하지 않는다.

## 8. 주의사항 (이전 세션에서 겪은 함정)
- AGCore suite는 `data/runtime_config.json`을 다시 쓴다. 매번 실행 후 `git checkout data/runtime_config.json`으로 되돌린다.
- AGCore full suite는 `--continue-on-collection-errors -rfE` 옵션으로 실행하고, failset을 node ID 단위로 비교한다.
- AGTools semantic 큐는 기본값이 paused이다. 테스트나 harness에서는 `set_paused(False)`가 필요하다.
- Gateway 응답은 `embeddings` 형식이고, DTA 응답은 `data[]` 형식이다. 둘 다 처리해야 한다.
- Gateway를 거치면 index의 `model_id`는 provider 모델명이 아니라 Gateway ref(`custom/nv43ba082fdf81`)이다. 실제 provider 모델은 `embedding_identity`에 있다.
- Gateway 후보의 `usage.sqlite3`는 embedding 호출을 세지 않는다. 호출 수는 클라이언트 쪽 원장만 신뢰한다.

## 9. 규칙 (WO 상시 제약)
- **배포·병합·S04**
  - Main 병합, Production 배포, S04 선행 구현을 하지 않는다.
  - 기존 Freeze Tag를 삭제하거나 force-move하지 않는다.
- **운영 환경과 인증**
  - 운영 nginx, production route, SSO redirect URI, cookie path를 변경하지 않는다.
  - 인증·권한 계약을 우회하지 않는다.
  - 테스트를 우회하거나 제품 계약을 완화하지 않는다.
- **DTA.** chat route, routing, credential, auth, provider chat behaviour를 바꾸지 않는다. 바꾼 뒤에는 `dta_scope_guard.py`로 확인한다.
- **Credential**
  - git, 로그, 증빙, CLI 인자 어디에도 넣지 않는다.
  - NVIDIA 키는 Pi에만 두고, PO가 직접 입력한다.
- **콘솔과 model check.** DTA 콘솔의 Test / Discovery / Testbench를 누르지 않는다. Gateway 자동 model check를 실행하지 않는다.
- **외부 호출**
  - HTTP 429가 처음 발생하면 전체 시험을 중단한다. 재시도하지 않는다.
  - 유료 provider로 전환하지 않는다.
  - 외부 호출 한도 100은 누적값이며 리셋하지 않는다.
- **QA**
  - PO UAT를 대리 수행하지 않는다.
  - 측정하지 않은 KPI나 미검증 항목을 PASS로 처리하지 않는다.
  - 결과 수치를 임의로 만들지 않는다.
- **작업 방식.** Work Order 하나에 세션 하나로 진행한다. 별도 엔지니어나 서브에이전트를 추가하지 않는다.
