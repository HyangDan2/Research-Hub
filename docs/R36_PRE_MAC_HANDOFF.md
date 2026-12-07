# WO-R36-PRE — Mac 환경 이관 핸드오프 지시서 (FREEZE & HANDOFF)

- **작성 시각:** 2026-12-07 (KST)
- **이관 방향:** Windows Host (`A:\HD2Lab\Server-HQ`) → **macOS Host**
- **현재 상태:** **WO-R36-PRE STEP 1 Final Closure 완료 (Gate 1 PASS, STOP 상태)** / **STEP 2 변경 계획 제출 완료 (PO 승인 후 착수 대기)**
- **작업 동결 확인:** 6개 전체 Repository `behind=0 / ahead=0` 원격 동기화 완료 (미푸시 코드 0줄).

---

## 1. 동결된 6-Repo Baseline & Checkout 명령 (Mac 복원용)

| Repository | Branch | Frozen HEAD SHA | 원격 동기화 | 역할 / 동결 정책 |
|---|---|---|---|---|
| **AGPilot0005** (AGCore) | `feat/r36-pre` | `3884c11ac3cf83fd4fe3b18fa4b7991ef58569fa` | `0 / 0` (clean) | **Step 1 완료 / Step 2 변경 대상** |
| **AGPilot0006** (AGTools) | `feat/r35-fix002` | `231197a68af95393a392720f406b64135db8bbc4` | `0 / 0` (clean) | **Step 2에서 `feat/r36-pre` 분기 대상** |
| **AGPilot0010** (AI Gateway) | `recovery/r34-desktop` | `3b9465972a4d9bf365c2f5567c19de842ac5624e` | `0 / 0` | **FROZEN (구조 변경 금지)** |
| **CDXPilot0007** (DTA) | `refactor/dta-model-runtime` | `bbc97e86134946da68399d767daba7b3609fd879` | `0 / 0` (clean) | **FROZEN (구조 변경 금지)** |
| **AGPilot0011** (HD2AI) | `recovery/r34-desktop` | `e5f8c924a1ddb82e15e1440b86f4b3ead4e1ada7` | `0 / 0` (clean) | Step 2 범위 외 (필요 시 별도 승인) |
| **Research-Hub** | `feat/r36-pre` | *(본 핸드오프 커밋)* | `0 / 0` (clean) | 보고서 및 핸드오프 기록 |

### Mac 최초 동기화 스크립트 (bash/zsh)
```bash
# 각 레포지토리에서 실행하여 정확한 동결 SHA 일치 확인
git -C AGPilot0005  fetch origin && git -C AGPilot0005  checkout feat/r36-pre              && git -C AGPilot0005  reset --hard 3884c11ac3cf83fd4fe3b18fa4b7991ef58569fa
git -C AGPilot0006  fetch origin && git -C AGPilot0006  checkout feat/r35-fix002           && git -C AGPilot0006  reset --hard 231197a68af95393a392720f406b64135db8bbc4
git -C AGPilot0010  fetch origin && git -C AGPilot0010  checkout recovery/r34-desktop      && git -C AGPilot0010  reset --hard 3b9465972a4d9bf365c2f5567c19de842ac5624e
git -C CDXPilot0007 fetch origin && git -C CDXPilot0007 checkout refactor/dta-model-runtime && git -C CDXPilot0007 reset --hard bbc97e86134946da68399d767daba7b3609fd879
git -C AGPilot0011  fetch origin && git -C AGPilot0011  checkout recovery/r34-desktop      && git -C AGPilot0011  reset --hard e5f8c924a1ddb82e15e1440b86f4b3ead4e1ada7
git -C Research-Hub fetch origin && git -C Research-Hub checkout feat/r36-pre              && git -C Research-Hub pull --ff-only origin feat/r36-pre
```

---

## 2. 완료된 작업 요약 (절대 되돌리거나 재구현하지 말 것)

- **WO-R35-FIX002-A.2 / B.1:** Phase A Qualified + Real-Stack Functional E2E Before Baseline 확보 (`Research-Hub/docs/R35_FIX002_QUALIFICATION_REPORT.md`: Server 3/10, Local 3/10, Parity 10/10).
- **WO-R36-PRE STEP 1 Final Closure (`3884c11`):**
  - `POST /api/v1/agent/runs` 단일 진입점 + Autonomous Harness (`build_harness_system_prompt()` + `OmniToolRuntime(exclusive_definitions=True)`).
  - 독립 Workflow / Workflow Library / Document Analysis 실행 경로 7종 `410 Gone` 차단(물리 삭제는 Step 3 보류).
  - `ToolDispatcher` Legacy 직접 실행 영구 차단(`legacy_execution_disabled`).
  - Native Capability Contract (`allowed_services`, `requires_workspace_context`, `context_inputs`, `evidence`), Approval Policy Parity & Target-Scoped Native Bridge, Result Integrity (`extract_tool_failure` → Ledger/Trace Failed), Harness Fail-Closed (`503 / harness_initialization_failed`, `0` fallback) 교정 완료.
  - **검증 완료:** Pytest **34/34 PASS** (`22` 기존 + `8` Closure Negative + `4` Final Hotfix), Live Stack Smoke **7/7 PASS** (Server & Local), Intelligence Regression **16/16 PASS** (Server & Local, `POST /api/v1/agent/runs`).
  - 상세 보고서: `Research-Hub/docs/R36_PRE_STEP1_GATE1_REPORT.md`

---

## 3. Mac 환경 로컬 부트스트랩 체크리스트

> **중요:** Windows 호스트의 `.state/desktop/`(in-memory BYOK NVIDIA API 키, 동적 토큰 등)은 Git에 포함되지 않습니다. Mac에서 아래 항목을 새로 구성하세요.

