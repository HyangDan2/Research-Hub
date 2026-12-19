# Development Mission Control

Research Hub 전역 내비게이션의 `Mission Control` 또는 `#/mission`에서 연다.
비공개 v1 JSON을 선택하면 다음 담당, 남은 행동, 최종 확인 시각과 원본 링크를 표시한다.
아카이브는 **완료된 업무 단위**로 구분한다. 패키징 완료와 실기 검증/정식 출시를 하나의 상태로 합치지 않는다.

## 데이터 경계

- ChatGPT 마스터 세션을 업무 발생 기준으로 삼고, GitHub 오더·ACK·실행 결과 등으로 별도 확인한다.
- 현재 버전은 파일을 열어보는 읽기 전용 화면이다. ChatGPT나 GitHub를 자동 조회하지 않으며 원격 저장·업로드·브라우저 영구 저장을 하지 않는다. 새로고침 또는 화면에서 지우기로 표시를 지울 수 있다. 원본 JSON은 개인 저장소에서 관리한다.
- 프로젝트 업무·세션 링크·실제 스냅샷은 공개 저장소/Pages/테스트에 넣지 않는다. 공개 서비스에 민감한 회사 자료나 인증 정보가 담긴 파일을 불러오지 않는다.
- 오더 작성, 발행, ACK, 실행 증거를 구분한다. 완료 선언에는 결과 링크 또는 검증 근거를 남긴다.
- React 평문 렌더링과 HTTPS 링크만 사용한다. 브라우저 메모리의 스냅샷을 URL, 로그, 브라우저 영구 저장소로 복사하지 않는다.

## 비공개 스냅샷 v1

최상위는 `schemaVersion: 1`, `reviewedAt` (시간대 포함 ISO 8601), `tasks` (최대 300개).
각 항목은 고유 `id`와 `project`, `title`, `state`, `status`, `assignee`,
`summary`, `next`, `updatedAt` (시간대 포함 ISO 8601), `links` (1~5개의 `{label,url}`)를 가진다.
`state`는 `owner`(내가 할 일), `delegated`(맡겨둔 일), `archived`(완료 아카이브).
작성·발송 여부나 UAT가 불명확하면 `status`에 그대로 쓰고 아카이브하지 않는다.
