# AGCore 전체 수집 가능 테스트: 기존 실패와 신규 실패 분리

- 명령: `python -m pytest -q -p no:cacheprovider --continue-on-collection-errors --ignore=tests/uat_live -rfE`. 같은 로컬 venv에서 실행했다. 네트워크와 모델 호출은 없다.
- 기준선 `e2cc8ad`(R36-PRE 최종, S01 직전 커밋): `51 failed, 632 passed, 167 skipped, 63 errors`
- S01 head `71b737a`(운영 Beta 배포본과 해시 동일): `53 failed, 651 passed, 167 skipped, 63 errors`
- 실패 ID 집합 비교: 기준선 114건, S01 head 116건, 공통 114건, **신규 2건**, 해소 0건
- 기준선은 형제 저장소 상대경로가 같도록 `AGPilot0005`과 같은 위치에 임시 worktree를 만들어 실행했고, 실행 후 삭제했다.

## 1. 신규 실패: S01에서 발생한 2건

- `FAILED tests/test_r2_workspace_am01_folder.py::test_source_deletion_requires_operator_opt_in`
- `FAILED tests/test_r2_workspace_storage.py::test_workspace_crud_and_restart_persistence`

원인 분석은 `CP1_AUDIT_CORRECTION.md` §5를 따른다.

## 2. 기존 실패: 기준선과 동일, 수정 금지

분류는 각 실패의 첫 `E` 줄을 기준으로 했다. 개별 원인은 분석하지 않았다.

| 분류 | 의미 | 건수 |
| --- | --- | --- |
| A | R36 legacy 물리 제거(`c34206e` 등)로 사라진 모듈이나 이름을 import(수집 또는 fixture 단계) | 71 |
| B | 제거된 엔드포인트·속성·필드를 호출(404/405/AttributeError) | 17 |
| C | 실행 환경 의존(macOS sandbox-exec) | 1 |
| D | 그 밖의 기대값 불일치. 개별 원인은 분석하지 않았다 | 25 |
| 합계 | | 114 |

