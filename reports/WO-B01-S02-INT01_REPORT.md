# WO-B01-S02-INT01 — Final Integration Report (STOP at WP-01)

Date: 2026-12-11. Branch: `feat/b01-s02`. No product source changed, no LLM or provider call, no user environment touched.

## 0. Verdict

| Item | Status |
|---|---|
| S02 Engineering | **BLOCKED**: one new product regression in AGCore (§3), found by the integrated regression |
| PO UAT Environment | **NOT STARTED**: WO §2.3 says STOP with evidence on a new product regression |
| Portable Candidate | **NOT STARTED** (same reason) |
| S03 Kickoff Proposal | **NOT STARTED**: read-only audit notes in §6 only |
| S02 Formal Closure | PO APPROVAL PENDING |
| S03 Implementation | HOLD |

## 1. Baseline verification (WP-01 §2.1)

| Repo | Expected | Local HEAD | origin | Tree |
|---|---|---|---|---|
| AGPilot0005 AGCore | `ff84c36` | `ff84c36` | `ff84c36` | clean |
| AGPilot0006 AGTools | `320cd1d` | `320cd1d` | `320cd1d` | clean |
| AGPilot0011 Frontend | `497facc` | `497facc` | `497facc` | clean |
| AGPilot0017 Desktop | `cfe7eda` | `cfe7eda` | `cfe7eda` | clean |
| AGPilot0010 Gateway | `70eb0c3` | `70eb0c3` | (branch `fix/b01-uat-hf03.1`) | clean |
| CDXPilot0007 DTA | `d3838bb` (tag) | working copy on `bbc97e8` (candidates use `git archive d3838bb`) | — | clean |
| Research-Hub | `502a32c` | `502a32c` → this report | — | clean |

- **Tags.** `b01-s02-agtools-freeze` → `8762c8a` and `b01-s02-agtools-freeze-v2` → `320cd1d` are on local and origin. `b01-network-freeze` → Gateway `70eb0c3` and DTA `d3838bb`. AGCore `ff84c36` has no tag; its freeze is recorded in the handoff.
- **User environment.** The user's HDAI.app is listening on 8767/8780–8782 and was not touched. No candidate is running on 187xx.
- **Dependency pins (finding P-01).** Desktop `cfe7eda` still pins the **S01** components:
  - Pinned: `scripts/assemble_b01.sh` and `release-manifest.json` name AGCore `403bb8b`, AGTools `a3fa49a`, Frontend `705e8aa`, DTA `d3838bb`, engine `70eb0c3`.
  - S02 changed only the supervisor env in `cfe7eda`.
  - Consequence: an S02 Desktop/Portable candidate needs a pin change. That is a build-config change, either as a Desktop commit or as a recorded overlay. The PO should choose which (§5).

## 2. Architecture verification (WP-01 §2.2, read-only)

| Contract | Evidence | Result |
|---|---|---|
| Sole Agent Entry | `POST /api/v1/agent/runs` (`app/api/agent.py:219`). `app/api/workflow.py` is read-only introspection. `/verification/runs` is the artifact verification API, not an agent loop | kept |
| Sole AgentRunner | one class `app/runtime/runner.py:332`, one instance `:1737`. `autonomous_harness.run_autonomous_agent` is a facade to it | kept |
| Sole LangGraph runtime | `StateGraph` only in `app/runtime/langgraph_r1.py` | kept |
| UnifiedToolRegistry / OmniToolRuntime / EvidenceTracker | `app/workflow/registry.py:246`, `app/workflow/omni_tools.py:224`, `app/knowledge/references.py:708` | kept |
| No system-generated tool call | `_planned_reads` returns `[]`; the PREPARE_READ branch has no call to run (`langgraph_r1.py:104-111, 770`) | kept |
| No forced argument mutation | `_bind_attachment_arguments` is absent (HF01 FIX-03) | kept |
| No separate Document/Workflow/Recovery runtime | none in `app/` | kept |
| Canonical errors, active run scope, attachment lifecycle/revision | covered by the E2E re-run (§3.1) | kept |

