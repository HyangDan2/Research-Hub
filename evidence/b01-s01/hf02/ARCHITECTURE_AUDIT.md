# HF02 Architecture Audit (R3.6 Constitution)

| Rule | HF02 finding |
|---|---|
| Sole Agent Entry (`POST /api/v1/agent/runs`) | Unchanged. No new entry or route. |
| LangGraph Runtime / Autonomous Harness | Unchanged control flow. Graph edits are limited to name resolution (enrichment uses `registry.by_capability`; evidence is keyed by capability). |
| UnifiedToolRegistry (single) | Same registry. Only the workspace tools' `namespace` and `name` changed. No new registry, alias table or alias entries (asserted by test). |
| OmniToolRuntime (shared) | Same runtime. Rule matching adds the builtin capability as a candidate name (`_rule_names`), which keeps the existing `workspace_*` rules binding. It is not a routing change. |
| Evidence / Artifact Delivery | Same contracts. Evidence and `artifact.file` payloads keep the capability names. |
| AGCore vs AGTools vs Gateway/DTA vs Frontend responsibilities | AGTools and Frontend are frozen and untouched. Gateway and DTA were not modified (Pickle only). The Desktop assembly pins DTA `bbc97e8` and engine `3b94659` (NET01 SHAs not applied). |
| Semantic decisions belong to the LLM | No hardcoded semantic routing, forced tool selection or discovery change. The rename is a mechanical identifier fix. Tool descriptions are unchanged. |
| Deterministic security / scope / CRUD | R-01: deletion stays refused (no relaxation). R-02: the display-name trim is restored without weakening the filesystem validation. Rules: deny is still matched on the capability. |
| No legacy reactivation | LB-01 kept: the legacy planner is not modified, restored or reachable. HF02-B1..B4 (dormant bare-name paths) were left dormant and reported for a PO decision. |
| No embedding/RAG/index/cache/batch change | None. |
| No S02 pre-implementation | None. No S02 branch. |
| No weakened tests / fake PASS | No test deleted or skipped. Only real-registry name pins were updated. The 114 baseline failures are reported as they are. |
| Assembly | No shared `.venv` symlink, no editable install, no system Python fallback. A conflicting AGCore/AGTools lock merge was refused and the validated Desktop environment preserved as `runtime/python-runtime.lock` (reported). |
