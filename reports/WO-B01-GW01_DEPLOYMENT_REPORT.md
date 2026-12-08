# WO-B01-GW01 — Gateway 배포 및 Prompt Ownership 검증

2026-12-08 KST. PO의 ControlMaster 배포 지시를 받아 Pi 공유 AI Gateway를 `04ca6cd837b83c82348444e0fb893532a9530156`에서 `3b9465972a4d9bf365c2f5567c19de842ac5624e`로 전환했다. 릴리스는 AGPilot0010 `recovery/r34-desktop`의 확정 Git tree와 파일 단위로 일치한다. 서비스의 Python은 3.12.16이며 잠금 의존성과 `hd2-inference-engine` 설치를 검증했다. 아키텍처 상태는 **UNCHANGED**다. 제품 소스, Main, AGCore 및 Frontend 배포에는 변경이 없다.

정책 revision은 `140 → 141`이다. 배포 파일의 SHA-256은 `2214f5a795ad61fc43306c06ff23608dea6ddc9915822646935fb810f2716f07`이다. 라우트 버전 및 모델·fallback·토큰 한도를 유지했다.

| Route | 적용 Prompt Mode | Context Overflow |
| --- | --- | --- |
| `hd2ai-beta` | `passthrough` | `reject` |
| `hd2ai-beta-qa` | `passthrough` | `reject` |
| `hd2ai-public` | 기존 `override` | 기존 `trim` |
| `hd2ai-solver` | 기존 `merge` | 기존 `reject` |

## A–D 검증

- **Baseline.** Pi 격리 환경 전체 회귀 111건 통과. 일반 checkout에서 빠진 서버 배포·복원 테스트 4건도 Server-HQ 정본 스크립트를 연결해 별도 통과했다. 별도 루프백 인스턴스를 종료했다.
- **Prompt Ownership.** Beta/Beta-QA의 실제 NVIDIA 발신에서 `system → user → assistant(tool call) → tool → user` 전체 배열과 Tool 정의가 입력과 일치했다. Context/Evidence 및 Tool 결과가 보존됐고 Persona와 no-think suffix 주입이 없었다. 동일 Tool 이력으로 SSE를 파싱해 실제 본문, `stop`, `[DONE]`을 확인했다. 초과 입력은 양쪽 모두 `422 context_exceeded`와 `provider_dispatched=false`로 반환했다.
- **AGCore.** Pi의 활성 Beta·QA graph는 조립된 `messages`를 Gateway로 전달한다. 이 호출에 `task_instructions`와 `include_persona`를 넣지 않으며 `invalid_task_instructions` 재시도는 Legacy Planner 쪽 코드에 있다. 메인 프로세스에 `AGCORE_R3_LLM_PLANNER=on`이 남아 있었으나 배포된 graph의 진입점과 호출 경로에서 Planner 연결을 찾지 못했다. Legacy Planner 형태를 후보에 별도 재현하면 같은 system 지시가 두 번 들어갔다. 이는 현재 실행 트래픽에서 관측한 중복이 아니라 Legacy 경로 재활성화 시의 재현 결과다. 별도의 내부 작업 JSON 호출은 지시문을 `task_instructions`로 한 번 전달하는 경로임을 확인했다.
- **Public/Solver.** 양 라우트의 기존 기본·fallback Provider payload 해시가 후보와 일치했다. EXAONE과 Gemini에서 각각 실제 비스트리밍·SSE를 확인했다. 인증 없음과 교차 Route 토큰은 403, 유효 토큰은 200이었다. 배포 뒤 고정된 limits를 두 라우트에서 다시 확인했다.
- **Embedding.** 운영 사본에는 기존 임베딩 바인딩과 활성 프로파일이 없었으며 기존/대상 모두 legacy 상태였다. 기존과 동일한 미등록 응답을 확인했다. 격리 QA 프로파일은 Nano에서 실제 1,024차원 벡터 두 개를 반환했다. 미허용 Route·모델은 각각 403, 배치 초과는 413이었다. QA 프로파일은 운영 정책에 추가하지 않았다.

## 전환·복원

Gateway와 기존 QA Gateway bridge를 같은 systemd 전환으로 재시작한다. QA bridge는 공유 Gateway 소켓의 inode를 읽기 전용으로 바인드하므로 Gateway 재시작 후 새 소켓에 다시 연결되어야 한다. 첫 전환은 bridge 준비 전 검증으로 자동 복원됐다. 재시도는 새 프로세스와 소켓 inode, 인증된 `/limits`를 확인한 뒤 진행했고, 배포 후 실제 Beta JSON과 QA bridge 경유 SSE가 모두 200이었다. 운영 헬스와 기존 Public/Solver limits도 재확인했다.

복원은 운영 정책의 현재 해시가 이 배포 기록과 일치하는지 확인한 뒤 수행한다. root 전용 Pi 백업 `gw01-20261208`에서 전환 직전의 정책과 이전 정책 파일을 소유권·권한을 유지해 원자적으로 복원하고, `current`를 `r32-04ca6cd`로 되돌린다. GW01 Python 실행 경로 drop-in을 제거하고 `daemon-reload` 후 두 Gateway 서비스를 함께 재시작한다. 기존 SHA, Gateway health, 양쪽 소켓 inode 일치와 QA bridge 및 공유 Route의 인증된 `/limits`로 복원을 판정한다. 첫 전환에서 이 경로로 이전 릴리스와 서비스 상태를 실제 복원했다.

검증 증빙은 Pi의 비공개 `gw01-qualification`에 보존했다. 해당 디렉터리의 임시 자격 증명 사본을 제거했다.
