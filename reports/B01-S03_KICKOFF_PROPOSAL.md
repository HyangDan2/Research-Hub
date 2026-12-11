# B0.1 S03 Kickoff Proposal — RAG / Embedding / Index / Retrieval

Date: 2026-12-11 (WO-B01-S02-INT01-R1 WP-03). Status: **READY for PO review. S03 implementation: HOLD.**

The audit was read-only. It was done on the S02 re-frozen heads: AGCore `fcf831e`, AGTools `320cd1d`, Gateway `70eb0c3`, DTA `d3838bb`, Desktop `b6fd650`. No S03 code was written.

## 1. Objective (from the WO)
S03 makes the RAG contracts consistent and measures retrieval quality: embedding, index, retrieval, evidence and citation. It works on the existing Sole Agent Runtime and builds on the S02 attachment and workspace reading.

What S03 does not add:
- No new RAG agent, retrieval runtime or framework.
- The LLM still decides when to search and when to read directly.
- Retrieval is not forced on every request.

## 2. Existing architecture (as built)

```
Desktop:  Frontend ──► AGCore (Sole AgentRunner / LangGraph R1 / UnifiedToolRegistry / OmniToolRuntime)
                         │  model calls ──────────────► DTA d3838bb ──► provider   (/internal/provider-adapter/*)
                         │  workspace tools ──► AGCore workspace index (SQLite FTS + int8 vectors, RRF hybrid)
                         │                         └─ embedder: Local Hash (Desktop default) | Remote | Gateway
                         └─ document.* tools ─► AGTools 320cd1d /documents (FTS5 + trigram + own vector table)
                                                   └─ embedder: own AGTOOLS_EMBEDDING_URL or signed hash
Server:   Frontend ─nginx─► AGCore ──► AI Gateway 70eb0c3 ──► provider   (/internal/{route}/*, embedding-profile)
```

There are **two retrieval stores**:
- Workspace files are indexed and searched in AGCore.
- Session attachments are parsed, chunked, indexed and searched in AGTools.

Their embedding paths are **independent**. AGTools does not go through the Gateway or DTA.

## 3. Audit (mandatory items)

