# #24 / #25 측정 원자료
파일 1,000개는 `gen.py`가 만든 합성 자료이며 실제 회사 자료가 아닙니다. 구현자 자체 측정이고 독립 QA가 아닙니다.

- `ui1000/{pre,post,final}`: 실제 화면에서 1,000개 폴더 등록. 각 3회와 파일을 열지 않은 1회(`noclick`). pre=AGCore 5eeb38f, post=f7645b6, final=ddc958e
- `micro.jsonl`: 프로세스 안에서 잰 값(모델 없음). base=5eeb38f, new=f7645b6
- `greeting_before.txt`, `greeting_after.txt`: PPT 저장 뒤 "안녕". B71·B72·B81·B82=f7645b6, B101~B105=ddc958e(B105는 취소된 PPT 뒤), B113=d6e0e84
- `content_search.txt`: 내용 검색. B91=ddc958e 이전, B106=ddc958e(둘 다 파일 200개에서 검색 중단), B111·B112=d6e0e84
- `manifest.json`: 합성 파일 목록과 해시. `restart25/`: 구성요소 재시작 뒤 실모델 호출