## 3. Integrated regression (WP-01 §2.3)

### 3.1 S02 E2E re-run on the frozen heads (real AGCore + AGTools processes, no LLM)
| Harness | Result |
|---|---|
| U2.1 attachment lifecycle | 19/19 |
| U2.2 pins / revision conflict | 12/12 |
| U2.3 attachment reference / conversation state | 15/15 |
| U2.4 canonical errors / evidence / F01 | 17/17 |
| U2.5 formats / PDF | 28/28 |
| U2.6 pre-gate (recovery, budget, locators) | 21/21 |
| U2.6 Gate 1 (FC-02/03/04) | 16/16 |
| Desktop route probe (real HDAISupervisor → AGCore → DTA `d3838bb`) | 8/8 |
| **Total** | **136/136** |

Evidence: `evidence/b01-s02/int01/rerun_*.json`. The natural SC-05 recovery evidence (`u26-hf01/`) is kept as is. No real-LLM re-run was done.

### 3.2 AGCore full suite and the 114/115 failset
- **Run.** `ff84c36`, sibling `AGPilot0006` present, `.venv` Python 3.12.15, macOS arm64. Result: 949 passed / 52 failed / 167 skipped / 63 errors.
- **Comparison.** By node ID against `evidence/b01-s01/hf02/suite_1042037_failset.ids` (114):
  - New: **1**. `tests/test_r35_autonomous_agent.py::test_r35_lazy_skill_load_and_schema_validation_via_dispatcher`
  - Resolved: 0.
- **Two different "115" cases.**
  - The S02 baseline README's 115 (`403bb8b`) is environment-only: `test_rc01_actual_agtools_…` reads `../AGPilot0006`. It passes when the sibling exists, and it passes here.
  - The current 115th failure is a **code regression**, not an environment difference. It fails the same way in an isolated `git archive` copy with siblings present.
- **Bisect.**
  - `673d311` (Gate 1): passes.
  - **`bdd66b8` (Gate 2 entry, DC-02): fails.**
  - `ff84c36`: fails.
  - Gate 2 entry and HF01 ran targeted and dependent tests only, not the full suite, so this failure was not seen until now.
- **Behaviour.** The test goes through AgentRunner, the same delivery gate the real entry uses (`runner.py:1161`).
  - Model calls: `skill.load` ✓ → `workspace.rag.search {}` ✗ `invalid_arguments` → `workspace.rag.search {"query": …}` ✓ → answer.
  - `673d311`: `completed / delivered`.
  - `ff84c36`: **`failed / tool_failed_unrecovered`**.
- **Cause.**
  - DC-02 (`app/runtime/delivery_gate.py`, same-tool path) applies the "later result must carry content of the failed file" rule to every correctable failure of a read-only tool.
  - A read-only tool without a file target (search; no `path/file_id/file_ref/doc_id/document_id`) gets the placeholder target `{"_"}`, and no result can cover that.
  - So a model-corrected search retry can never recover.
  - DC-02 was meant for failed **file reads** (Gate 2 entry record). Targetless reads were not meant to change.
- **User impact.** In a real run, any search tool call with a wrong argument that the model then corrects (workspace or attachment search) ends the task as failed, even with a good answer. This is the same symptom class as R-09.
- **Severity.** Medium. The failure is real and user-visible but needs a model argument error to trigger.

### 3.3 Fix proposal (validated only in a scratch copy; nothing applied)
Patch: `evidence/b01-s02/int01/DC02_targetless_fix_proposal.diff`.

The content-evidence rule applies only when the failed read named a file. Targetless reads keep the pre-DC-02 same-tool rule (RC-03).

```diff
-        read_fix = tr.error_code in _CORRECTABLE_READ_CODES and _is_read_tool(shared_runtime, tr.tool_name)
+        read_fix = (tr.error_code in _CORRECTABLE_READ_CODES and _is_read_tool(shared_runtime, tr.tool_name)
+                    and bool(_read_targets(tr.arguments)))
```