1. **Python / Node 환경:** Python 3.12 가상환경(`.venv`)에 각 레포 의존성 설치.
2. **LLM & Embedding 연결 (DTA `CDXPilot0007`):**
   - `python -m provider_adapter.testbench serve --workspace <MAC_WORKSPACE_ROOT>` 기동 (`http://127.0.0.1:8767`).
   - DTA 웹 UI (`http://127.0.0.1:8767`)에서 **NVIDIA Chat 모델 (`nvidia/nemotron-3.5-super-vl-120b-a12b`)** BYOK API 키 등록.
   - 로컬 **Ollama** (`ollama serve`, `127.0.0.1:11434`)에 `ollama pull qwen3-embedding:0.6b` 설치 후 DTA Embedding 프로바이더로 연결 (1024-dim 검증).
3. **(선택 — GAP-05 병렬 인프라 태스크):** Mac에서 `B-07`(Preview/PDF/Vision)까지 해소하려면 `brew install --cask libreoffice` (`soffice`) 및 `brew install poppler` (`pdftoppm`) 설치 가능.
4. **기초 회귀 확인 (Mac 도착 직후 1회 실행):**
   ```bash
   PYTHONPATH="$PWD/AGPilot0005" .venv/bin/pytest -q \
     AGPilot0005/tests/test_r36_pre_step1_final_hotfix.py \
     AGPilot0005/tests/test_r36_pre_step1_closure_negative.py \
     AGPilot0005/tests/test_r36_pre_step1_gate1.py \
     AGPilot0005/tests/test_r35_fix002_a2_http_gate.py \
     AGPilot0005/tests/test_r35_fix002_phase_a_gate.py
   # 기대 결과: 34 passed
   ```

---

## 4. Mac에서 이어서 수행할 작업 (WO-R36-PRE STEP 2)

> **착수 전제:** STEP 2 변경 계획에 대한 PO 승인 확인 후 착수.

1. **브랜치 준비:** `AGPilot0006`에서 `feat/r35-fix002` (`231197a`) 기준으로 `feat/r36-pre` 브랜치 분기. (`AGPilot0005`는 기존 `feat/r36-pre` `3884c11` 위에서 계속 진행.)
2. **STEP 2 핵심 범위 (`CT-01` ~ `CT-04` Contract Alignment — B.1 4대 Gap 해소):**
   - **GAP-01 (`CT-01` / `CT-03`):** `AGPilot0006` (`tool_manifest.py`, `r3_office.py`, `r3_capabilities.py`) 단일 Manifest 계약 정합화 + `AGPilot0005` (`dynamic_discovery.py`, `omni_tools.py`) Scope 헤더 전파, Workspace 파일 ↔ Office Capability 입출력 연계 (`B-02` XLSX, `B-03` DOCX, `B-04` PPTX 해소).
   - **GAP-02 (`CT-02`):** Native Workspace 쓰기(`builtin.workspace_create_file` 등) 및 AGTools Office 생성 결과를 `OmniToolRuntime.written_artifacts` 표준 계약(`path`, `file_id`, `bytes`, `sha256`, `run_id`)으로 정규화 (`B-06` 해소).
   - **GAP-03 (`CT-03`):** `builtin.workspace_delete_file` 등 승인 필요 Native 도구가 `POST /api/v1/agent/runs`에서 `awaiting_approval`로 일시정지 후 `/approve`로 정상 재개되도록 연결 (`B-10` 해소).
   - **GAP-04 (`CT-04`):** `delivery_gate.py` 자연어 Delivery Contract 검증 정합화 (`B-04`, `B-05`, `CT-E04` 해소).
   - **잔여 독립 LLM 경로 정리 (FIX-03 Step 2 이관분):** Canvas Dev Generation (`app/canvas/editing.py`, `app/canvas/events.py`) 공통 경로 이관 또는 Product Run 우회 불가 격리.
3. **Gate 2 검증 기준 (실제 Product HTTP API 기준, Server & Local Parity):**
   - Real-Stack Functional E2E (`B-01`~`B-10`, `B-07` 제외 9건): Server **9/9 PASS**, Local **9/9 PASS**
   - `CT-E01` / `CT-E04` / `§8 SSE`: **3/3 PASS**
   - Live Stack Smoke **7/7 PASS** + Intelligence Regression **16/16 PASS** (Server / Local)
   - Pytest 기존 **34/34 PASS** + Step 2 신규 Contract/Approval/Artifact 테스트 전수 **PASS**
4. **STEP 3 (`Legacy Elimination` — Step 2 Gate 통과 및 PO 승인 후):**
   - `410 Gone`으로 차단된 Legacy Workflow / Document Analysis 실행 코드 물리 삭제.
   - **단, Section 2 PO 결정에 따라 아래 Intelligence 알고리즘 및 테스트는 Step 3 물리 삭제에서 반드시 보호:**
     - `app/workflow/planner.py`, `app/workflow/dag.py` + 관련 기존 테스트 (Backlog)
     - `app/document_analysis/planner.py`, `app/document_analysis/service.py` + 관련 기존 테스트 (Backlog)

---

## 5. 절대 불변 제약 (Architecture & Governance Invariants)

- **Sole Architecture:** Sole Runtime / Sole Autonomous Harness / Sole Execution Authority / Sole Manifest per Provider / Omni Interface / Omni Contract / Sole Delivery Gate.
- **금지 사항:** 신규 Runtime/Framework/Planner/Bridge/Middleware 개발 금지, 기능별 Hard-coded Routing 금지, 기존 테스트 삭제/완화 금지, `run_autonomous()` 직접 호출을 Product Qualification으로 대체 금지.
- **거버넌스:** `Main Merge: HOLD`, `Production Deployment: HOLD` (전 단계 Gate 통과 및 PO 최종 승인 전 유지).
