# Live 원시 증적

- [승인 v3 코호트](raw/v3-live-rest-sse-trajectory.json.gz)에는 23개 REST 스냅샷과 Trajectory API 응답, 실행 중 수집한 terminal SSE 프레임이 있다. 드라이버 이름 `run-B1B2`는 B1 1회만 포함하며 `run-RESUME`은 그다음 22개 실행이다. 일부 범위를 검사 중인 이전 리스가 남았을 때는 Pi의 기존 입장 원장을 읽기 전용으로 관찰했다.
- [격리 v4 코호트](raw/v4-excluded-h-rest-sse-trajectory.json.gz)는 평가 범위 밖으로 표시했다. H08은 Trajectory만 남았다. Agent 요청에는 고정 Fixture의 질문과 Workspace 파일 이름을 포함했다. 정답 및 평가 결과 파일은 모델에 전달하지 않았다.
- [사후 읽기 전용 추출](raw/read-only-export.json.gz)은 실행별 저장된 Trajectory, SSE 재조회 상태 및 해당 기간 브리지 입장 행을 포함한다. 승인 실행의 SSE 재조회는 보존기간 경과로 HTTP 410이었다. 이 실행의 SSE 종료 프레임은 실행 시점에 보존한 v3 아카이브를 참조한다. 브리지 원장은 v4 구간의 12개 행만 사후 보존했다.
- 원시 파일은 합성 벤치마크 데이터에 한정했다. 서비스 토큰과 내부 upstream 주소를 마스킹했다. 각 아카이브는 상대 파일명을 키로 하는 JSON 객체이며 `gzip -dc`로 읽을 수 있다. [지표 산출 코드](reduce.py)는 아카이브에서 복원한 파일과 고정 [Coverage 정답](raw/coverage-truth.json)을 사용한다. [v3 드라이버](benchmark.py)와 [v4에서 중단한 드라이버](benchmark_h.py)는 수집 분석에 남긴 실행본이다. 재개 전에는 활성 브리지 경로와 라우트 계약을 별도로 검증해야 한다.
