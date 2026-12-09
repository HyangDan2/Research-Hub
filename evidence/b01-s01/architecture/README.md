# WO-B01-ARCH-VIZ01 — Actual LangGraph Architecture Snapshot

This snapshot comes from the **real compiled LangGraph object** that AGCore runs. It is not a diagram reconstructed from the design documents.

## Source

| Item | Value |
|---|---|
| Repository | HyangDan2/AGPilot0005 |
| Branch | `feat/b01-s01` (local HEAD = origin HEAD, clean worktree) |
| Commit | `a362612d56f0bdb3bf3351e5e1ccaf0800a9221c` (Freeze, same as Beta runtime) |
| Module | `app/runtime/langgraph_r1.py` (sha256 `27c513c6…1fb75`; the full hash is in `agent_graph.json`) |
| Compiled object | `app.runtime.langgraph_r1._get_compiled_graph()`, the process singleton (`graph_compile_count == 1`) |
| Type | `langgraph.graph.state.CompiledStateGraph` |
| Invoked by | `LangGraphR1Runtime.execute()` → `compiled.ainvoke(...)` |
| Tooling | Python 3.13.2, langgraph 1.2.20 (same as `requirements.lock`), langchain-core 1.7.6, @mermaid-js/mermaid-cli 11.17.1 (local) |

## Files

| File | Contents |
|---|---|
| `agent_graph.raw.mmd` | Output of `get_graph(xray=True).draw_mermaid()`, **unedited** |
| `agent_graph.raw.svg` | The raw Mermaid file rendered locally with mmdc |
| `agent_graph.mmd` | Annotated view. Nodes, edges and conditional flags are identical to the raw file; only labels and styles were added. Labels describe what happens inside each node; they are not graph elements. |
| `agent_graph.svg` | The annotated Mermaid file rendered locally with mmdc |
| `agent_graph.json` | Source provenance, counts, `nodes`/`edges`/`conditional_branches`, implementing function and line for each node, raw `Graph.to_json()`, `network_attempts` |
| `extract/extract_graph.py` | Extraction script, kept outside the product repo |
| `extract/verify_graph.py` | Checks that Mermaid and SVG structure equal the metadata |

## Extraction procedure

1. Confirm the AGPilot0005 `feat/b01-s01` HEAD is `a362612`, the worktree is clean, and it matches origin.
2. Run `python -I extract/extract_graph.py <agcore_checkout> <out_dir>` with `PYTHONDONTWRITEBYTECODE=1`.
   - Before any import, the script replaces `socket.connect`, `connect_ex`, `create_connection` and `getaddrinfo` with blocking stubs that count attempts. Result: `network_attempts = []`, so there were **0 provider/LLM calls**.
   - It imports `app.runtime.langgraph_r1`, calls `_get_compiled_graph()`, and asserts the `CompiledStateGraph` type and singleton identity.
   - It asserts that the source of `LangGraphR1Runtime.execute` contains `compiled = _get_compiled_graph()` and `compiled.ainvoke(`. This proves the extracted object is the one the runtime executes.
   - It uses LangGraph's built-in features: `get_graph(xray=True)`, `draw_mermaid()`, `to_json()`, and the builder's `nodes` and `branches`.
3. Render each Mermaid file to SVG with `npx mmdc -i <mmd> -o <svg> -p <puppeteer.json>`, using a local mermaid-cli and local Chrome. No external rendering API was used (mermaid.ink, for example).
4. Run `python -I extract/verify_graph.py <dir>`. It checks that the node set, edge set and conditional flags agree across `agent_graph.json`, `Graph.to_json()`, both `.mmd` files and both `.svg` files. Result: `verified: true`.

Product code changes: **0** (`git status --porcelain` is empty after extraction, and no `__pycache__` was written).

## Extraction result

| Item | Count |
|---|---|
| Nodes (total / user) | 5 / 3 (`__start__`, `propose`, `validate`, `execute`, `__end__`) |
| Edges (total / static / conditional) | 5 / 3 / 2 |
| Conditional branch functions | 1 (`execute` → `_should_continue`, ends `{propose, end→__end__}`) |
| Subgraphs | 0 (`xray=True` found no nested graph) |
| Checkpointer / interrupt | None |