| # | Item | Status | Evidence | Note |
|---|---|---|---|---|
| A1 | Workspace index | **IMPLEMENTED / VERIFIED** | `app/workspace/indexer.py`, `store.py`; `test_r2_workspace_indexing.py`, `test_r2_workspace_storage.py`, `test_r31_wo01_indexing_capabilities.py` (none in the 114 failset) | Job queue, revision guard, `stale_revision` cancel, content-hash dedup. Chunk and citation ids are `sha256(file\|revision\|index\|hash)` |
| A2 | Local Hash Embedder | **IMPLEMENTED / VERIFIED** | `embedding.py:64` `LocalHashEmbeddingProvider`; `test_r21_embedding_hybrid.py` | Lexical hashing (word + n-gram), 512-d. Reported honestly as `embedding: local_hash`, not semantic. It is the Desktop default: the supervisor sets no embedding env, so `auto` falls back to Local Hash |
| A3 | DTA embedding profile contract | **MISSING** | DTA has `/internal/provider-adapter/embeddings` and `/v1/embeddings` but no `/internal/{route}/embedding-profile`. AGCore `GatewayEmbeddingProvider._discover_profile` gets 404, treats it as "older gateway" and is unavailable without a capability file | DTA already keeps `embedding_dimension` and `embedding_model_revision` per model (`api.py:54-55`) and an `/internal/provider-adapter/capabilities` model list. The data exists; the route contract is missing |
| A4 | Gateway / DTA embedding parity | **PARTIAL** | Gateway `GET /internal/{route}/embedding-profile` and `POST /internal/{route}/embeddings` (input_type `query\|passage`). DTA: embeddings with `input_type` `query\|passage` and role/encoding conflict refusal (`contracts.py:391-460`) | Request bodies are compatible. Profile route and identity fields differ (A3). The Desktop AGCore → DTA embedding path has never been run end to end |
| A5 | Query / document `input_type` | **MISSING (AGCore)** | AGCore `GatewayEmbeddingProvider._post` sends `{"model", "input"}` only (`embedding.py:350`). `embed_query` uses only an optional `query_template` | Both Gateway and DTA accept `input_type`. The caller never sends it. Asymmetric embedding models (E5/nemotron-embed style) are queried as documents |
| A6 | Embedding model identity | **PARTIAL** | AGCore: index key `{model_id}:{dimension}` (`embedding.py:14`). The dimension observed on the first call overrides the declared one | AGCore keeps identity. **AGTools vectors carry no identity** (`document_chunk_vectors(document_id, chunk_id, dim, vector)`), and `embed_texts` falls back per batch to signed-hash vectors when the remote call fails. See D1 |
| A7 | Index compatibility / invalidation | **PARTIAL** | AGCore: a model or dimension change uses a new `index_key` partition, so old vectors are never mixed in | Nothing reports "index built with another model" or triggers re-embedding; old partitions are never purged; there is no rebuild/status API per index key. AGTools: no invalidation (D1) |
| A8 | Keyword / vector / hybrid retrieval | **IMPLEMENTED / VERIFIED** | AGCore `retrieval.py` (keyword, vector, RRF, k = `search_rrf_k`; the keyword and vector parts run in parallel; explicit `embedding_failed` → keyword fallback); `test_r2_workspace_retrieval.py`. AGTools `document_search.py` (FTS5 + trigram + vector) | **Quality was never measured** on real data with a semantic model. The bench `tests/bench/r34_rag_eval.py` (Recall@10 by kind) exists but has no recorded S02 run |
| A9 | Retrieval evidence / citation | **IMPLEMENTED / VERIFIED** | `citations.py`; citation ids bound to revision; `EvidenceTracker` (S02 U2.4 locators, U2.6 DC-02); S02 E2E 136/136 | Citation accuracy against gold answers is **not measured** |
| A10 | HF02-B3 grounded synthesis | **DEFECTIVE (dormant)** | `grounded_synthesis.py:92,101` compares the tool name with bare `workspace_retrieve`. The live wire name is canonical (HF02 FIX-03), so `packet_for()` never builds a packet and `verify_draft()` never runs | Same class as B1/B2/B4, which were fixed by comparing canonical capabilities. Fixing it turns on a dormant answer path, so it needs a behaviour decision (§8 D-3) |
| A11 | Attachment TTL / orphan document GC | **MISSING** | `attachment_registry.py` records `orphan_untracked` and `interrupted`; S02 U2.1 delete is physical | No TTL, no scheduled GC of orphan AGTools documents or of attachments whose session is gone, no AGTools-side reconciliation |
| A12 | HF02-B2 / B4 remaining | **IMPLEMENTED / VERIFIED** | B2 in U2.4 (`05d29f7`), B4 in U2.3 (`23f5644`); both compare canonical and wire names; U2.3/U2.4 E2E | No retrieval-specific remainder found |

**Defect found in the audit**
- **D1 (AGTools vector identity).** Attachment vectors are stored without a model, dimension source or revision.
  - With `AGTOOLS_EMBEDDING_URL` set, one failed batch leaves signed-hash vectors and remote-model vectors in the same table for the same document. Search then compares across the two spaces.
  - It is latent today, because neither the Desktop supervisor nor the Server candidate sets `AGTOOLS_EMBEDDING_URL`, so everything is hash.
  - It must be fixed before any semantic embedding is enabled for attachments.

