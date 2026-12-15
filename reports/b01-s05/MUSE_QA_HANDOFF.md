# Muse Independent QA Handoff — `b01-s05-native-uat-hf02-qa5`

- **Work Order**: `WO-B01-S05-UAT-HF02-CLOSE-04 — REV.00` (Residual Risk Audit & Conditional Correction)
- **Target Candidate**: `b01-s05-native-uat-hf02-qa5` (Prerelease on `HyangDan2/AGPilot0017`, target `482df4211dbd…`)
- **Audit Mode**: **Single Diff-focused Independent QA** (QA4 → QA5 diff만; 과거 전체 QA 재실행 불요). Claude 결과는 자기 감사이며 독립 QA를 대체하지 않음.

## 1. Exact Diff Scope (QA4 → QA5)

| Repo | QA4 | QA5 | Focus |
|---|---|---|---|
| `AGPilot0005` AGCore | `a9a3216f5368d10124a0252f9bcf9381f469c97e` | `e2e011cb7fd7e0955b5f59be9146802ba27a1ef4` | `app/` 9 files +290/−29, 테스트 1 file (13) |
| `AGPilot0011` Frontend | `5ab538048ba6232f685a488d295db548572f9666` | 동일 | 변경 없음 |
| `AGPilot0017` Desktop | `b7f57727ba5ad0634845c5def5371f4c9daa20f3` | `482df4211dbd14fdbdaac6ef518bcb900fc11dfa` | Pin만; `src-tauri` diff 0 |

Diff 명령: `git diff a9a3216..e2e011c` (AGCore), `git diff b7f5772..482df42` (Desktop).

## 2. Recommended Diff-Audit Checks

1. **F01** `tool_evidence.py::_guard_progress` — 보유 판정이 `evidence_prompt.restore_calls_in_prompt`(graph가 최종 Prompt에서 기록) 기준인지; 커버 범위 판정; `stalled > MAX_SAME_RANGE_RESTORES`에서만 `evidence_restore_no_progress`. `delivery_gate.py::_restore_stall_recovered`가 실제 진전(Prompt 보유 또는 같은 Reference의 이후 성공) 없이 완료를 인정하지 않는지 — `test_f01_bounded_restore_without_any_progress_still_fails_the_run`.
2. **F02** `omni_tools.py::_catalog_enabled(for_authority=True)` — 권한 집합에만 `catalog.discover` 추가, 노출·실행은 Discovery 활성 시만. `graph.py` 최종 요청 검사 — Tool을 제거하지 않는지, 재압축이 System·현재 사용자 메시지를 보존하는지, 불가 시 미전송 + 정확한 진단. 예산 증액·가상 한도 없음.
3. **F03** `runner.py` — `content_checksum`이 서버에서 Card 생성 시 계산되는지(모델 인자 아님), Card가 모든 파일 표시. `project.set_item_enabled`의 Lock 내 재검사, `managed_authoring.py`의 Binding 누락 Fail-closed와 Learning Candidate 우선 거부. `_managed_state`가 관리 Authoring 함수에만 적용되는지(일반 Workspace Read Pin 불변). `omni_tools.py` `not_applied` 분기가 Builtin에만 적용되는지. 모델이 넘기는 `configuration_checksum`은 사전 검사용일 뿐 승인 Binding을 대체하지 않음.
4. **Package**: 5개 아카이브 SHA = `CHECKSUMS.sha256`; `component-pins.json` SHA-256 `d2649adc77d04b23082c76263d5bf7d66a2bbcdb1056425a9cef623947fb258b` (SSoT = Release = Server tar 내부); Win `HDAI.exe` = QA3 `9a9ed274…a693`; `external_provider_calls = 0`.

## 3. Evidence

- D-03 Rev.05 §1~§5 (판정·근본 원인·Before/After), `verification-metrics.json`, `RELEASE_MANIFEST.json`, `CHECKSUMS.sha256`, `component-pins.json` — Research-Hub `reports/b01-s05/`.
- CLOSE-04 테스트: QA4 코드에서 12 FAIL / 1 PASS → QA5 13/13 PASS (JUnit `324fb677…be94`). 전체 회귀: 141 기준 ids 대비 신규 실패 0.

## 4. Known Limits

- 미검증: Windows GUI, Live Provider (PO UAT). Fixture PASS ≠ 실기 PASS.
- Deferred: F04, F05, OS Event Watcher, Scan Cursor Resume.

---

## 이전 Handoff (`qa4`)

## Muse Independent QA Handoff — `b01-s05-native-uat-hf02-qa4`

