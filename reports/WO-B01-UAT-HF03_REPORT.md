# WO-B01-UAT-HF03 — AI Gateway Final UAT Correction & UI Alignment

- 일자: 2026-12-09 · Phase B0.1 S01 Final PO UAT · **Checkpoint 1 HOLD 유지**
- Gateway: `HyangDan2/AGPilot0010` `fix/b01-uat-hf03` **`39a55b59dc40dfff441b6f1759e84a1395e71c11`**
  - 기준 `eb65ebc`(동결). PR #10은 Draft이며 base는 `feat/b01-net01-fix`.
- 운영 배포, 운영 모델 등록, 설정 반영, main 병합, S02 착수: **하지 않음**.
- 실제 Provider 추론과 Capability Probe: **하지 않음**. 모든 검증은 Mock 응답으로 했다.
- 증적: `evidence/b01-uat-hf03/`
  - `GW01_ROOT_CAUSE.md`, `hf03.diff`, `diffstat.txt`
  - `pytest_*.txt`, `ui_smoke.txt`
  - `screens/`

## 결과
| 항목 | 결과 | 비고 |
|---|---|---|
| GW-01 Gateway Unavailable | 원인 확정·교정 | 정책 파일을 쓸 때 chown EPERM이 503으로 바뀌던 문제. `GW01_ROOT_CAUSE.md` 참조. 예외 은폐나 Toast 제거 없음. 이제 로그를 남김 |
| GW-02 Embedding Profile 메뉴 | 제거·통합 | 상단 메뉴를 삭제했다. 프로파일 생성·편집·삭제·연결 시험은 서비스 할당 표의 "임베딩 프로파일 관리" 모달로 옮겼다. 할당은 기존 표를 쓴다. API, store, grants, 데이터 구조는 바꾸지 않았다 |
| GW-03 `qwen3-embedding:0.6b` | 등록 기능 구현 | 모델 등록 → "임베딩 모델 등록"(엔진 Ollama). Ollama 설치 목록에서 확인한 뒤 `ollama/qwen3-embedding:0.6b`로 추가한다. 선언은 Embedding 지원, Chat 미지원. 임베딩 할당 후보가 되며 자동 할당은 없다 |
| GW-04 NVIDIA 8B | 등록 기능 구현 | `nvidia/nemotron-3.5-embed-8b`(NVIDIA `/v1/models` 카탈로그에 있음). 기존 NVIDIA base_url과 인증을 재사용하는 Custom Engine(`key_ref nvidia`, ref `custom/nv<sha256 12자리>`)으로 만든다. 선언은 Embedding 지원, Chat 미지원. 기존 NVIDIA 모델과 할당은 그대로다 |
| GW-05 Reasoning 판정 | 감사·교정 | 아래 참조 |
| GW-06 Model Preset | 모달 전환 | 목록에서 행이나 "새 프리셋"을 누르면 모달이 열린다. 저장·취소·닫기를 구분하고 미저장 변경을 보호한다(취소·✕·Esc). 기존 API와 revision guard를 쓴다. 저장하면 모달이 닫히고 목록을 새로 고친다 |
| GW-07 Service Profile | 모달 전환 | GW-06과 같다. 주·차선 프리셋과 전환 조건을 유지한다. "주 프리셋 편집"을 누르면 프로파일 모달이 닫히고 프리셋 모달이 열린다 |

### GW-05 Reasoning 판정 감사
- **원인 1: 응답 형식.** Gemini OpenAI 호환 엔드포인트는 thought를 요청하지 않으면 추론 흔적을 돌려주지 않는다.
  - 기존 판정은 `reasoning_content` 계열과 `<think>`만 인정했다.
  - 그래서 정답을 내더라도 `no_feature_evidence`(판정 보류)가 나왔다.
