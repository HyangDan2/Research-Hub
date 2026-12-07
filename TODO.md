# HDAI / HD2AI TODO

2026-12-08 · B0.1

## 지금 할 일
- [ ] AI Gateway 정상화: Passthrough, 모델 등록 체크박스, Chat / Embedding / Reranking 프로파일.
- [ ] DTA LAN 모델 연결 오류 교정.
- [ ] Gateway/DTA 검증 및 재동결, S01 잔여 UAT 종결.

## 다음 단계
- [ ] S02 — Attachment / Workspace 참조 통합 및 PDF 읽기 오류 교정.
- [ ] S03 — RAG / Embedding / Index 호환성 검증. 기존 엔진은 필요한 경우에만 개선.
- [ ] S04 — Skills / Rules / Hooks / MCP / Memory, LLM 재계획 및 과잉 실행 개선, Approval / Resume 검증.
- [ ] S05 — Tool Namespace 정상화 (`builtin.workspace_list_files` → `workspace.list_files`; API 전달명 `workspace_list_files`), AGTools 기능 편입. 기존 Tool Discovery 유지.
- [ ] S06 — Artifact 전달 및 편집·재입력 방식 검토 (설계 미확정).
- [ ] Gateway 정상화 후 Intelligence Benchmark 재검증.

## 원칙
- 기존 Embedding Engine, Cache, Batch, Index는 이번 Gateway 작업에서 변경하지 않음.
- Stage 단위 PO 승인 및 동결. 승인 전 S02 착수·main 병합·Production 배포 금지.
- 완료 여부는 실제 검증 후 갱신.