- **Work Order**: `WO-B01-S05-UAT-HF02-CLOSE-03 — REV.01 FINAL`
- **Target Candidate**: `b01-s05-native-uat-hf02-qa4` (Prerelease on `HyangDan2/AGPilot0017`, target `b7f57727ba5a…`)
- **Audit Mode**: **Single Diff-focused Independent QA** (QA3 → QA4 diff, package integrity; 과거 전체 QA 재실행 불요)
- **Requested Disposition Rule**: WO §9.1 — 조건 6개 충족 시 `QA CONDITIONAL PASS (PO UAT READY)`. 조건부 PASS ≠ 제품 승인·Main Merge·Production.

## 1. Exact Diff Scope (QA3 → QA4)

| Repo | QA3 Diff Baseline | Working HEAD at Takeover | QA4 Final | Focus |
|---|---|---|---|---|
| `AGPilot0005` AGCore | `6a5369a0dc1b83c89c8227448253ac1d7c583bdb` | `1fdcae1649e69505c13ee7efe3438f4c4ea7ef65` (정책 커밋 `b5e3616`, `1fdcae1` 보존) | `a9a3216f5368d10124a0252f9bcf9381f469c97e` | `app/` 23 files +1,158/−225 |
| `AGPilot0011` Frontend | `8497c21c3863d2b1a46df56d7d272038c1292488` | 동일 | `5ab538048ba6232f685a488d295db548572f9666` | 11 files +280/−25 |
| `AGPilot0017` Desktop | `b75508d204fe3e5a74e52330b1632c3cfcaac773` | 동일 | `b7f57727ba5ad0634845c5def5371f4c9daa20f3` | Pin만 (`scripts/assemble_b01.sh`, `release-manifest.json`); `src-tauri` diff 0 |

Diff 명령: `git diff 6a5369a0..a9a3216 -- app tests` (AGCore, 정책 문서 커밋 2개는 `1fdcae1`까지 포함됨), `git diff 8497c21..5ab5380` (FE), `git diff b75508d..b7f5772` (Desktop).

## 2. Recommended Diff-Audit Checks

1. **FIX-07** `app/schemas/events.py` SSE `id:` = JSON `event_id`; `event_bus.py::resume_pause()` Pause Marker 해제. FE `agentClient.ts`: 응답 유실 시 결정 재전송 없이 Run 상태 조회; 복원 Card Binding이 실시간 Card와 동일. Approval 검증(ID·Tool·Args Hash·Target·Revision·Scope·Expiry) 약화 없음 확인. 테스트: `test_fix07_*` 4건, FE `agcore-sse-contract` harness.
2. **FIX-08** `tool_evidence.py::project(fits=…)` 압박 기반 Offload; `graph.py` Restore 안내 축소; `no_progress` 상한(>3); Non-workspace Attachment가 Workspace 권한을 얻지 않음. 테스트: `test_fix08_*` 5건.
3. **FIX-09** Direct Exposure 기본값, `plan_exposure()`가 모델 호출 **이전** 결정·기록(숨은 Fallback 없음), Provider 한도 미확인 시 가상 한도 없음, 8,000 고정 상한 제거가 명시 제한을 무시하지 않음, 추정 Usage는 `usage_estimated_*`. 테스트: `test_fix09_*` 4건.
4. **FIX-10** `project.item_activate`: `approval_required`·write·Workspace-bound·Human Principal·Content Hash Binding·Learning Candidate 제외, 기존 `ApprovalAuthority`/Ledger 재사용(별도 엔진 없음). Preflight가 승인·Ledger Claim **이전**에 Read-only로 실행되며 무효 초안이 효과를 내지 않음. Delivery Gate `_preflight_refused` 회복 판정이 실제 성공 없이 완료를 선언하지 않는지. Policy Migration v3가 기존 사용자 정책을 보존하는지. 테스트: `test_fix10_*` 6건, FE `close03-authoring-isolation`.
5. **FIX-11** `sync.py` Lock 분리(Scan/Hash 무Lock, 50행 Batch Commit에서 Epoch·Lifecycle 재확인), Revision 일치 시에만 사전 Hash 적용, 삭제 3조건, `manager.py` Close/Disconnect 취소, 재시작 Reconciliation, `folder.stat_relative` 게이트(Symlink·Exclude·`.gitignore`), `rootfs.py` Single-flight(취소 shield), `tools.py` `index_coverage`. 테스트: `_fix11.py` 10건 + `test_fix11_chat_and_direct_read_while_admission_scan_runs`.
6. **Package**: 5개 아카이브 SHA = `CHECKSUMS.sha256`; Desktop ZIP의 `app/assembly-provenance.json` Component SHA = `component-pins.json`; Server tar 내부 `component-pins.json` = SSoT = Release (SHA-256 `639d2eae…efe6`); Win `HDAI.exe` = QA3 `9a9ed274…a693`; `external_provider_calls = 0`.