- **교정 1: 증거 인정 범위.** 판정 근거로 다음을 인정한다.
  - message `thinking`·`reasoning`·`reasoning_content`
  - `usage.completion_tokens_details.reasoning_tokens > 0`
  - 비어 있지 않은 `<think>`·`<thought>` 블록
  - Gemini `extra_content.google.thought_signature`
- **교정 2: Gemini 요청.** Gemini 호스트(`generativelanguage.googleapis.com`)에 대한 Reasoning 검사에만 `extra_body.google.thinking_config.include_thoughts=true`를 추가한다. 이 변경은 model_checks 안에서만 했고 Provider Adapter는 바꾸지 않았다.
- **유지:** 정답만 있거나, HTTP 200만 있거나, 모델명에만 근거하면 계속 판정 보류다.
- **원인 2: 상태 표시.** 검사 실패(`failed`)가 배지에서 판정 보류와 섞여 "검증 실패"로 표시되었다.
- **교정 3: 상태 분리.** `failed`를 별도 상태로 둔다. 결과 목록과 배지는 같은 표를 쓴다.

| 상태 | 표시 |
|---|---|
| supported | 검증됨 |
| unsupported | 미지원 |
| unverified / no_feature_evidence | 판정 보류 |
| failed / HTTP 오류 / timeout | 검사 실패(코드 표시) |
| not_probeable | 검증 불가 |
| 검사 이력 없음 | 미검증 |

- 선언(체크박스)과 검증(배지)은 계속 분리되어 있다.
- 기존 테스트 1건의 계약을 바꿨다: 실패한 tool probe는 이제 `verified=='failed'`다. 기존에는 `unverified`였다. 실효 상태는 계속 `unverified`이고 `verified_supported`는 False다.

## 공통 UI 계약
- 모달은 기존 `custom-dialog`를 재사용한다. 새 프레임워크는 쓰지 않았다.
- native `<dialog>` 모달의 scrim이 배경 클릭을 막는다. 페이지 스크롤을 잠근다. 긴 Form은 모달 안에서 스크롤되고, 동작 버튼은 하단에 고정된다.
- 모바일(390px)에서는 전체 화면 시트로 열린다.
- Playwright로 데스크톱 1366px와 모바일 390px를 확인했다. 변경 후 화면 16장에서 문서와 모달 모두 가로 넘침이 없다.
  - 변경 전에는 모바일 임베딩 탭에서 가로 넘침이 있었다.
  - 스크린샷: `screens/before-*`, `screens/after-*`.
- 자산 cache-bust를 `?v=uat-hf03`으로 올렸다.

## 테스트 (변경 범위 · 1회)
- Gateway pytest 전체: **164 passed, 2 skipped**. 기준선은 140 passed / 2 skipped이고 신규 24건이 추가되었다. 삭제하거나 약화한 테스트는 없다.
  - 계약 변경 2건: 위 GW-05의 1건, 그리고 섹션 테스트가 이제 "레거시 임베딩 메뉴 없음 + 할당 표에서 접근 가능"을 검증한다.
- 신규 `tests/test_b01_uat_hf03.py` 24건:
  - GW-01 4건
  - 임베딩 모델 등록 4건: Ollama/NVIDIA, 추론 호출 0건, 자동 할당 없음, Chat 검사 제외, 중복 409, 미설치 404
  - Reasoning Mock 판정 12건
  - Gemini 요청 형식 2건
  - 상태 분리와 UI 어휘 2건
- jsdom UI smoke: **47 ok / 0 FAIL**(기존 20건 + HF03 27건)
- O-2 자동 Model Check OFF 테스트 통과. 재활성화하지 않았다.

## 미검증 항목
- 실제 Gemini API가 `include_thoughts` 요청에 `<thought>` 또는 thought_signature를 돌려주는지는 확인하지 않았다(실제 추론 금지). → 배포 후 PO가 Gemini 3.6 Flash를 수동으로 재검사해야 한다.
- NVIDIA `nemotron-3.5-embed-8b`:
  - 차원 정보가 카탈로그에 없다.
  - 임베딩 호출 시 `input_type` 요구 여부를 확인하지 않았다.
  - → 연결 시험은 PO 승인 후 진행한다.