```
__start__ → propose → validate → execute ─(_should_continue)─┬─ "propose" → propose   (loop)
                                                              └─ "end"     → __end__
```

## Node roles (checked against the implementation)

| Node | Implementation | Role |
|---|---|---|
| `propose` | `_propose_node` (L238) → `AGPolicy.propose()` | Picks the next action with **rules, no LLM call**. CALL_TOOLS if tool calls are pending, TERMINATE if a final answer exists; otherwise action preconditions or CALL_MODEL (with reasoning effort, context budget and evidence strategy). |
| `validate` | `_validate_node` (L251) → `ActionValidator.validate()` | Checks the proposal against constraints, the tool allowlist and the budget. If it is rejected, applies a fallback: TERMINATE or COMPACT_CONTEXT (once only). |
| `execute` | `_execute_node` (L356) | Dispatches by action. CALL_MODEL, VERIFY, DIRECT_ANSWER and SAFE_RESPOND go to `model_node` (**the only LLM call, through the Gateway**). CALL_TOOLS goes to `tool_node`. PREPARE_READ, RETRIEVE_MEMORY, ABSTAIN, COMPACT_CONTEXT, DENY and TERMINATE are handled in place. Emits `evidence.coverage` and `artifact.*` events. |
| `_should_continue` | L951 | Returns `end` if a `terminal_status` is set, the fence is terminal, or the status is not running; otherwise `propose`. |

## Architecture observations

1. **Sole runtime.** There is exactly one `StateGraph` in the product code (`langgraph_r1.py:977`), and it is compiled once per process. `run_autonomous()`, the autonomous harness facade and approval `resume_run()` all reach this graph through `create_run → start_run → _run_loop → LangGraphR1Runtime.execute`. Booting with `AGCORE_RUNTIME_ENGINE=legacy` fails fast (`validate_runtime_engine_config`, AM-06).
2. **Conditional branching.** The graph has one branch point, after `execute`. The choice of action type (model, tools, abstain and so on) is not a graph edge; it happens inside `propose`, `validate` and the `execute` dispatch.
3. **Cyclic path.** `execute → propose` is the only loop. It implements both model→tool→model iteration and replanning after a failure or fallback. The upper bound is `max_steps`, `max_tool_calls` and the deadline, with `recursion_limit = max(25, max_steps*4+10)`.
4. **Approval / Resume.** No LangGraph `interrupt` or checkpointer is used. When `tool_node` sets `pending_approval`, `execute` sets `terminal_status=awaiting_approval`, the run reaches `__end__`, and the fence is not finalized. `POST /runs/{id}/approve` → `resume_run()` restores `pending_tool_calls` and calls the graph again from `__start__`, where `propose` chooses CALL_TOOLS. Approval/Resume is therefore a pattern of **separate invocations of the same graph**, not a node in the graph.
5. **Evidence / Artifact delivery.** There is no dedicated node. Event emission happens inside `execute`. `verify_actual_delivery` (the delivery gate) runs in `runner._run_loop` **after** the graph returns.
6. **Legacy residue.** The legacy engine is retired and fails at boot. The `app.workflow.planner` module (WP-01 ExecutionPlan, `replan_on_failure`) remains in the code, but the runtime path statically references only `PlanStep` (`app/library/workflows.py`); it is not connected to the graph. This conclusion is based on static references only; runtime reachability was not measured.

## Verification limits

- These are **static connections**. That an edge exists does not mean every path is reachable at runtime. For example, some actions are exposed only when a feature flag such as `action_policy_enabled()` or `adaptive_evidence_policy_enabled()` is on.
- Branches inside nodes (action dispatch, validator fallback, approval pending, evidence and artifact events) are invisible in the graph structure. They are recorded in the labels and the table above based on a source read.
- No agent was run, no benchmark was run, and no provider was called. Therefore no runtime traces, frequencies or reachability numbers were collected.
- The extraction used a local venv whose langgraph version matches the lock file. The Beta runtime itself was not imported or changed.