## 3. Evidence Locations

- D-01 / D-02 / D-03 (Rev.04), `verification-metrics.json`, `RELEASE_MANIFEST.json`, `CHECKSUMS.sha256`, `component-pins.json` — Research-Hub `reports/b01-s05/`.
- 회귀 기준: QA3 사전 실패 141 ids 대비 신규 실패 0 (AGCore 76F/1061P/176S/63E).

## 4. Known Limits (Muse 판정 시 참고)

- 미검증 필수 실기: Windows GUI, Live Provider — 환경 제약, PO UAT Checklist로 이관.
- Deferrable(미착수, PO 서면 승인 필요): OS Event Watcher, Scan Cursor Resume, Throughput 최적화. Warm/Incremental Resync는 QA3보다 느림(Background, 비차단) — D-03 §4.
- 10,000 파일 전체 재귀 Listing은 Scan 중 p95 3.0 s (UI는 폴더 단위 Listing 사용).

---

## 이전 Handoff (`qa3`)

## Muse Independent QA Handoff — `b01-s05-native-uat-hf02-qa3`

- **Work Order**: `WO-B01-S05-UAT-HF02-CLOSE-02 — REV.01 FINAL` + `FIX-06`
- **Target Candidate**: `b01-s05-native-uat-hf02-qa3`
- **Audit Mode**: **Single Diff-Focused Independent QA** (audit QA2 -> QA3 diffs & binary provenance; do not re-run full historical QA)

### 1. Exact Diff Scope (QA2 -> QA3)

| Repo | QA2 SHA | QA3 Target SHA | Focus |
|---|---|---|---|
| `AGPilot0005` (AGCore) | `2c31ef460f9451be7857f5cef1edd9c98f88b9f1` | `6a5369a0dc1b83c89c8227448253ac1d7c583bdb` | FIX-03 (`langgraph_r1.py`, `graph.py`), FIX-04 (`registry.py` `context_inputs`), FIX-05 (`omni.py`, `runner.py`, `tools.py`, `api/agent.py`, `schemas/agent.py`), FIX-06 (`validator.py` `RECOVER_TOOL_ARGS`, `ag_policy.py` arg-aware signature, `constraints.py` `max_fallback_depth=3`, `runner.py` Adaptive product budget) |
| `AGPilot0011` (Frontend) | `5f4baf5ff20363b1beb62c50b48697bdff139892` | `8497c21c3863d2b1a46df56d7d272038c1292488` | FIX-05 (`agentClient.ts`, `AgentRunPanel.tsx` structured preview, `App.tsx` Composer-pinned Approval Card + `getAgentRun` refresh restore) |
| `AGPilot0017` (Desktop) | `00cb0825f0644e283e5793dea9723b0920858b83` | `b75508d204fe3e5a74e52330b1632c3cfcaac773` (Windows EXE built at `77fbf824...`) | FIX-01 (`src-tauri/build.rs` `AppManifest`, `capabilities/default.json` 10 `allow-hdai-*`, `test_uct07` drift guard) |

### 2. Recommended Muse Diff-Audit Checks

1. Verify `HDAI-B0.1-win-x64.zip` embeds `HDAI.exe` (`9a9ed274...`, Run `49527088149`) with `allow-hdai-*` permissions restricted to `windows: ["main"]` and loopback origins only.
2. Verify `side_effects_require_approval=True` in both `omni.py` and `runner.py`, no approval bypass flag added to product code, and `test_b01_s04_control.py` update matches §9 Intentional Policy Change.
3. Verify `project.*` managed authoring tools bind `workspace_id` via `context_inputs=("workspace_id",)` and enforce `draft=True, active=False`.
4. Verify FIX-06 `RECOVER_TOOL_ARGS` stays strictly bounded (`max_fallback_depth=3`, `RETRY_LOOP_PREVENTED` on identical repeat) while keeping `AUTH_FAILURE`, `PERMISSION_VIOLATION`, `SAFETY_POLICY_VIOLATION`, and exhausted hard budgets fail-closed.
5. Verify byte-identical `component-pins.json` (`8dcb46a4...`) across SSoT, Release, and all 5 archives, with `external_provider_calls = 0`.
