# Sandbox Matrix & Side-effect Classification

2026-12-13 · WO-B01-S04-CORE · [Capability Delta](01_CAPABILITY_DELTA.md)

## Boundaries and runtime evidence

| Environment | Workspace and file isolation | Process / Network / Credentials / Environment | MCP and fail-closed behavior | Evidence |
|---|---|---|---|---|
| macOS Desktop arm64 | Workspace file identity, scope, allowed roots and revision enforced by AGCore. MCP stdio uses `sandbox-exec` with narrow read roots and a private writable directory when available. | Trusted launcher and clean environment, read-only resources, network deny by default, POSIX child teardown. The macOS profile provides file/network confinement and does not create a separate PID namespace. | Verified capability is required for stdio. Streamable HTTP uses endpoint/egress checks independent of file sandbox. | Existing virtualenv test refuses symlink launcher in both pins. Repeating the child probe with the real trusted executable started Python, denied repository file/private sentinel/network, and allowed the private workdir. |
| Windows Desktop x64 | Logical Workspace scoping implemented. Read-confining OS sandbox for MCP stdio unavailable. | Desktop supervisor process-tree ownership cleanup. Python does not acquire Unix process-group/host read confinement on Windows. | stdio fails closed, including local unsandboxed opt-in. HTTP uses the same egress checks. | Frozen static implementation and candidate package verification. Real Windows runtime not run. |
| Linux Server / Linux Desktop | Logical Workspace scoping. Existing `bwrap` capability can mount only declared read roots plus private writable cwd. | PID namespace, resource limits, process-group teardown, stripped environment, network namespace unless explicitly permitted. Operator trust and kernel support required. | stdio refuses absent read confinement in the qualified profile. HTTP relies on endpoint and network policy. | Static plus historical Linux evidence only. This session runs on macOS. |
| Linux/Docker | No new Docker dependency. Container environment and actual host capabilities would determine whether existing `bwrap` starts. | Platform isolation features do not imply Docker provides nested namespaces. | Same fail-closed capability test. | Docker unavailable in this session. |
| Edge / Raspberry Pi | Same Linux scope and detected-sandbox contract. Pi is operationally separate. | Privilege, launch and sandbox behavior depend on the actual device. No access to production state was needed. | Same stdio fail-closed and egress policy. | Historical Pi verification retains its original status. S04 Pi runtime not run. |

Code `AGPilot0005:app/workflow/{isolation,transport,mcp}.py`, `app/workspace/{manager,pins}.py`, `AGPilot0017:hdai/supervisor.py`. Child environment uses an allowlist; credentials are not inherited by default. Scoped HTTP credentials are separate from stdio environment. OS confinement claims above apply to the MCP child path, not to every native process or remote server.

## AGTools frozen canonical manifest

Generated from `AGPilot0006@7eeb4bc:app/r3_capabilities.py::project_canonical_manifest_tools`. Published capability metadata determines the class. For egress, the external bucket makes no rollback guarantee and does not assert external data mutation.

| Category | Canonical contract and enforcement |
|---|---|
| READ_ONLY | Six entries declare `read` as their side effect. Exact entries and approvals are in [catalogue snapshot](agtools-side-effects.json). Workspace and document scope remains enforced separately. |
| LOCAL_REVERSIBLE | `office.pptx.generate` declares a write and `x-workspace-artifact` persistence. Reversal is limited to an existing retained managed revision. The other write, `docx.from_markdown`, stays conservatively in the approval-required bucket until a local rollback is established. |
| EXTERNAL_IRREVERSIBLE | `web.search`, `web.fetch` declare external effects. Unproven write rollback in `docx.from_markdown` also uses conservative treatment. These records do not grant external invocation. |

Frozen MCP default catalogue is empty. Approved per-tool registration metadata determines class for dynamic MCP. Annotation-only read from a discovered server is treated as an unverified external effect by the S04 product Omni path and requires human approval. Unknown write rollback uses the conservative bucket. The local metadata probe verified annotation-only approval and preserved the operator-declared read contract. F04/F06 stay PENDING. [Deferred Item Register](05_DEFERRED.md)