## 4. Contract gaps (what S03 must close)
| Gap | Contract to add | Owner repo |
|---|---|---|
| G1 | `GET /internal/provider-adapter/embedding-profile` on DTA, same shape as the Gateway (`available`, `state`, `model`, `dimensions`, `max_batch`, `query_template`, `model_revision`, `input_types`) | DTA (limited unfreeze) |
| G2 | AGCore sends `input_type: "query"` for `embed_query` and `"passage"` for `embed_documents` when the profile declares `input_types`; otherwise neither the field nor the template (no silent mixing) | AGCore |
| G3 | Index identity = `{model_id}:{model_revision}:{dimension}`; index status per workspace says which key is active; switching model marks the old key stale and queues re-embedding; old key purge is explicit | AGCore |
| G4 | AGTools attachment vectors carry `index_key`; no per-batch hash fallback inside a semantic index (fail the batch → keyword-only, stated); attachment embedding goes through the same route as AGCore (DTA/Gateway), not a private URL | AGTools (limited unfreeze) |
| G5 | Grounded synthesis matches by canonical capability (B3) | AGCore |
| G6 | Attachment TTL + orphan GC job (registry ↔ AGTools reconciliation, dry-run report first) | AGCore (+ AGTools delete API already exists) |
| G7 | Measurement: retrieval eval run per mode/model, recorded in RH | RH bench (AGCore `tests/bench`) |

The Gateway `70eb0c3` already serves G1's shape. No Gateway change is planned, so the **Gateway stays frozen**.

## 5. S03 units, order and acceptance criteria

| Unit | Scope | Repos | Acceptance |
|---|---|---|---|
| **U3.0 Baseline** | Run `r34_rag_eval.py` on a fixed corpus (S02 fixtures + PO-supplied docs) for keyword, local-hash hybrid, and (if a free embedding route exists) a semantic hybrid. Direct-reading baseline on the same questions | RH only | Recorded Recall@K, Precision@K, latency, tokens, tool calls; no code change |
| **U3.1 Embedding contract** | G1 (DTA profile route) + G2 (`input_type`) | DTA, AGCore | Profile parity test Gateway ↔ DTA (same JSON keys); AGCore sends query/passage by role; refused conflict stays refused; no request without profile |
| **U3.2 Index identity & invalidation** | G3 | AGCore | Model switch → old key stale, re-embed queued, search uses only the active key; mixed-key search impossible (test); purge is explicit and audited |
| **U3.3 Attachment index alignment** | G4 + D1 | AGTools, AGCore | Attachment vectors keyed; failed batch never writes hash vectors into a semantic key; attachment embedding via DTA/Gateway route; S02 attachment E2E unchanged |
| **U3.4 Grounded synthesis (B3)** | G5 | AGCore | Packet built from canonical `workspace.retrieve`; `verify_draft` enforced; citation accuracy measured; no system-generated tool call |
| **U3.5 Lifecycle GC** | G6 | AGCore | TTL config; dry-run report; GC deletes only orphans proven by registry + AGTools; idempotent; never touches active-run attachments |
| **U3.6 Retrieval E2E + KPI** | G7 on final heads; real-LLM run under the U2.6 testbench rules (free route, 429 stop, measure-only ledger) | RH | KPI table (§6) vs U3.0 baseline; S02 regression unchanged |

U3.1 must land before U3.2/U3.3. U3.2 and U3.3 depend on each other only through the index-key format, which is fixed in U3.1. U3.4 and U3.5 are independent.

## 6. KPI and QA plan
| KPI | Definition | Source |
|---|---|---|
| Retrieval Recall@K (K=5,10) | gold chunk/file among top-K | `r34_rag_eval.py` |
| Retrieval Precision@K | gold hits / K | extend the bench (read-only scoring) |
| Citation accuracy | cited chunk supports the claim (gold span overlap) | bench + EvidenceTracker records |
| Grounded answer accuracy | answer matches gold, judged by rubric (no LLM judge without approval) | PO-approved rubric |
| Index / model compatibility | 0 cross-key comparisons; stale key reported | U3.2 tests + status API |
| Retrieval latency | p50/p95 of keyword, vector, hybrid | retriever timings |
| Input / output tokens | per task, from the dispatch ledger (`provider_reported` > `engine_counted` > estimate) | U2.6 ledger |
| Tool call efficiency | tool calls per successful task; repeated identical calls | run traces |
| Task success rate | `completed` with verified evidence / tasks | delivery gate |