- 실제 브라우저 확인은 Mock API를 쓴 로컬 Playwright로만 했다. Pi Beta 실화면 UAT는 PO가 진행한다.

## 운영 반영 (PO 승인 필요 · 미수행)
1. Gateway `39a55b5`를 운영(공유 Gateway)에 배포한다. 이 배포 전까지 운영의 모든 정책 저장은 503으로 실패한다.
   - 배포 전 임시 조치가 필요하면 state 파일 2개를 chgrp한다.
2. 배포 후 관리 화면에서 두 모델을 등록한다.
   - `qwen3-embedding:0.6b`(Ollama)
   - `nvidia/nemotron-3.5-embed-8b`(NVIDIA)
3. 등록 후 임베딩 프로파일을 만들고 서비스에 할당할지는 PO가 판단한다. 자동 할당은 없다.
4. Gemini Reasoning을 수동으로 재검사한다(PO 수동 실행).

## 원칙 준수
- AGCore, AGTools, DTA, Shared Frontend, Inference Runtime, Provider Adapter, Embedding Backend와 저장 구조는 변경하지 않았다.
- 신규 Engine, Registry, Wrapper는 만들지 않았다. 기존 custom engine과 local model 경로를 재사용했다.
- 기존 서비스의 모델 할당은 변경하지 않았다. main 병합과 force push는 하지 않았다.

## 운영 배포 (PO 승인 2026-12-09) — 완료
- 21:20 KST에 공유 AI Gateway(`hd2lab-ai-gateway`)를 `39a55b5`로 바꿨다.
  - 새 release는 `releases/b01-39a55b5`이고, `git archive 39a55b5` 그대로 56개 파일이다(tar sha256 `9149f655…`).
  - 실행 중이던 `b01-eb65ebc`와 비교하면 차이는 HF03 변경 10개 파일뿐이다.
- runtime은 기존 `runtimes/b01-eb65ebc/venv`를 그대로 쓴다. HF03는 `packages/`와 `requirements.lock`을 바꾸지 않았다. drop-in과 unit도 변경하지 않았고 `current` symlink만 교체했다.
- 확인 결과:
  - 서비스 active, `/health` 200
  - 프로세스 cwd는 새 release, 그룹은 `www-data`만이다(운영 조건 그대로)
  - 관리 화면과 API는 인증 없이 401이다(정상)
- GW-01 운영 조건 검증:
  - 방법: 서비스 계정으로(`setpriv`, gid `www-data`만) 운영 `gateway.json` 사본에 저장해 봤다. 사본의 소유자와 권한은 운영과 같은 서비스계정:서비스그룹 600이다.
  - `b01-eb65ebc`: `PermissionError` (재현)
  - `b01-39a55b5`: 저장 성공. 결과 파일은 서비스계정:`www-data` 600이다.
  - 사본은 삭제했다. 운영 데이터는 변경하지 않았다(rev 141).
- 배포 전 state 백업은 Pi의 root 전용 디렉터리(`b01-hf03-predeploy-20261209T212016`)에 있다.
- 롤백 절차:
  1. `current`를 `releases/b01-eb65ebc`로 되돌린다.
  2. `systemctl restart hd2lab-ai-gateway`를 실행한다.
  - runtime과 drop-in을 바꾸지 않았으므로 이 두 단계면 된다.
- 하지 않은 것 (PO 판단 필요):
  - 두 임베딩 모델 운영 등록
  - 임베딩 프로파일 생성과 할당
  - Gemini Reasoning 재검사
  - NVIDIA embed 연결 시험
  - 이 중 실제 Provider 호출이 따르는 항목은 PO가 직접 실행한다.
