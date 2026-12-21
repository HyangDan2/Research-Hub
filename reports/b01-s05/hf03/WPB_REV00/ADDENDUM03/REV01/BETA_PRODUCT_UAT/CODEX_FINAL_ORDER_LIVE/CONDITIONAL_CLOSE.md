# WP-B Conditional Close

PO Kujo의 클로징 오더를 적용했다. 마지막 실모델 제출과 원시 증적은 보존했다. B3·B5·B6 추가 교정, Live 재검증, Duet 일괄 재감사 준비를 종료했다. 착수 시 남아 있던 실행은 없었다. **제품 판정은 WP-B REJECTED / QA4 HOLD**다. B1 PASS, B2 PASS, B4 조건부 PASS와 H01–H12 NOT RUN을 유지한다. 임베딩은 NVIDIA 함수 DEGRADED의 외부 원인과 keyword-only 조건으로 보존했다.

[PO 클로징 오더](https://github.com/HyangDan2/Research-Hub/issues/10#issuecomment-7929177536) · [마지막 실모델 제출](https://github.com/HyangDan2/Research-Hub/issues/10#issuecomment-7923365030) · [실행 형상과 결과](README.md)

## 기술 부채 이관

| 항목 | 보존 판정 | 잔여 기술 부채 및 근거 |
| --- | --- | --- |
| B3 | 기존 Live FAIL 1/3. 교정 후보 새 Live NOT RUN | DTA의 일반·스트림 `output_limit`를 본문 0자일 때도 `PARTIAL/output_truncated`로 처리하는 AGCore 교정과 오프라인 RED → GREEN을 보존한다. 적용 형상의 Chrome 실기 종료 일치는 미검증이다. [교정·SHA](https://github.com/HyangDan2/Research-Hub/issues/10#issuecomment-7921988802) |
| B5 | G5 FAIL. 15회 중 검증된 직접 정답 0, PARTIAL 7, FAILED 8 | 목표별 원문 근거가 확보돼도 최종 답안의 자료 구조가 파싱되지 않으면 검증된 발췌만 전달한다. 입출력 비용과 제공자 오류도 잔여 문제다. [B5 증거 묶음](candidate-4e75bbb/) |
| B6 | G6 FAIL. 정직한 PARTIAL 1, FAILED 2 | 계획 갱신의 근거 오류가 반복되고 바깥 Run deadline에서 읽은 범위가 남아도 결과 본문이 비는 경로가 확인됐다. 비교 답안 전달과 근거 보존은 미완료다. [B6 증거 묶음](candidate-4e75bbb/) |

## 다음 작업 상태

- **#13 범위 확인 완료, OPEN.** 기존 IDEATION과 별도 PO 합의를 기준으로 Workflow 조회 경계 후보 `3d8d3046490a564857fe902d5d6782874e956121` 및 11/11 증적을 보존한다. 승인된 통합 SHA가 확정되면 후보 한 커밋만 대조하고 집중 회귀를 확인한다. 구현 전환·PR은 보류다. [#13 순서 보고](https://github.com/HyangDan2/Research-Hub/issues/13#issuecomment-7930212867)
- **#14 CLOSED 확인.** `b675841be2bdba7be18e7d150f95130cbe796394`는 원격 `fix/research-hub-14-retire-qa-bypass`에서만 확인됐으며 AGCore `origin/main`의 조상이 아니다. Server-HQ `origin/main` `c9aab82c11fb13edc0de5356df39f3edb988d8ea`의 일반 워크플로·설정·운영 스크립트에 폐기 QA 스택의 설치 참조가 없다. 별도 디렉터리에는 비활성 `.pending` 템플릿 9개와 수동 배치 문서가 남는다. 이 확인은 Git 소스 검사이며 Pi 재배포는 미실행이다. 재개방 요청은 없다. [#14 종결](https://github.com/HyangDan2/Research-Hub/issues/14#issuecomment-7901674566) · [Server-HQ 기준](https://github.com/HyangDan2/Server-HQ/tree/c9aab82c11fb13edc0de5356df39f3edb988d8ea)
- **UAT 3건 오프라인 구현·검증 완료.** FE 작업 트리 `fix/post-wpb-uat-display`, 기준 `c05d341abb27e19373c1e92ae5e696770dfebf48`. 사전 계획 게이트에서 거부된 읽기는 후속 읽기가 실제 성공하면 중립 표시한다. 유효한 실패 코드를 보존하며 실행 중 시간은 실제 경과 시간으로 표시한다. 동일 계획 카드는 숨기고 턴별 상태는 보존한다. 재연결 버퍼 만료는 기존 오류 배너 대신 대화에 상태를 남긴다. 사용자가 설명을 요청하거나 같은 대화에서 다음 메시지를 보내면 기존 Agent 요청으로 상태를 전달해 모델이 설명하며, 만료된 실행을 자동으로 다시 실행하지 않는다. 타입 검사·Beta 형식 번들 빌드 PASS, 기준 157 PASS / 55 FAIL, 후보 162 PASS / 55 FAIL, 신규 실패 0. 제품 FE 브랜치 커밋·푸시·배포와 실제 Beta UAT는 미실행이고 검토 패치와 테스트 증거를 첨부했다. [검토 패치](POST_WPB_UAT.patch) · [FE 회귀 비교](post-wpb-uat-regression.json)

## 브랜치 현황

[인벤토리](closing-branches.tsv)에 AGCore 50, DTA 10, FE 33, HDAI 14, Research-Hub 28개, 총 135개 로컬·원격 항목의 브랜치명, HEAD, 기준 브랜치, 병합 여부, 마지막 커밋 및 보존 사유를 기록했다. 병합 상태는 Git 조상 관계로 확인했다. DTA는 원격 기본 브랜치 `recovery/r34-desktop`, 나머지는 `main`을 기준으로 사용했다. 목록은 이 종료 보고 커밋을 만들기 전 스냅샷이다.

삭제 검토 후보는 조상 관계상 이미 병합된 AGCore `feature/runtime-r1-corrective`, FE `feat/wo-02a-r12-downstream-sync`, Research-Hub `feat/research-hub-r100` 세 건이다. 참조와 소유자를 확인하고 PO가 승인하기 전 보존한다. 미병합 127개와 기술 부채·증거·#13·#14 브랜치는 보존했다. 브랜치 삭제, main 병합, Release, 운영 배포 및 Pi 이식은 수행하지 않았다.