**Direct reading vs retrieval.**
- Use the same question set in two modes:
  - (a) Direct reading: outline, then section/chunk reads, as in S02.
  - (b) Retrieval first: `workspace.retrieve` or `document.search`, then targeted reads.
- Compare tokens, tool calls, latency, success and citation accuracy, split by document size (small < 10 pages, large) and by question type (lookup, cross-document, aggregation).
- Expected outcome: a routing *guideline in the tool descriptions*. It is **not** a system rule; the LLM keeps the choice.

**Regression protection.**
- AGCore full suite: the failset must equal the 114 baseline by node ID and reason.
- S02 E2E 136/136. The candidate smoke must pass.
- No new runtime, and no system-generated calls or argument changes, checked with the U2.6 analyzers.

## 7. Freeze / unfreeze proposal
| Repo | Proposal | Limited to |
|---|---|---|
| AGCore AGPilot0005 | open on new branch `feat/b01-s03` from tag `b01-s02-u26-freeze-v2` | `app/workspace/embedding.py`, `indexer.py`, `store.py`, `retrieval.py`, `app/runtime/grounded_synthesis.py`, `app/core/attachment_registry.py` (+ tests) |
| AGTools AGPilot0006 | **limited unfreeze** from `320cd1d` | `app/services/vector_index.py`, `document_search.py` (+ tests); re-freeze tag after U3.3 |
| DTA CDXPilot0007 | **limited unfreeze** from `d3838bb` | one read-only route `GET /internal/provider-adapter/embedding-profile` (+ tests); owner Pickle or Claude per PO |
| Gateway AGPilot0010 | **stays frozen** (`70eb0c3`) | — |
| Frontend / Desktop | frozen; only pin commits | — |

## 8. PO decisions required
1. **D-1:** Approve the limited unfreezes (AGTools G4, DTA G1) and say who owns the DTA change.
2. **D-2:** The semantic embedding model and route for the measurement. A free route only, or Local Hash only if none exists. Approve U3.6 real-LLM use under the U2.6 rules.
3. **D-3:** Turn on grounded synthesis (B3) in U3.4, or keep it dormant and remove it.
4. **D-4:** TTL value and GC policy (auto delete vs report only).
5. **D-5:** The evaluation corpus and gold set. The PO supplies documents; the UAT PDF is still pending.
6. **D-6:** Whether S03 waits for the S02 PO UAT result. Recommendation: start U3.0 baseline only after S02 Formal Closure.

## 9. S03 Master Work Order — draft

```
WO-B01-S03 — RAG / Embedding / Index / Retrieval Contract & Quality
Baseline: AGCore b01-s02-u26-freeze-v2 (fcf831e), AGTools 320cd1d, DTA d3838bb, Gateway 70eb0c3 (frozen),
          Desktop b01-s02-desktop-freeze (b6fd650). Branch feat/b01-s03.
Scope: U3.0..U3.6 of reports/B01-S03_KICKOFF_PROPOSAL.md §5, in that order.
Unfreeze: AGTools (vector_index, document_search), DTA (embedding-profile route) only, per §7; re-freeze tags.
Rules: Sole AgentRunner / LangGraph R1 / UnifiedToolRegistry; no new runtime, framework or adapter; no
       system-generated tool call or argument mutation; LLM decides search vs direct reading; no forced RAG.
       Real provider calls only in U3.6 on a free route, measure-only ledger, stop on HTTP 429, USD 0.
Per unit: targeted tests + affected E2E + RH unit record (SHA, files, tests, evidence, issues).
Regression: AGCore failset == 114 baseline (node ID + reason) before each freeze; S02 E2E 136/136; candidate smoke.
Deliverables: docs/WO-B01-S03_CONTRACT_LOCK.md, unit records, reports/WO-B01-S03_KPI_REPORT.md,
              reports/WO-B01-S03_CLOSURE_REPORT.md, evidence/b01-s03/.
STOP: after U3.0 (baseline numbers for PO), after U3.5 (before real-LLM U3.6), and at closure.
No main merge, no production deploy, no Pi Beta change.
```
