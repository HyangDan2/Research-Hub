# WO-B01-S05-ADAPTIVE REV.01 · Muse QA Handoff

후보 **`b01-s05-adaptive-rev01-qa1`** · **ENGINEERING VERIFIED / PERFORMANCE NOT VERIFIED**. Gate B 조건부 인계다. 독립 QA와 PO UAT는 **PENDING**이다. [후보 릴리스](https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-s05-adaptive-rev01-qa1) · [패키지 Manifest](RELEASE_MANIFEST.json) · [Engineering 증적](ENGINEERING_VERIFICATION.md)

1. 비공개 릴리스에서 대상 아카이브와 `SHA256SUMS`를 받는다. 아카이브 해시, Desktop 조립 SHA, AGCore와 Frontend 핀을 대조한다. `RELEASE_MANIFEST.json`에 전체 파일명과 체크섬을 기록했다.
2. 격리 상태 경로에서 기동한다. 기능 검증은 후보 환경에 `AGCORE_S05_ADAPTIVE_ENABLED=1`을 적용한다. 포터블 Desktop에서는 패키지 Python으로 `tools/smoke_b01.py --app app --work <격리 작업 디렉터리> --out <결과 JSON>`을 실행한다. 기본 루프백 테스트 포트의 점유 여부를 먼저 확인한다. Server에서는 기존 [로컬 스모크 스크립트](https://github.com/HyangDan2/Research-Hub/blob/c3667f7df0b66900d4380121cc8dd360232cd80b/reports/b01-s04/core/smoke_server_candidate.py)를 사용한다.
3. [Acceptance Matrix](ACCEPTANCE_MATRIX.md)의 S05 변경 경로를 판정한다. 자식 범위 및 집계 예산, 동일 run 승인·취소, stale Workflow와 UNKNOWN 효과, 평가 없는 승격 거부, 새로고침 이후 계층 복원을 확인한다. Engineering fixture와 실제 플랫폼 실행을 구분한다.
4. Windows x64, Linux x64, Linux arm64는 조립·CRC·핀·해시를 검증했다. 이 세 플랫폼의 S05 실행 증적은 대기 중이다. 실제 Provider는 승인된 모델과 Ledger가 확인될 때까지 호출하지 않는다. 사용 가능해지면 동결 평가 계약에 따라 실행하고 첫 HTTP 429에서 중단한다. [Evaluation Contract](EVALUATION_CONTRACT.md)
5. 후보 검증을 종료하려면 후보 프로세스를 중지한다. 독립 상태 및 UNKNOWN 효과 원장을 보존하고 HF02는 이전 형상 전용 상태로 기동한다. S04의 HF01 롤백 후보도 유지한다. [PO UAT 및 복원 체크리스트](PO_UAT_CHECKLIST.md)

실제 실행 대상·운영체제·조건·결과와 미실행 항목을 독립 기록에 연결한다. 실측 Task Success, Accuracy, 15% Reference Cost 절감, Formal Acceptance는 미판정이다. Main 병합과 운영 배포는 HOLD다.