| 테스트 | 분류 | 첫 오류 |
| --- | --- | --- |
| `ERROR tests/test_answer_composition.py` | A | No module named 'app.runtime.document_analysis' |
| `ERROR tests/test_beta_baseline.py` | A | No module named 'app.runtime.document_analysis' |
| `ERROR tests/test_document_adapter.py` | A | cannot import name 'CompositeDocumentAdapter' from 'app.adapters.document' |
| `ERROR tests/test_document_analysis.py` | A | cannot import name 'document_analysis' from 'app.runtime' |
| `ERROR tests/test_document_analysis_events.py` | A | No module named 'app.api.document_analysis' |
| `ERROR tests/test_pdf_final_synthesis_workorder.py` | A | No module named 'app.runtime.tasks.orchestrator' |
| `ERROR tests/test_r1_1_stage_cd.py` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r1_2_final_addendum.py` | A | No module named 'app.runtime.document_analysis' |
| `ERROR tests/test_r1_2_final_cp1.py` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r1_2_final_cp2.py` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r1_2_rc_final_closure.py` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r1_2_rc_hotfix_cp1.py` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r1_2_release_gate_closure.py` | A | No module named 'app.runtime.tasks.bootstrap' |
| `ERROR tests/test_r1_2_stage_b.py` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r1_3_runtime_parity.py` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r21_r3_office_bridge.py` | A | No module named 'app.knowledge.r3_bridge' |
| `ERROR tests/test_r21_unified_references.py::test_contract_is_exported_for_runtime_and_r3_reuse` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r21_unified_references.py::test_enrichment_is_bounded_and_targets_missing_references_only` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r21_unified_references.py::test_evidence_tracker_only_credits_real_content` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r21_unified_references.py::test_explicit_workspace_file_selection_is_honoured` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r21_unified_references.py::test_resolution_separates_available_from_requested` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r21_unified_references.py::test_simple_chat_does_not_search_or_extra_call` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r21_unified_references.py::test_unreadable_reference_ends_partial_with_reasons` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r21_unified_references.py::test_unresolved_references_carry_reasons` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r21_unified_references.py::test_workspace_and_attachment_pdfs_are_cited_in_one_answer` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r21_unified_references.py::test_workspace_evidence_needs_the_named_file_not_any_hit` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r2_canvas_ai.py` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r2_canvas_omni_c18.py` | A | No module named 'app.canvas.omni' |
| `ERROR tests/test_r2_integration_cp05.py::test_blocked_artifact_verification_is_partial_and_does_not_write` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r2_integration_cp05.py::test_cp05_01_feature_flags_off_normal_chat_and_am06` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r2_integration_cp05.py::test_cp05_02_03_workspace_context_explore_and_read` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r2_integration_cp05.py::test_cp05_04_workspace_rag_retrieve_via_langgraph` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r2_integration_cp05.py::test_cp05_05_workspace_create_and_patch_via_langgraph` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r2_integration_cp05.py::test_cp05_06_chat_to_canvas_sse_artifact_event` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r2_integration_cp05.py::test_cp05_07_08_workspace_canvas_roundtrip_and_external_hash_conflict` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r2_integration_cp05.py::test_cp05_09_security_isolation_symlink_and_readonly_policy` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r2_integration_cp05.py::test_cp05_10_local_browser_client_read_write_fail_explicitly` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r2_integration_cp05.py::test_hotfix07_managed_binding_persists_and_never_switches_workspace` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r2_integration_cp05.py::test_hotfix07_omni_tools_get_bound_scope_without_model_ids` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r2_integration_cp05.py::test_r2_beta_hotfix_02_conversation_id_propagates_to_canvas_artifact` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r2_integration_cp05.py::test_r2_beta_hotfix_03_canvas_runtime_edit_adapter_gateway_propose_diff_apply` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r2_integration_cp05.py::test_r2_beta_hotfix_04_edit_output_sanitization_and_capabilities_verified` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r2_integration_cp05.py::test_r2_int_fix_02_beta_only_service_isolation` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r2_integration_cp05.py::test_r2_int_fix_03_mock_and_preview_blocked_in_production` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r2_integration_cp05.py::test_r2_int_fix_03_server_side_approval_blocks_llm_confirm_and_allows_user_approval` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r2_integration_cp05.py::test_session_attachment_workspace_and_parser_scope` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r2_workspace_am02_agent.py` | A | cannot import name 'agent' from 'app.workspace' |
| `ERROR tests/test_r33_api.py` | A | cannot import name 'WorkflowService' from 'app.api.workflow' |
| `ERROR tests/test_r34_content_first.py` | A | cannot import name 'content_first' from 'app.runtime' |
| `ERROR tests/test_r35_fix002_phase_a_gate.py` | A | cannot import name 'office_adapter' from 'app.workflow' |
| `ERROR tests/test_r3_engines.py` | A | cannot import name 'MockOfficeAdapter' from 'app.workflow' |
| `ERROR tests/test_r3_fix01_hardening.py` | A | cannot import name 'WorkflowService' from 'app.api.workflow' |
| `ERROR tests/test_r3_fix02_closure.py` | A | cannot import name 'WorkflowService' from 'app.api.workflow' |
| `ERROR tests/test_r3_fix03_hardening.py` | A | cannot import name 'WorkflowRunRequest' from 'app.workflow' |
| `ERROR tests/test_r3_fix04_gate.py` | A | No module named 'app.tools.registry' |
| `ERROR tests/test_r3_fix05_closure.py` | A | cannot import name 'WorkflowRunRequest' from 'app.workflow' |
| `ERROR tests/test_r3_int01_office_integration.py` | A | No module named 'app.knowledge.r3_bridge' |
| `ERROR tests/test_r3_workflow_acceptance.py` | A | cannot import name 'WorkflowService' from 'app.api.workflow' |
| `ERROR tests/test_r3_wp01_residual_closure.py` | A | No module named 'app.workflow.office_adapter' |
| `ERROR tests/test_task_orchestrator.py` | A | No module named 'app.runtime.document_analysis' |
| `ERROR tests/test_token_contract_sync.py` | A | No module named 'app.runtime.document_analysis' |
| `ERROR tests/test_tools.py` | A | No module named 'app.tools.builtin.document' |
| `ERROR tests/test_wo_int03_fix02_analysis_snapshot.py` | A | No module named 'app.runtime.document_analysis' |
| `FAILED tests/test_demo_api.py::test_demo_run_agent_flow` | B | assert 404 == 200 |
| `FAILED tests/test_demo_api.py::test_demo_run_chat_mode` | B | assert 404 == 200 |
| `FAILED tests/test_demo_api.py::test_demo_run_invalid_api_key_error` | B | assert 404 == 200 |
| `FAILED tests/test_demo_api.py::test_demo_tools_api` | D | AssertionError: assert 'document.get_outline' in ['artifact.verify', 'builtin.workspace_create_ |
| `FAILED tests/test_document_references.py::test_first_document_step_requires_outline_tool` | D | AssertionError: assert 'auto' == 'required' |
| `FAILED tests/test_document_references.py::test_public_grounded_answer_retries_once_when_local_model_is_empty` | D | AssertionError: assert 1 == 2 |
| `FAILED tests/test_document_references.py::test_public_route_reads_verified_document_before_local_model` | D | IndexError: list index out of range |
| `FAILED tests/test_document_references.py::test_public_search_hit_is_read_before_answer_and_uses_current_question` | D | IndexError: list index out of range |
| `FAILED tests/test_r1_2_stage_a.py::test_fix_201_complete_auth_and_role_escalation_block` | B | assert 404 == 401 |
| `FAILED tests/test_r2_canvas_correction.py::test_cfix02_revoked_workspace_blocks_every_read_and_write_path` | B | AssertionError: {"detail":"Method Not Allowed"} |
| `FAILED tests/test_r2_canvas_correction.py::test_cfix03_concurrent_apply_creates_exactly_one_revision` | B | AssertionError: {"detail":"Method Not Allowed"} |
| `FAILED tests/test_r2_canvas_correction.py::test_cfix03_failed_write_leaves_proposal_and_revisions_consistent` | B | AssertionError: {"detail":"Method Not Allowed"} |
| `FAILED tests/test_r2_canvas_correction.py::test_cfix03_rejected_apply_is_an_explicit_conflict` | B | AssertionError: {"detail":"Method Not Allowed"} |
| `FAILED tests/test_r2_canvas_correction.py::test_cfix03_stale_apply_commits_stale_status_and_adds_no_revision` | B | AssertionError: {"detail":"Method Not Allowed"} |
| `FAILED tests/test_r2_canvas_correction.py::test_cfix05_dev_preview_is_a_separate_switch` | B | assert 405 == 503 |
| `FAILED tests/test_r2_canvas_correction.py::test_cfix05_disabled_engine_does_not_register_tools` | A | No module named 'app.tools.registry' |
| `FAILED tests/test_r2_canvas_correction.py::test_cfix05_disabled_feature_blocks_api_and_service` | D | AssertionError: /api/v1/canvas/tools/manifest |
| `FAILED tests/test_r2_canvas_correction.py::test_cfix06_apply_requires_an_explicit_user_approval` | B | AssertionError: {"detail":"Method Not Allowed"} |
| `FAILED tests/test_r2_canvas_correction.py::test_cfix06_tool_call_never_counts_as_approval` | A | No module named 'app.tools.registry' |
| `FAILED tests/test_r2_integration_cp05.py::test_blocked_artifact_verification_is_partial_and_does_not_write` | D | AssertionError: assert 'failed' == 'partial' |
| `FAILED tests/test_r2_integration_cp05.py::test_cp05_02_03_workspace_context_explore_and_read` | D | AssertionError: assert 'failed' == 'completed' |
| `FAILED tests/test_r2_integration_cp05.py::test_cp05_04_workspace_rag_retrieve_via_langgraph` | D | AssertionError: assert 'failed' == 'completed' |
| `FAILED tests/test_r2_integration_cp05.py::test_cp05_05_workspace_create_and_patch_via_langgraph` | D | AssertionError: assert 'failed' == 'completed' |
| `FAILED tests/test_r2_integration_cp05.py::test_cp05_06_chat_to_canvas_sse_artifact_event` | D | AssertionError: assert 'artifact.created' in ['run.started', 'step.started', 'model.started', ' |
| `FAILED tests/test_r2_integration_cp05.py::test_cp05_10_local_browser_client_read_write_fail_explicitly` | A | No module named 'app.tools.registry' |
| `FAILED tests/test_r2_integration_cp05.py::test_hotfix07_omni_tools_get_bound_scope_without_model_ids` | A | No module named 'app.tools.registry' |
| `FAILED tests/test_r2_integration_cp05.py::test_r2_beta_hotfix_02_conversation_id_propagates_to_canvas_artifact` | D | StopIteration |
| `FAILED tests/test_r2_integration_cp05.py::test_r2_beta_hotfix_03_canvas_runtime_edit_adapter_gateway_propose_diff_apply` | B | AssertionError: {"detail":"Method Not Allowed"} |
| `FAILED tests/test_r2_integration_cp05.py::test_r2_beta_hotfix_04_edit_output_sanitization_and_capabilities_verified` | D | AssertionError: assert 'disabled' == 'runtime' |
| `FAILED tests/test_r2_integration_cp05.py::test_r2_int_fix_02_beta_only_service_isolation` | D | AssertionError: assert 'artifact.created' in ['run.started', 'step.started', 'model.started', ' |
| `FAILED tests/test_r2_integration_cp05.py::test_r2_int_fix_03_mock_and_preview_blocked_in_production` | A | cannot import name 'preview_app' from 'app.workspace' |
| `FAILED tests/test_r2_integration_cp05.py::test_r2_int_fix_03_server_side_approval_blocks_llm_confirm_and_allows_user_approval` | D | IndexError: list index out of range |
| `FAILED tests/test_r2_integration_cp05.py::test_session_attachment_workspace_and_parser_scope` | B | AttributeError: <app.adapters.document.AGToolsHttpAdapter object at 0x…> has no attribute 'http |
| `FAILED tests/test_r2_phase1_stability.py::test_chat_mode_separates_workspace_and_document_runs` | B | AttributeError: module 'app.api.agent' has no attribute 'services' |
| `FAILED tests/test_r31_wo04_artifacts.py::test_agent_office_edit_verifies_candidate_before_publishing` | A | No module named 'app.tools.registry' |
| `FAILED tests/test_r32_sandbox_confinement.py::test_sandboxed_python_runs_but_cannot_read_protected_paths_or_connect` | C | macOS sandbox-exec 실행 환경 |
| `FAILED tests/test_r34_conversation_archive.py::test_run_endpoint_uses_archive_and_records_reply` | D | assert (200 == 409) |
| `FAILED tests/test_r34_po_continuation.py::test_projected_answer_uses_one_call_and_preserves_verified_workflows` | B | ValueError: "AgentState" object has no field "content_first" |
| `FAILED tests/test_wo_int03_console.py::test_console_passes_the_verified_caller_scope` | B | AttributeError: module 'app.api.demo' has no attribute 'runner' |
| `FAILED tests/test_wo_int_02_wp05_extensibility.py::TestWp05Hooks::test_a_failing_security_hook_blocks_the_workflow` | A | cannot import name 'WorkflowService' from 'app.api.workflow' |
| `FAILED tests/test_wo_int_02_wp05_extensibility.py::TestWp05Hooks::test_hook_dispatch_is_visible_in_the_runtime_trajectory` | A | cannot import name 'WorkflowService' from 'app.api.workflow' |
| `FAILED tests/test_wo_int_02_wp05_extensibility.py::TestWp05McpAccessIsolation::test_server_is_invisible_and_unusable_across_owners` | D | TypeError: UnifiedToolRegistry.__init__() got an unexpected keyword argument 'bridge_legacy' |
| `FAILED tests/test_wo_int_02_wp05_extensibility.py::TestWp05McpAccessIsolation::test_shared_server_is_visible_to_every_tenant` | D | TypeError: UnifiedToolRegistry.__init__() got an unexpected keyword argument 'bridge_legacy' |
| `FAILED tests/test_wo_int_02_wp05_extensibility.py::TestWp05McpHttpRealServer::test_http_credential_is_sent_as_bearer_without_leaking` | D | TypeError: UnifiedToolRegistry.__init__() got an unexpected keyword argument 'bridge_legacy' |
| `FAILED tests/test_wo_int_02_wp05_extensibility.py::TestWp05McpHttpRealServer::test_streamable_http_session_sse_and_close` | D | TypeError: UnifiedToolRegistry.__init__() got an unexpected keyword argument 'bridge_legacy' |
| `FAILED tests/test_wo_int_02_wp05_extensibility.py::TestWp05McpSandboxAndFilesystemIsolation::test_child_environment_has_no_service_secrets` | D | TypeError: UnifiedToolRegistry.__init__() got an unexpected keyword argument 'bridge_legacy' |
| `FAILED tests/test_wo_int_02_wp05_extensibility.py::TestWp05McpStdioRealServer::test_initialize_discovery_calls_and_close` | D | TypeError: UnifiedToolRegistry.__init__() got an unexpected keyword argument 'bridge_legacy' |
| `FAILED tests/test_wo_int_02_wp05_extensibility.py::TestWp05McpStdioRealServer::test_reconnect_after_close_gets_a_fresh_process` | D | TypeError: UnifiedToolRegistry.__init__() got an unexpected keyword argument 'bridge_legacy' |
| `FAILED tests/test_wo_int_02_wp05_extensibility.py::TestWp05McpStdioRealServer::test_tool_description_that_carries_instructions_is_quarantined` | D | TypeError: UnifiedToolRegistry.__init__() got an unexpected keyword argument 'bridge_legacy' |
| `FAILED tests/test_wo_int_02_wp05_extensibility.py::TestWp05McpStdioRealServer::test_unlisted_tool_and_resource_are_refused` | D | TypeError: UnifiedToolRegistry.__init__() got an unexpected keyword argument 'bridge_legacy' |
| `FAILED tests/test_wo_int_02_wp05_extensibility.py::TestWp05RulesResolution::test_legacy_and_unified_tools_obey_the_same_rule_set` | B | AttributeError: 'UnifiedToolRegistry' object has no attribute 'bridge_legacy' |
