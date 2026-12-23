# #24 / #25 측정 원자료
파일 1,000개는 `gen.py`가 만든 합성 자료이며 실제 회사 자료가 아닙니다. 구현자 자체 측정이고 독립 QA가 아닙니다.

- `ui1000/{pre,post,final}`: 실제 화면에서 1,000개 폴더 등록. 각 3회와 파일을 열지 않은 1회(`noclick`). pre=AGCore 5eeb38f, post=f7645b6, final=ddc958e
- `micro.jsonl`: 프로세스 안에서 잰 값(모델 없음). base=5eeb38f, new=f7645b6
- `greeting_before.txt`, `greeting_after.txt`: PPT 저장 뒤 "안녕". B71·B72·B81·B82=f7645b6, B101~B105=ddc958e(B105는 취소된 PPT 뒤), B113=d6e0e84
- `content_search.txt`: 내용 검색. B91=ddc958e 이전, B106=ddc958e(둘 다 파일 200개에서 검색 중단), B111·B112=d6e0e84
- `manifest.json`: 합성 파일 목록과 해시. `restart25/`: 구성요소 재시작 뒤 실모델 호출

## jit5x2 — 추가 오더(범위를 골라 읽기 + 실모델 5×2)
- `A_final_16eb098.json`: 새 대화 5회, PPT 생성·저장 뒤 같은 대화에서 "안녕"
- `B_final_16eb098.json`: 1,000개 새 등록 5회, 업무 질문(cold)과 이어진 질문(warm)
- `B_attempt1_e47f951.json`: 고치기 전 후보의 5회. 2회차(없다고 단정)와 1회차(셀 한 행 어긋남)는 실패
- `pilots.json`: 드라이버를 맞추며 돌린 시험 실행. 집계에 넣지 않음
- `rollback_s06.json`, `rollback_reindex.txt`: 상태 복사본을 S06 앱으로 연 결과
- `tests/`: 실패한 시험 이름. `uat_b.py`, `rollback.py`, `writes.py`: 사용한 스크립트
- `exact.json`, `exact.py`: 여섯 pin이 모두 일치하는 앱의 시작·등록·재시작과 전체 색인 준비 비용(키·모델 없음)
