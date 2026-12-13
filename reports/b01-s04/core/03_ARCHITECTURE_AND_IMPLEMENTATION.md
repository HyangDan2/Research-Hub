# Architecture / Contract Diff and Implementation Report

2026-12-13 · WO-B01-S04-CORE · [Pins](component-pins.json) · [Evidence](04_VERIFICATION.md)

GATE-01 baseline is the [Readiness architecture](../02_ARCHITECTURE_CONTRACT_GAP.md). GATE-02 impact is the [Capability Delta](01_CAPABILITY_DELTA.md). GATE-03/04 preserve the architecture topology **UNCHANGED**. This table records the additive contract diff.

| Component | S04 change | Existing authority |
|---|---|---|
| AGCore · model turn | Existing scope admits `catalog.discover`, loads extension schemas lazily, and projects pinned Workspace evidence under context pressure. Runtime counters distinguish model dispatch, tool proposals, dispatch attempts and handler dispatch. | One registry/dispatcher, existing budget and canonical errors. No new global token or dispatch ceiling. |
| AGCore · task state | Agent updates a plan and todos using a declared native tool. The archive keeps a turn/workspace projection and verifies the run association. REST and SSE project advisory progress. | EvidenceTracker and Delivery Gate decide run results. Scoped storage and retrieval remain authoritative. |
| AGCore · control | Run-level approval nonce, tool identity/revision, expiry and target checks. SSE pause holds the original run; resume preserves previous tool effects. Human steering queues an instruction and invalidates superseded approval. | Sole runner and graph. Cancel shares cleanup. Existing process memory architecture does not offer process-restart resume. |
| AGCore · reversible state | Managed-file restore is explicit, human-gated and revision-conditional. Skill/Workflow artifacts reuse scoped authoring revisions and guarded activation without auto-execution. | Existing Workspace archive, Canvas revisions and project Library. External effects leave no rollback promise. |
| AGCore · customization | Existing protective Rules apply during product preparation. Hook scope is server-bound. Active Skill/Workflow revision checks and draft/import validation preserve caller and security constraints. | Existing library/Omni authorities. Memory is reused and keeps its scoped selection. MCP Reference Server stays frozen. |
| Frontend | Actual admin/Beta App owns nonterminal approval card, run cursor and steering display. Customizations surface provides manual draft and Agent-proposed draft flows, activation, revision and imports. | Existing agentRun transport, scoped APIs and access checks. |
| Desktop | Candidate pinned to S04 AGCore and Frontend, previous AGTools/DTA/engine. | Existing process supervisor and package scripts. Server Gateway `31b9de9` has a separate pin. |

GATE-05 evidence uses scoped fixtures and the fixed comparison conditions. GATE-06 keeps pins, reported status and reproduction material in Research-Hub. GATE-07 PO review is pending. Independent QA belongs to Muse.

## Change and safety boundaries

- The authenticated S04 edit paths are additive. Workflow definitions are advisory inputs on the existing LLM run path. Workflows do not execute directly.
- The same run exposes `run.awaiting_approval`, `run.steering`, `run.task_state` and existing terminal events. Internal instructions are excluded from the steering-event payload. Exported trajectories use the existing sanitizer.
- No S05 execution or learning pipeline. No product Gateway, DTA or AGTools changes. No production route or candidate replacement. Verification gaps appear in the [Deferred Item Register](05_DEFERRED.md).