Scratch results:
- `test_r35_autonomous_agent.py` + Gate 1 recovery/budget tests: 49 passed.
- Full suite: 950 passed / 51 failed.
- **Failset identical to the 114 baseline.**
- The DC-02 file-read cases (metadata/outline/other file do not recover) still pass.

Applying it means an AGCore change on a frozen SHA, so it needs a PO decision (§5).

## 4. Deferred verification (WP-01 §2.4, unchanged)
| Item | Status |
|---|---|
| S8 vision | NOT VERIFIED |
| Original UAT PDF defect | NOT VERIFIED (PDF not supplied) |
| Windows real budget lock runtime | NOT VERIFIED |
| R-05 | targeted test PASS; real-LLM reproduction not verified |
| R-09 | AS-IS (task failed status kept) |

## 5. PO decisions required
1. **REG-01 (the DC-02 targetless-search regression).** Choose one:
   - (A) HF: apply the one-line fix in AGCore on `feat/b01-s02`. Then run the targeted tests, the full suite (failset must equal 114) and the E2E re-run, and set a new freeze SHA.
   - (B) Accept it as a Known Issue and continue INT01 (UAT environment + S03 proposal) on `ff84c36`.
2. **P-01 (Desktop pins for the S02 candidate and portable ZIPs).** Choose one:
   - (A) A build-only pin commit in AGPilot0017: `assemble_b01.sh` + `release-manifest.json` → AGCore (final), AGTools `320cd1d`, Frontend `497facc`. This gives a new Desktop SHA.
   - (B) An overlay recorded in Research-Hub, with Desktop staying at `cfe7eda`.

## 6. S03 audit notes (preliminary, read-only; not the kickoff proposal)
- **Embedding providers.** AGCore `app/workspace/embedding.py` has the Local Hash, Remote and Gateway providers.
  - Index key `{model_id}:{dimension}` separates incompatible vectors.
  - Hybrid retrieval combines keyword and vector results with RRF (`retrieval.py`).
  - The vector cache is int8 (`vector_index.py`).
  - Chunk and citation ids include file + revision + content hash (`indexer.py`). Stale revisions are cancelled.
- **Desktop embedding.** The supervisor sets no embedding env, so `auto` falls back to Local Hash (lexical, stated as `local_hash`). The U2.6 candidate pinned `local` explicitly.
- **Profile route.** AGCore Gateway provider calls `GET /internal/{route}/embedding-profile`.
  - Gateway `70eb0c3` serves it.
  - DTA `d3838bb` does not: it has only `/internal/provider-adapter/embeddings` and `/v1/embeddings`.
  - This is the carried-over gap.
- **Query vs document.** AGCore never sends `input_type`.
  - Gateway (`embeddings.py`) and DTA (`contracts.py`) both accept `query|passage`.
  - AGCore uses only an optional `query_template`. This is a contract gap.
- **Two retrieval paths.** Attachments are searched in AGTools (`POST /documents/{id}/search`, its own chunking). Workspace files use the AGCore index.
- **HF02-B3.** The dormant bare `workspace_retrieve` in `grounded_synthesis.py` remains for S03.
- **Attachment lifecycle.** The registry records `orphan_untracked`, but there is no TTL or GC job.

---

## 7. Follow-up (added 2026-12-11, WO-B01-S02-INT01-R1; the STOP record above is kept unchanged)
The PO approved the HF for REG-01 and a pin commit for P-01. Results are in `reports/WO-B01-S02-INT01-R1_REPORT.md`:
- **REG-01 CLOSED.** AGCore `fcf831e` (tag `b01-s02-u26-freeze-v2`).
  - The applied fix is stricter than the §3.3 proposal: a tool whose schema takes a file target stays under DC-02 even when the call omitted the target, and a targetless retry must return a tool result.
  - Full suite failset == 114 baseline (node ID and reason).
- **P-01 CLOSED.** Desktop `b6fd650` (tag `b01-s02-desktop-freeze`) pins AGCore `fcf831e`, AGTools `320cd1d`, Frontend `497facc`, DTA `d3838bb`.
