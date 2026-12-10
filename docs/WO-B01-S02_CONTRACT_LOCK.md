# WO-B01-S02 — Contract Lock Rev.2 (Attachment & Autonomous Reading)

- **Date:** 2026-12-10 · **Rev.1** supersedes the draft at RH `0e833d1`. It is based on the PO Final Technical Amendment (2026-12-10).
- **Status:** **LOCKED (Rev.2, 2026-12-10).** PO decided P-1 APPROVE, P-2 T1, P-3 APPROVE, P-4 APPROVE, P-5 HOLD, P-6 APPROVE. **§16 (PO corrections FIX-01..07) overrides any earlier section it contradicts.**
- **Audit:** `reports/WO-B01-S02_INCOMING_INSPECTION.md` (REUSE / FIX / MISSING / DORMANT, F01). Baseline: `evidence/b01-s02/baseline/`.
- **Branch:** `feat/b01-s02` in AGCore (`403bb8b`), Frontend (`705e8aa`), Desktop (`27c79d2`), Research-Hub. Tag `b01-s01-final`.

## 0. Invariants (all units)

- Sole LangGraph runtime and Sole Agent Entry `POST /api/v1/agent/runs`.
- Reuse `UnifiedToolRegistry`, `OmniToolRuntime` and the existing tool discovery.
- The LLM chooses tools, files and read range. The system checks only identity, scope, permission, revision, format and budget.
- No new agent, runtime, adapter layer, evidence framework, state framework or memory system.
- Fail-closed: no silent fallback, no silent substitution, no fake success.
- Network Layer is absolutely frozen (Gateway `70eb0c3`, DTA `d3838bb`).
- AGTools `a3fa49a` stays frozen. Any AGTools change goes through §14.

## 1. Unit Mapping (F04)

| Original WO unit | Rev.1 unit | What it now covers | Done when |
|---|---|---|---|
| U2.1 Session Attachment CRUD | **U2.1 Attachment Registry & Lifecycle** | Server registry, list, detach, logical delete, physical delete (if P-1), bounded upload body, Desktop enablement, Frontend list/detach/delete | §12 U2.1 tests PASS; Desktop and Beta candidates can upload, list, detach and delete |
| U2.2 Workspace Reference Binding | **U2.2 Revision Pin & Workspace Integrity** | `reference_pins`, revision fixed at resolution and enforced at read, race handling | §12 U2.2 tests PASS |
| U2.3 Attachment Reference Binding | **U2.3 Attachment Reference & Conversation State** | Registry-backed inventory without resending IDs (F02), revocation at every consumer (D1.4), HF02-B4 | §12 U2.3 tests PASS |
| U2.4 Unified Reference Contract | **U2.4 Unified Error & Evidence Contract** | Canonical errors (D4), evidence fields and locators (F03), F01 fixes, HF02-B2 | §12 U2.4 tests PASS; consumer mapping (§7.3) applied in Frontend |
| U2.5 LLM File Reading & Analysis (non-LLM part) | **U2.5 Formats, Encoding, Vision, PDF** | D2.2–D2.4, D6 root cause and `parser_failed` mapping | §12 U2.5 tests PASS; PDF fixture matrix recorded |
| U2.5 (LLM part) | **U2.6 Real LLM E2E** | D5 scenarios with real traces | PO approves the D5 plan; real-trace scenarios PASS |
| — (Stage closure) | **INT** | Candidate assembly (Desktop, isolated Beta), full regression by node ID, portable build, release manifest, PO UAT | §12 INT |
| HF02-B2 Recovery | U2.4 | Bare-name compare → capability compare | Recovery fires for `index_not_ready` / `stale_reference` reads |
| HF02-B4 Conversation State | U2.3 | Same fix in `conversation_state.py:206` | Continuation records reads |
| HF02-B3 Grounded Synthesis | **S03 (unchanged)** | — | — |
| Local / Server integration | U2.1 (Desktop env) + INT | HDAI and HD2AI use the same run contract | Both candidates pass the same contract tests |

Pi Beta stays on AGCore `a362612`. S02 is verified on `403bb8b`+ and isolated candidates only.

## 2. Architecture (AS-IS / TO-BE)

```mermaid
flowchart LR
  subgraph AS-IS
    FE1[Frontend\nattachment list in browser storage] -->|POST /conversations/cid/attachments\nbody read fully| C1[AGCore conversations.py]
    C1 -->|tenant=hash scope+cid| T1[(AGTools legacy /documents\nno DELETE)]
    R1[/agent/runs\ncontext_refs: ids only/] --> RUN1[runner: resolve_references\n+ NL filename match → requested]
    RUN1 -->|requested| ENR[graph: system-built\nenrichment tool calls]
    RUN1 --> G1[graph tool node\nstep-0 get_outline doc_id overwrite]
    G1 --> AD1[AGToolsHttpAdapter] --> T1
  end
```

```mermaid
flowchart LR
  subgraph TO-BE
    FE2[Frontend\nlist from server, detach, delete] -->|streamed, capped| C2[AGCore conversations.py]
    C2 --> REG[(Attachment registry\nexisting AGCore SQLite store)]
    C2 --> T2[(AGTools legacy /documents\n+ DELETE only if P-1)]
    R2[/agent/runs\ncontext_refs + optional reference_pins/] --> RUN2[runner: inventory = registry active + workspace\nexplicit ids → requested, NL match → hint only\npins fixed at resolution]
    RUN2 --> G2[graph: LLM chooses tools\nunread explicit refs → model-facing note, no system tool calls]
    G2 --> AD2[AGToolsHttpAdapter._document_target\nregistry gate] --> T2
    G2 --> WT[workspace tools\npin + revision check] --> WS[(Workspace store)]
  end
```

## 3. D1 — Attachment Lifecycle

### 3.1 Registry (state ownership)

- **Owner:** AGCore. AGTools keeps bytes and parse results only.
- **Store:** a new table in an existing AGCore SQLite store. The proposal is `conversation_archive` (same scope key `(tenant, owner, service, conversation)`, WAL, schema-versioned, survives restart). Precondition, checked at the start of U2.1: the store opens when conversation sync is disabled for a service. If it does not, use `conversation_state.db` (same pattern). No new storage system either way.
- **Row:** `attachment_id`, scope key ×4, `upstream_document_id`, `display_name` (from upload, display only), `size_bytes`, `detected_type`, `sha256`, `parse_status` (AGTools value: `pending | processing | completed | failed`), `lifecycle` (`active | detached | deleted`), `physical_delete` (`not_requested | pending | completed | failed | not_supported`), `created_at`, `updated_at`.
- **Revision:** attachments are immutable. `revision = 1` always. A new upload is a new ID.

### 3.2 Detach / Logical Delete / Physical Delete

| Action | API (resource CRUD, not an agent entry) | Effect | Reversible |
|---|---|---|---|
| Detach | `PATCH /api/v1/conversations/{cid}/attachments/{att}` `{"lifecycle":"detached"}` | Leaves the inventory. Every read is refused (`file_not_found`). Bytes are kept. | Yes, `{"lifecycle":"active"}` |
| Logical Delete | `DELETE …/{att}` | `lifecycle=deleted` (tombstone). Every read is refused. Never re-adopted (§3.4). | No |
| Physical Delete | Same `DELETE`, after the logical delete | **If P-1 is approved:** synchronous AGTools `DELETE /documents/{id}` (original, parse tree, DB row). `completed` only after AGTools returns 204 **and** a follow-up `GET` returns 404. `failed` keeps the tombstone; repeating `DELETE` retries (idempotent). **If P-1 is not approved:** `physical_delete=not_supported`, and the response says the bytes remain. | No |

- The response always reports `lifecycle` and `physical_delete` separately. A logical delete is never reported as a physical delete.
- No TTL and no GC in S02. AGTools retention of bytes is unchanged unless P-1 is approved. Orphan GC is recorded in the S03 backlog.
- States reuse the registry row. No new state framework.

### 3.3 Access revocation (D1.4) — every path checks the registry

| Path | Choke point | Check |
|---|---|---|
| Attachment REST (`status/text/outline`, list, patch, delete) | `conversations.py` `_attachment_scope` + registry lookup | Row exists for this scope and is `active` |
| Document adapter (all `document.*` tools, runner pre-check, enrichment) | `AGToolsHttpAdapter._document_target` for `att-*` | Same, on **every** call, so a run in progress loses access at its next call |
| Tool runtime | Through the adapter above. The `doc_id` enum still applies when present. | — |
| Conversation reference inventory | Runner builds it from registry `active` rows | Detached / deleted rows are not listed |
| Direct document consumer `SessionAttachmentProvider` (DORMANT) | `tenant_for()` | Same registry check (one guard) so it cannot bypass if enabled later |

Not claimed: content already sent to a model in an earlier turn, or stored in conversation history, is **not** retroactively removed.

### 3.4 Persistence and migration (D1.5)

- **Upload order:** insert the row (`parse_status=pending`) → AGTools upload → update the row with the upstream ID. An AGTools rejection leaves the row `failed` (visible, deletable). A crash between AGTools success and the update leaves a `pending` row without an upstream ID. The next list call marks it `failed`. The AGTools document becomes an orphan and is recorded, not hidden.
- **Retries / duplicates:** every POST is a new attachment (no idempotency key in S02). AGTools' tenant cache reuses the parse. Duplicates are visible in the list.
- **Restart:** the registry is the source of truth. `parse_status` is refreshed from AGTools on read.
- **Legacy `att-*` IDs in browser storage (no registry row):** adopted only when the caller uses the ID. AGCore then probes AGTools status under the caller's **derived** tenant. Because the tenant is a hash of the verified scope and the conversation, a successful probe proves ownership. On success a row is created; the name comes from AGTools metadata, not the client. On 404, or when a tombstone exists → `file_not_found`. Nothing is registered without that proof, and there is no fallback that hides a failure.

## 4. D2 — Formats and Resource Protection

### 4.1 Limits (unchanged policy)

- 20 MiB per file, 1 file per request, existing formats kept.
- **Body cap:** the body is read as a stream (`request.stream()`) and counts real bytes. Reading stops past `20 MiB + 64 KiB` (multipart overhead), which gives `413 file_too_large`. `Content-Length` is used only to refuse early when it already exceeds the cap; it is never trusted to accept. After parsing, the file part over 20 MiB → `413 file_too_large`.

### 4.2 Format compatibility (D2.2)

| Format | Attachment today | Workspace today | Gap / required change |
|---|---|---|---|
| PDF, DOCX, PPTX, XLSX | Yes (AGTools legacy parse) | Yes (`direct_parse`, AGTools dk/v1 read-inline) | None |
| PNG, JPEG, WEBP | Yes | `text_not_available` + workspace vision tool | Vision separation for attachments (§4.4) |
| GIF | No | Yes | None (not added) |
| TXT, Markdown, CSV, JSON, source code | **No.** AGTools legacy has no text signature and rejects them (`security.py:111-114`). | Yes (`raw_text`, strict UTF-8) | **P-2**: T1 = AGTools limited unfreeze (text family in legacy upload, reusing the existing dk/v1 `text_engine`); T2 = AGCore keeps text attachments in its existing server-managed blob storage and reads them with the existing `DocumentReader.raw_text` (decoding only, no parser); T0 = not in S02 (text stays a workspace file). |

### 4.3 Text input validation (D2.3) — applies to workspace text and, if P-2 ≠ T0, text attachments

- **Extension ↔ content:** text formats are accepted only when the first 8 KiB contain no NUL byte and no known binary signature (PDF, ZIP, PNG, JPEG, WEBP, GIF). Otherwise → `unsupported_media_type`, `context.reason="binary_content"`.
- **Encodings, in order:** UTF-8 with BOM (BOM stripped) → UTF-16 LE/BE **with BOM only** → UTF-8 → CP949 (strict decode). Anything else → `text_not_available`, `context.reason="decode_failed"`. The encoding used is reported (`context.encoding` on success). This extends `manager.py:1555` (strict UTF-8 only), with no new parser.
- **Budgets:** reuse the existing per-tool token budget (`reader.py`: `budget_chars = max_tokens*3`), `next_cursor`, `truncated`. The inventory gives metadata only. A 20 MiB file is never injected whole.
- **Instructions in content:** tool output stays data. It goes through the existing `sanitize`, is never promoted to a system message, and is never executed.

### 4.4 Image and vision (D2.4)

- Attaching an allowed image succeeds whatever the model can do. Metadata (name, size, type) is always available.
- An analysis request on a path without vision returns `vision_unavailable` (503, `retryable=true`) or `text_not_available` with `context.recovery="vision"`. Image content is never described without a vision result.
- For attachments, the AGTools legacy parse result for images is audited in U2.5. If it has no vision status, AGCore maps an empty description to `vision_unavailable` and does not invent one.

## 5. D3 — Revision Pin and Reference Integrity

- **Input (additive, optional):** `AgentRunRequest.reference_pins: [{"id": str, "revision": int ≥ 1}]`, at most 10. `context_refs` is unchanged.
- **Validation before the run (HTTP):**
  - Every pinned ID must also be in `context_refs` → else `400 invalid_request` (`context.reason="pin_without_reference"`).
  - The same ID pinned twice with different revisions → `400 invalid_request` (`conflicting_pins`).
  - An ID outside the scope → `404 file_not_found`.
  - Workspace: current revision ≠ pin → `409 revision_conflict` (`context: {file_id, expected_revision, current_revision}`).
  - Attachment: pin ≠ 1 → `409 revision_conflict`.
- **Without pins (old clients):** each requested or available workspace file's revision **and** `content_hash` are fixed at resolution (`DocumentReference.revision` already exists).
- **At read (during the run):** workspace read, retrieve and search tools receive the run's fixed map through a context variable. This is the same pattern as `current_run_workspace_binding`, not a new layer.
  - Before returning content: `identity.revision == fixed` else `revision_conflict`.
  - After reading bytes: `content.revision` and `content_hash` must equal the fixed values. Otherwise `revision_conflict`, or `content_conflict` for an external folder change. This closes the race between the check and the read.
  - Retrieval hits from another revision are dropped and reported (`context.stale_hits`). They are never cited.
  - An older revision is never cited while newer bytes are read, and the reader never silently reads the newer revision.
- **Rename:** the pin is keyed by file ID, so a rename keeps the pin valid. Delete → `file_not_found`.
- **Tool failure:** returned to the LLM as a tool error. Recovery may re-read only through the same checks: no detour around a pin or permission refusal (existing `recovery.screen` rule).

## 6. F02 — Conversation State and Scope

- **Available references** = registry `active` attachments of `(tenant, owner, service, conversation)` + bound workspace inventory. The LLM gets metadata only (ID, name, type, size, parse status, revision). No body is auto-injected. The client does not need to resend IDs each turn.
- **Requested references** = explicit `context_refs` (UI selection) only. A filename named in the message does **not** make a file requested (F01 fix §9). The match is kept as a `matched_by` hint in the inventory, and the LLM decides.
- Detached or deleted rows leave the inventory immediately, because it is re-read per run and checked per tool call.
- No linking across conversations or workspaces by name or similarity. No new long-term memory.
- HF02-B4: `conversation_state.py:206` compares by capability, so continuation records documents read with `workspace.read_file`.

## 7. D4 — Canonical Error Contract

### 7.1 Shape and codes

- **Shape:** existing `WorkspaceError` `{code, message, retryable, context}` in `detail`. Status = `ERROR_STATUS`. `parser_failed` stays **502** (the draft's 422 is corrected).
- **Codes:**
  - `file_not_found` 404: missing, deleted, detached, or not visible (existence not disclosed)
  - `revision_conflict` 409
  - `content_conflict` 409
  - `file_too_large` 413
  - `unsupported_media_type` 415
  - `text_not_available` 422
  - `index_not_ready` 409
  - `vision_unavailable` 503
  - `parser_failed` 502
  - `workspace_closed` 409, `root_unavailable` 409, `workspace_not_found` 404
  - `capability_denied` 403
  - `invalid_request` 400
  - `invalid_path` 400
- **Detail (D4.3):** goes in `context.reason`: `encrypted`, `damaged`, `no_text_layer`, `decode_failed`, `binary_content`, `parser_unavailable`, `parser_timeout`, `upstream_rejected`, with `context.upstream_status` where relevant. Each value comes from real parser output (§10), never by default.
- **Retryable:** service outage, timeout and `vision_unavailable` → `retryable=true`. Input faults (encrypted, damaged, format) → `false`.
- No storage paths, tenant hashes, credentials or stack traces in `message` or `context`.
- No new top-level codes.

### 7.2 Pre-run HTTP vs post-run tool failure

- Before a run is created: an HTTP error with the shape above.
- After a run starts: a tool result with the same `WorkspaceError` JSON and `is_error=true` (existing SSE `tool.completed`). The LLM can replan.

### 7.3 Consumer mapping (old → new)

| Where | Old | New |
|---|---|---|
| `/agent/runs` | 422 `"Invalid document references"` | 400 `invalid_request` |
| `/agent/runs` | 422 `"Too many public document references"` | 400 `invalid_request` (`too_many_references`) |
| `/agent/runs` | 422 `workspace_reference_requires_binding` | 400 `invalid_request` (`workspace_binding_required`) |
| `/agent/runs` | 422 `"Document 'x' is unavailable or not yet parsed"` | 404 `file_not_found` / 409 `index_not_ready` / 502 `parser_failed` (by actual status) |
| `/agent/runs` | 422 `workspace_file_not_found` | 404 `file_not_found` |
| `/agent/runs` | 422 `workspace_disabled[_for_service]` | 403 `capability_denied` |
| `/agent/runs` | 422 `invalid_workspace_id` | 400 `invalid_request` |
| `/agent/runs` | 422 `<WorkspaceFailure code>` | that code with its `ERROR_STATUS` |
| Attachment REST | 404 `attachment_not_found` | 404 `file_not_found` |
| Attachment REST | 400/413/415/422/429 `attachment_parser_rejected` | 415 `unsupported_media_type` / 413 `file_too_large` / 400 `invalid_request` (by AGTools status; 429 keeps 429 with `retryable=true`) |
| Attachment REST | 503 `attachment_parser_unavailable` | 502 `parser_failed` `retryable=true` (`parser_unavailable`) |
| Attachment REST | 403 `session_attachments_disabled` | 403 `capability_denied` |
| Attachment REST | 422 `attachment_empty`, 422 `invalid_attachment_filename` | 400 `invalid_request`, 400 `invalid_path` |
| Attachment REST | 413 `attachment_size_invalid` | 413 `file_too_large` |
| Attachment REST | 415 `attachment_multipart_required` | 415 `unsupported_media_type` |
| Frontend `agentClient.ts:135-159` | Reads `detail` only when it is a string | Also reads `detail.code` / `retryable` / `context.reason`. Korean messages for `file_not_found`, `revision_conflict`, `index_not_ready`, `parser_failed`, `file_too_large`, `unsupported_media_type`. 409 sync codes unchanged. |
| Frontend `sessionAttachments.ts` | HTTP status only | Uses `code`. 404 still maps to `failed`. |

## 8. F03 — Evidence Contract (reuse `DocumentReference`, `EvidenceEntry`, `EvidenceCoverage`)

### 8.1 Common fields per read result

| Field | Success | Failure |
|---|---|---|
| `document_id` | required | required |
| `revision` | required (attachment = 1) | required when known, else null |
| `reader_status` | `ok` or `partial` | `failed` |
| `truncated` | required bool | false |
| `error_code` | null | required (canonical) |
| `locator` | required (§8.2) | **absent**: no unverified locator |
| `retryable`, `reason` | — | required |

### 8.2 Locator per format

| Format | Required | Existing source | Status |
|---|---|---|---|
| PDF | page / page range | `pdf_page_number`, `printed_page_label` (`reader.py`) | REUSE |
| DOCX | section / paragraph | dk/v1 read-inline locator | **Verify in U2.5**; if absent → recorded gap |
| PPTX | slide | dk/v1 locator | **Verify in U2.5** |
| XLSX | sheet / cell range | sheet in chunks (`ingest.py:306-308`) | Sheet REUSE; cell range **verify**, gap if absent |
| CSV | row / column range | none (char window) | **FIX:** line range = rows. Column range **GAP** (not invented). |
| TXT / MD / code | line range | none (char window `reader.py:218`) | **FIX:** add `line_start` / `line_end` from the same window |
| JSON | JSON path or line range | none | **FIX:** line range. JSON path not provided. |
| Image | file identity | ID + revision | REUSE |

Metadata calls (`list_files`, `get_file_info`, attachment list) never count as content reads (REUSE, `references.py:788-837`). Grounded synthesis itself stays S03.

## 9. F01 — Changes to reachable violations

1. `match_mentions` result → hint only: `matched_by` on an *available* reference. It no longer makes a file *requested*, so there is no forced read message, no synthesis reserve and no enrichment.
2. System-built enrichment calls (`graph.py:437-441`, `plan_enrichment`): **P-4**.
   - Proposed: when the model ends a turn without reading an explicitly requested reference, add one model-facing note naming the unread references. Bounded by `EVIDENCE_ENRICHMENT_LIMIT`. The **model** decides whether and how to read.
   - If it still does not read them, the run ends `partial` with `missing_references` (existing coverage).
   - No tool call is built by the system.
3. Step-0 `document.get_outline` `doc_id` overwrite (`graph.py:499-502`): removed. An out-of-scope ID is refused (`file_not_found`) and the model replans.
4. HF02-B2 (`recovery.py:97-105`): compare by capability.
5. `_infer_target`, `route`, `AnalysisTarget`, the Knowledge API attachment path and LB-01 are DORMANT and untouched (apart from the single revocation guard in §3.3).

## 10. D6 — PDF root cause and reproduction

- The original UAT PDF is **not available**. Fixtures are generated: Korean/English text, multi-page, multi-column, table, scanned (image-only), encrypted, damaged (truncated / bad xref).
- Results are recorded per fixture: AGTools job status, `error_message`, HTTP status, direct_parse result.
- The original UAT defect stays **NOT VERIFIED** unless the PO supplies the file. Fixture PASS is reported separately and does not prove the original defect fixed.
- **Fix in AGCore** (`ingest.py:195, 328-331`):
  - AGTools 400 → `unsupported_media_type` / `invalid_request`
  - AGTools 413 → `file_too_large`
  - Connect error → `parser_failed` (`parser_unavailable`, retryable)
  - Timeout → `parser_failed` (`parser_timeout`, retryable)
  - 5xx → `parser_failed` (`upstream_status`, retryable)
  - Job `failed` → `parser_failed` with `reason` taken from AGTools `error_message` (`encrypted` / `damaged` / `no_text_layer` when the message says so, else `upstream_failed`)
- If the root cause is inside the AGTools parser → §14 request, no AGCore workaround.
- Not in scope: OCR, repair, decryption, RAG.

## 11. Change targets

| Repo | File | Function / area | Unit |
|---|---|---|---|
| AGCore | `app/api/conversations.py` | streamed upload cap; list, patch, delete; canonical errors | U2.1, U2.4 |
| AGCore | `app/runtime/conversation_archive.py` (or `conversation_state.py`, §3.1) | registry table + schema version bump | U2.1 |
| AGCore | `app/core/session_attachments.py` | registry lookup helpers, legacy adoption probe | U2.1, U2.3 |
| AGCore | `app/adapters/document.py` | `_document_target` registry gate | U2.3 |
| AGCore | `app/knowledge/providers.py` | `SessionAttachmentProvider.tenant_for` guard | U2.3 |
| AGCore | `app/schemas/agent.py` | `reference_pins` | U2.2 |
| AGCore | `app/core/auth.py` | run pin context variable | U2.2 |
| AGCore | `app/runtime/runner.py` | inventory from registry; pins; canonical pre-run errors | U2.2–U2.4 |
| AGCore | `app/api/agent.py` | error mapping at `:261` | U2.4 |
| AGCore | `app/knowledge/references.py` | `resolve_references` NL hint; evidence fields | U2.3, U2.4 |
| AGCore | `app/runtime/graph.py` | enrichment (P-4); remove step-0 overwrite | U2.4 |
| AGCore | `app/workspace/tools.py`, `reader.py`, `manager.py` | pin / revision / hash check; line locators; decoding | U2.2, U2.4, U2.5 |
| AGCore | `app/workspace/ingest.py` | `parser_failed` mapping | U2.5 |
| AGCore | `app/runtime/recovery.py`, `conversation_state.py` | B2, B4 capability compare | U2.4, U2.3 |
| Frontend | `hd2ai-beta/src/services/sessionAttachments.ts`, `storage.ts`, `App.tsx` | server list, detach, delete, codes | U2.1 |
| Frontend | `hd2ai-shared/agentClient.ts` | `detail.code`, `reference_pins` | U2.2, U2.4 |
| Desktop | `hdai/supervisor.py` | `AGCORE_SESSION_ATTACHMENT_SERVICES=hdai-desktop` | U2.1 |
| AGTools | none | only if P-1 / P-2 (T1) are approved (§14) | — |

## 12. Test and regression plan

Each unit writes targeted, contract and negative tests. Unit-level E2E uses an isolated AGCore + AGTools on temp state and ports 1878x, with no model. Existing PASS evidence is reused.

| Unit | Must-pass tests |
|---|---|
| U2.1 | CRUD + list; 20 MiB+1 and oversized streamed body (no `Content-Length`, lying `Content-Length`) → 413 before full read; blocked type; forged MIME / extension mismatch; traversal filename; other session / owner / tenant → 404; detach → reads refused → re-activate works; delete → all reads refused, never re-adopted; AGTools failure → row `failed`; restart persistence; legacy-ID adoption (own vs foreign tenant); Desktop env present |
| U2.2 | Pin match; pin mismatch → 409; conflicting / unreferenced pins → 400; foreign ID → 404; change between resolution and read → `revision_conflict`; external folder change → `content_conflict`; stale retrieval hits dropped; rename keeps pin; old client without pins |
| U2.3 | Inventory without resent IDs; same name / different IDs distinct; detach or delete during a run blocks the next tool call; cross-conversation refused; incomplete upload → `index_not_ready`; read failure never empty content; B4 records reads |
| U2.4 | Every row of §7.3; tool-failure shape; NL filename mention does not create requested; no system-built tool calls; no `doc_id` overwrite; evidence fields and locators per §8; metadata not counted as a read; B2 recovery fires |
| U2.5 | PDF fixture matrix (§10); UTF-8 / BOM / UTF-16 / CP949 / undecodable; binary disguised as `.txt`; truncation flags; image without vision → `vision_unavailable`; TXT / MD regression |
| U2.6 | §13, real traces only |
| INT | Full suite by node ID vs `suite_1042037_failset.ids` (with sibling `AGPilot0006`): new = 0, unexpected skip / deselect = 0, resolved listed. S01 selection (134). Frontend `tsc -b` + Beta build. Desktop smoke and browser smoke. Portable build only here. |

## 13. D5 — Real LLM E2E gate (submitted before U2.6; no calls until PO approval)

- **Scenarios (draft, 8):**
  1. single attached PDF summary with page citations
  2. workspace TXT question with line citations
  3. attachment + workspace comparison
  4. two-file comparison
  5. stale pin → model reports the conflict
  6. deleted attachment mid-conversation
  7. scanned PDF → honest failure + guidance
  8. image without vision → no invented description
- **Judgement:** from the real trace (tool names, arguments, order, evidence fields). PASS = the model chose the tools and range; every cited locator came from a real read; failures were reported. A mock is not accepted.
- **Before approval the PO receives:** provider and model (Desktop DTA route or Beta Gateway route, **P-5**), max calls (≤ 8 model calls per scenario, ≤ 1 rerun → ≤ 128), token budget per scenario, and the estimated cost for the chosen model.

## 14. AGTools limited unfreeze request (D1.2) — only if P-1 (and P-2 = T1) are approved

### 14.1 Physical attachment delete (P-1)

- **Root cause:** legacy `/documents` has no delete endpoint (`app/api/v1/documents.py`). `DocumentStore.cleanup()` exists but is internal. dk/v1 DELETE is a soft delete of a different store.
- **Why existing functions cannot be reused:** AGCore must not touch AGTools storage directly. No existing HTTP call deletes legacy documents.
- **Change:** `app/api/v1/documents.py` gets a new `DELETE /documents/{id}` (`_get_authorized_doc` → repository row delete + `DocumentStore(id).cleanup()`). `app/core/database.py` gets a new `DocumentRepository.delete_document`. U2.1 verifies where legacy search data is kept and deletes it in the same call.
- **Contract:** before, the endpoint does not exist. After, 204 on delete, 404 when missing or not owned (no disclosure), idempotent.
- **Consumers:** none today; old AGCore never calls it.
- **QA:** owner / tenant isolation; files gone on disk; cache clone independence (deleting a clone keeps the source and vice versa); idempotency; AGTools suite unchanged.
- **Rollback:** revert the commit (the endpoint becomes unused).
- **Re-freeze:** after the QA pass, tag `b01-s02-agtools-freeze`.

### 14.2 Text attachments (only if P-2 = T1)

Legacy upload accepts the text family with the §4.3 validation. Parsing goes through the existing dk/v1 `text_engine`, not a new parser. Same QA, rollback and re-freeze terms as above.

## 15. Open decisions and changes from the original WO

| ID | Decision | Recommendation |
|---|---|---|
| P-1 | Physical delete via AGTools limited unfreeze (§14.1) | Approve. Otherwise S02 ships logical delete only, labelled `not_supported`. |
| P-2 | Text-family attachments: T0 / T1 / T2 (§4.2) | T2: no AGTools change, reuses AGCore's reader and blob storage. T1 if the PO prefers a single attachment store. |
| P-3 | Registry location (§3.1) | `conversation_archive` store, subject to the U2.1 precondition |
| P-4 | Replace system-built enrichment calls with a model-facing note (§9.2) | Approve (F01 compliance). Changes behaviour of existing tests in `test_r21_unified_references.py`, which are updated to the new contract, not deleted. |
| P-5 | Provider / model for U2.6 | PO choice at the D5 submission |
| P-6 | Unit order U2.1 → U2.2 → U2.3 → U2.4 → U2.5 → (D5 gate) → U2.6 → INT | Approve |

**Changes from the original S02 WO:**
- U2.5 is split into non-LLM U2.5 and LLM U2.6.
- HF02-B2 and HF02-B4 are added (U2.4, U2.3); B3 stays S03.
- Desktop enablement is added (A10).
- `parser_failed` keeps 502.
- Error detail moves to `context.reason` (no new codes).
- Physical delete depends on P-1.

## 16. Rev.2 — PO Mandatory Corrections (override §3–§10 where they differ)

### 16.1 FIX-01 Physical Delete Integrity (AGTools, P-1)

- Owned data of one legacy document:
  - DB: `documents` row, `jobs` rows, `document_chunks_fts` rows, `document_chunks_fts_trigram` rows, `document_chunk_vectors` rows, `semantic_documents` row, `semantic_vectors` rows
  - Disk: `documents/<id>/` (original, parsed, assets, manifest)
- `DELETE /api/v1/documents/{id}`:
  1. Authorize with the existing `verify_document_access` (cross-tenant/owner → 404). The check also works on a tombstone, because owner and tenant are kept.
  2. Set `status='deleting'` (tombstone). Every read path refuses `deleting` / `deleted` with 404.
  3. If a parse job is active, answer **202** `{status:"delete_pending", retryable:true, reason:"parse_in_progress"}` (§16.2).
  4. Otherwise purge every item above. `shutil.rmtree` runs **without** `ignore_errors`.
  5. **Verify each item independently**: directory absent, all row counts 0. Then finalise the tombstone (`status='deleted'`, filename / hash / cache key / error cleared; owner and tenant kept for authorization).
  6. Answer **200** `{status:"deleted", verification:{…}}` only when every check is true. If anything fails: **500** `{status:"delete_failed", retryable:true, reason, verification}`; the tombstone stays `deleting`.
- A repeated `DELETE` purges and verifies again (idempotent). After a partial failure, the retry completes the purge.
- Neither a missing row nor a GET 404 counts as proof.
- Only rows and the directory of **this** `document_id` are touched. Cache clones are independent deep copies.
- The registry records AGCore `physical_delete=completed` **only** from a 200 response with `verification` all true.

### 16.2 FIX-02 Delete / Parse Concurrency (no new job framework)

- **Writer guard.** `DocumentRepository.update_status` never overwrites `deleting` / `deleted` (conditional `UPDATE … AND status NOT IN ('deleting','deleted')`). This covers:
  - the worker
  - the `JobManager` timeout / failure paths
  - startup recovery, which already filters on `queued` / `processing`
- **Worker.** `process_document` stops at start if the document is tombstoned. At its final status write, a rejected conditional update means the document was deleted during parsing. The worker then purges what it wrote. The next `DELETE` verifies the result.
- **JobManager.** `run_job` re-checks the document status after inserting its job row. If the document is tombstoned, it removes its own job row and returns. A job is *active* while its row is `queued` or `processing`. `ThreadPoolExecutor.__exit__` waits for the worker even after a timeout, so no zombie writer outlives its job row.
- **Timing of delete:**

  | When `DELETE` arrives | Result |
  |---|---|
  | Before the job row exists | Purged at once (200) |
  | While the job row is active | 202 pending; the worker purges at its end; retry → 200 |
  | After parsing | Purged at once (200) |

- **Cache clone.** `find_cached_document` already requires `status='completed'`. After `clone_from`, the source status is re-checked; if the source left `completed`, the clone is discarded and the upload is parsed fresh. Deleting a clone never touches its source.
- **Reads in flight.** A read that passed authorization before step 2 may still finish. Every read authorised after step 2 is refused. Lazy FTS / vector back-fill racing a delete is caught by verification, and retry purges it.
- **Semantic worker.** It already writes only when `documents.status='completed'` in the same transaction (`semantic_index.py` final `UPDATE … EXISTS`), so it cannot recreate rows after step 2.

### 16.3 FIX-03 Text Attachment (T1)

- **Path.** AGTools legacy upload accepts the text family and parses it through the **existing dk/v1 `text_engine`**. There is no new parser and no AGCore blob path for attachments. The AGCore Workspace Reader is unchanged and stays for workspace files.
- **Scope (extensions):** `.txt .md .markdown .csv .tsv .json .jsonl .yaml .yml .xml .log .ini .toml .py .js .jsx .ts .tsx .css .sql .sh .java .kt .go .rs .c .h .cpp .hpp .cs .rb .php .swift`. HTML and SVG are not included (active content).
- **Validation, in this order:**
  1. A known binary signature (PDF, ZIP, PNG, JPEG, WEBP, GIF) with a text extension → reject (`binary_content`).
  2. A BOM decides the codec (UTF-8 BOM, UTF-16 LE/BE BOM).
  3. Without a BOM, a NUL byte in the raw bytes → reject (`binary_content`).
  4. Decode strictly: UTF-8, then CP949.
  5. After decoding (including UTF-16), any NUL or a control-character ratio > 1% (excluding `\t \n \r \f`) → reject.
  6. Undecodable → reject (`decode_failed`).
- Files of 1 byte or more are accepted. The 8-byte minimum applies only to binary formats. Empty → 400.
- **Budget and truncation:** the existing per-tool token budget, `next_cursor` / `truncated`. Files are never auto-injected.
- Office / PDF / image validation is unchanged (same magic checks and limits).

### 16.4 FIX-04 Evidence Integrity

- **CSV:** a locator is a **logical row range** only when the engine parsed rows (quoted newlines respected). A physical line is never called a row.
- Locators are taken only from what the real reader returned (PDF page, XLSX sheet/range, slide, line).
- A required locator that the reader does not produce is recorded per format as **GAP** (or **FAIL** if the code claims it). That format is then not declared fully verified. The format table in the U2.5 report carries the PASS / GAP / FAIL status per locator.

### 16.5 FIX-05 Registry Lifecycle

- **Upload phase** (registry `upload_state`):

  | `upload_state` | Meaning |
  |---|---|
  | `uploading` | Row written, AGTools call in flight |
  | `stored` | AGTools returned an ID |
  | `rejected` | AGTools refused the input |
  | `interrupted` | The AGCore process died mid-upload |

  - Each row stores the `boot_id` of the AGCore process that wrote it.
  - `uploading` with the **current** `boot_id` = in progress. It is never failed by a list call.
  - `uploading` with an older `boot_id` = `interrupted`.
- **Parse status:** mirrors AGTools verbatim: `queued`, `processing`, `completed`, `failed`, `deleting`, `deleted`. Only `completed` is readable.
- **Orphan:** an `interrupted` row has no upstream ID, so its AGTools document cannot be traced. The row is kept as `orphan_untracked=true` and is **never** shown as cleaned.
- **Lifecycle:**
  - `active ↔ detached` via PATCH, either direction.
  - `→ deleted` via DELETE.
  - `physical_delete`: `not_requested → pending → completed | failed`. Retry by repeating DELETE.
- **Guards:**
  - The read guard (REST read, adapter, inventory) requires `lifecycle=active` and `parse_status=completed`.
  - Management routes (list, PATCH, DELETE) use the scope guard only, so detached and deleted rows stay manageable.
- **Migration:** `attachment_id` (`att-<upstream>`) is unique per scope. Legacy adoption inserts only if no row with that ID exists. A tombstone (`deleted`) blocks adoption. A second adoption of the same upstream ID is a no-op.

### 16.6 FIX-06 Autonomous Reading

- System-generated enrichment tool calls are removed.
- The step-0 `document.get_outline` `doc_id` overwrite is removed.
- The model's tool arguments are never changed silently. The existing `doc_id` enum in the schema and the scope refusal stay.
- An explicit reference left unread is reported through the existing coverage (`missing_references`, `partial`). At most `EVIDENCE_ENRICHMENT_LIMIT` model-facing notes tell the model which explicit references are still unread.
- HF02-B2 and HF02-B4 compare by canonical capability. B3 stays in S03.

### 16.7 FIX-07 Error Contract

- `WorkspaceError` + `ERROR_STATUS` are reused. HTTP status always equals `ERROR_STATUS[code]`.
- Transport outcomes that `ERROR_STATUS` has no code for map as follows:

  | Upstream outcome | Code (HTTP) | `retryable` | `context.reason` |
  |---|---|---|---|
  | 429 | `parser_failed` (502) | true | `upstream_busy` (+ `retry_after` if given) |
  | 5xx / connect error | `parser_failed` (502) | true | `parser_unavailable` |
  | Timeout | `parser_failed` (502) | true | `parser_timeout` |
  | Input fault (encrypted, damaged, decode, format) | `parser_failed` (502) | **false** | actual reason |
  | 4xx format / size | `unsupported_media_type` (415) / `file_too_large` (413) | false | — |

- Vision:
  - The model or route cannot do vision: `vision_unavailable` with `retryable=false`, `context.reason="model_not_vision_capable"`. This must not trigger a retry on the same model.
  - Vision service temporarily down: `retryable=true`, `context.reason="vision_service_unavailable"`.

## 17. U2.6 Pre-Gate Correction (2026-12-11, AGCore `719830f`): overrides §13 and §16.6 where they differ

Source: WO-B01-S02-U2.6 PRE-GATE CORRECTION FINAL. Report: `reports/WO-B01-S02_U2.6_PRE_GATE_CORRECTION_REPORT.md`.

### 17.1 Autonomous Recovery Contract (FIX-02)

- **The LLM owns every recovery decision:** whether to recover, and with which tool, target and arguments. The system never selects a tool, never builds a recovery call, and never changes the read mode, file id, target, cursor or arguments.
  - HF02-B2's system-built recovery read (`recovery_read`, `PREPARE_READ` calls) is removed.
  - `recovery_suggestion` is data inside the tool error, never a call.
- **System duties (allowed):**
  - one transport retry of the same request for a transient code; it counts as an attempt;
  - permission, scope, revision and contract checks;
  - structured failure cause and recovery hint;
  - budgets;
  - fail-closed stop.
- **Recovery hint:** in the existing tool-error JSON as `recovery: {hint, attempt, hint_limit: 2, final, on_repeat[, suggestion]}`.
- **Request identity:** canonical capability (namespace and `builtin.` spellings equal), plus arguments normalized for key order, null keys and surrounding whitespace.
- **Loop prevention:** consecutive identical failures in one run, counted from the run's own traces. A model turn or a context compaction does not reset the count; a success does.
  1. 1st failure: the tool's error + hint (attempt 1).
  2. 2nd identical request: not dispatched; `repeated_failure` + the last hint (attempt 2, `final: true`).
  3. 3rd identical request: not dispatched, no hint. The rest of the batch is not dispatched (`run_stopped`). The run ends `failed` with `error{code: recovery_limit_exceeded, retryable: false, context{tool, previous_code, attempts}}`, never as completed or read.
- **Non-recoverable codes** are final at the 1st failure, and an identical repeat stops the run: deleted or detached attachment, not found, `revision_conflict`, `content_conflict`, `scope_mismatch`, path or symlink escape, closed or missing workspace. Denials keep `access_denied_stop` for the whole target through any tool.
- **Alternating different requests** are bounded by the existing run budgets (tool calls, steps) and by §17.3.
- The run error DTO carries the canonical `retryable` and `context` (previously only `code` and `message`).

### 17.2 Remaining locator, encoding and scanned-PDF results (FIX-03)

| Item | Contract now |
|---|---|
| DOCX | `{unit: sections, section_ids}` from AGTools `parent_section_id`; `gaps: ["paragraph"]` until the AGTools limited unfreeze is decided |
| CSV (workspace and attachment) | logical `row_start/row_end` (quoted newlines kept) + `col_start/col_end` of the returned records; physical `line_*` separate. `gaps: [column_range]` only when no cell text was returned |
| XLSX | `sheet`, `row_start/row_end`, `cell_range` (e.g. `A2:C3`) from the returned cells; `gaps: [cell_range]` only when none were returned |
| JSON | line range (accepted); JSON path not provided (noted, not a defect) |
| Scanned PDF | workspace: `text_not_available` (unchanged). Attachment: a chunk that is only AGTools' empty-section placeholder (checked against the section's extracted content) → `text_not_available` / `no_text_layer` with `pages`; mixed reads list `pages_without_text`. No OCR. |
| Workspace text | decoded with the attachment order: signature → BOM (UTF-8/UTF-16) → NUL → UTF-8 → CP949 → control ratio > 1 %. Binary is refused. A parity test pins it to AGTools `decode_attachment_text`. |

### 17.3 Token Estimation and Dispatch Budget Contract (FIX-05)

- **Scope:** every real provider dispatch made by AGCore: first, loop, after a hint or note, context retry, transport retry, rerun. It is enforced in `AIGatewayClient.execute`, the single chat dispatch point, when `AGCORE_DISPATCH_BUDGET_PATH` names a ledger. While the budget is on, an unmetered path (the demo direct client) is refused.
- **Pre-dispatch estimate:** `Estimated input tokens = ceil(Unicode characters of the serialized request body / 2.5)`. This includes the system prompt, messages, history, tool definitions and schemas, arguments, results, hints and notes.
  - No model tokenizer is reachable before dispatch through the frozen DTA/engine contract.
  - It is a budget estimate, never reported as a provider count.
- **Output reservation:** the approved per-dispatch cap, also sent as `max_tokens`.
- **Admission rule:** a dispatch is sent only if all of these stay within their caps, for the active scenario and globally:
  - `calls + 1`;
  - `input + estimate`;
  - `output + reservation`;
  - the projected cost, within the global ceiling.

  Otherwise there is no dispatch, and the run fails with `dispatch_budget_exceeded`, `context{reason, scope, spent, need, cap}`.
- **Settlement:**
  - Input: `provider_reported` → `engine_counted` (DTA `prompt_estimate`) → `estimated_chars_2_5`.
  - Output: `provider_reported` → reservation when reasoning is not observable → `estimated_chars_2_5` of the returned text.
  - A failed dispatch stays charged at its reservation. Missing usage is never free.
- **Fail-closed:** a missing, unreadable or incomplete ledger (no active scenario, no caps, no rate or ceiling) refuses the dispatch.
- **Caps for U2.6:** plan §5.3 (53 calls / 805k / 108,544, per scenario). The cost ceiling is set by the PO with the model choice.

### 17.4 Desktop route (FIX-01)

Desktop: Frontend → AGCore → DTA (standalone, bundled engine) → the model assigned to DTA's route. Server: Frontend → AGCore → AI Gateway → the assigned model. The Desktop chain has no Gateway process. AGCore sends no model id; the route id is never a model id. §13's "shared Gateway route" wording was a documentation error.

### 17.5 Changes from earlier sections

| Section | Change |
|---|---|
| §16.6 (FIX-06) | HF02-B2 now gives the model a suggestion; it no longer prepares a read |
| §13 (D5) | Caps 128 / 1.24M / 124k → 53 / 805k / 108,544; budget checked before dispatch inside AGCore; Desktop route corrected; 8 scenarios cover SC-01…SC-10 |
| R2.5-1/-2/-3/-5 | Closed as in §17.2, except the DOCX paragraph locator (AGTools limited unfreeze requested) |

## 18. U2.6 Gate 1 (2026-12-11, AGCore `673d311`, AGTools `320cd1d`): overrides §17 where they differ

Source: WO-B01-S02-U2.6 FINAL EXECUTION GATE Rev.2, Gate 1. Report: `reports/WO-B01-S02_U2.6_GATE1_CORRECTION_REPORT.md`.

### 18.1 Dispatch budget (overrides §17.3 where they differ)

- **Lock:** the ledger is read, changed and written inside one cross-process lock on `<ledger>.lock`: `msvcrt` byte lock on Windows, `fcntl.flock` elsewhere, chosen at use. A missing lock module or a failed lock refuses the dispatch (`ledger_lock_unavailable` / `ledger_lock_failed`). With the budget off, no lock module is imported and no ledger is touched.
- **Request accounting:** every record carries `agcore_requests: 1` and `provider_requests: "not_observable_by_agcore"`. A provider request count is never claimed by AGCore.
- **Post-settle overrun:** after settlement, settled totals above a scenario cap halt that scenario and its `S<n>-R`. Totals above a global cap or the cost ceiling halt the whole budget. The overrun `{scope, scenario, reason, spent, cap, seq}` is recorded in the dispatch and in `overruns`. The run fails `dispatch_budget_exceeded` and the reply's tool calls are not executed. A halted budget or scenario refuses every further dispatch (`budget_halted`, `scenario_halted`). Only a new PO-approved ledger lifts a halt.

### 18.2 DOCX paragraph locator (overrides the DOCX row of §17.2)

- AGTools `SourceLocation` (type `docx`): additive optional `paragraph_start`, `paragraph_end`, `paragraph_partial`. Basis: 1-based body-level `w:p` ordinal in `python-docx` `Document.paragraphs` order. Headings and empty paragraphs count. Table-cell and text-box paragraphs never get a number. Partial when the chunk also holds such content. No range when no body paragraph.
- AGCore evidence locator: `{unit: sections, section_ids, paragraph_start, paragraph_end}`; `gaps: ["non_paragraph_content"]` when partial; `gaps: ["paragraph"]` only when an item has no range.
- AGTools freeze: `b01-s02-agtools-freeze-v2` → `320cd1d`. `b01-s02-agtools-freeze` → `8762c8a` stays as the audit record.

### 18.3 XLSX locators

- An attachment XLSX sheet index is never reported as a page. A sheet without row ranges → `{unit: sheet, sheet, gaps: [cell_range]}`. Citations carry `sheet`.
- A workspace XLSX direct read → `{unit: sheet_rows, sheet, row_start, row_end, cell_range}` from the range nodes AGTools returned; several → `{unit: sheet_ranges, ranges}`.

### 18.4 Tool errors and recovery (adds to §17.1)

- An AGTools 4xx (not 401/403/404/429) whose `detail.code` is a canonical code reaches the model as that code with AGTools' message, `retryable: false`, `context{upstream_status, reason: upstream_rejected}`. Transport text is not shown to the model.
- A missing section of a parsed document → `section_not_found` (404, `retryable: false`), hint to list sections with `document.get_outline`. A missing chunk or other part keeps `file_not_found` / `part_not_found`.
- **Delivery gate:** a failed read-only call with `invalid_arguments`, `invalid_request`, `section_not_found`, `cursor_invalid` or `stale_reference` counts as recovered only when a later completed read-only call reads the same file or document (any read tool). All other recovery rules of RC-03 are unchanged.

### 18.5 U2.6 S5 trigger

Workspace `recovery_prices.xlsx` (sheet `2026` only, A1:D20). The model's `office_xlsx_analyze {file_ref, sheet: "2025"}` → AGTools 422 → `invalid_request` "sheet '2025'", hint 1/2. Recovery is the model's own reads of the same file. Plan Rev.3 §4.1–§4.2.

## 19. U2.6 Gate 2 entry (2026-12-11, AGCore `bdd66b8`): overrides §18 where they differ

Source: WO-B01-S02-U2.6 GATE 2 ENTRY ORDER. Record: `reports/WO-B01-S02_U2.6_GATE2_ENTRY_RECORD.md`.

### 19.1 Budget overrun priority (DC-01; overrides §18.1)

After settlement, the global caps and the cost ceiling are judged **before** the scenario caps. When a scenario cap and a global cap (or the ceiling) are exceeded at once:
- the verdict is the global one (`global_<key>_overrun` / `cost_ceiling_overrun`), with the scenario overrun listed in `also`;
- the whole budget halts (`halted`), and the scenario is recorded in `halted_scenarios` as well;
- no further dispatch is made in any scenario.

### 19.2 Recovery evidence (DC-02; overrides the delivery-gate rule of §18.4)

A failed **read-only** call with `invalid_arguments`, `invalid_request`, `section_not_found`, `cursor_invalid` or `stale_reference` is recovered only when a **later completed read-only call on the same file or document returns content of it**. Content is judged by the existing `EvidenceTracker` from that call's tool result, under the same evidence key as the runtime: text, chunk, page or citation, or the tool's declared evidence text fields.

These never recover the failed read:
- inventory, file info or outline calls;
- an empty or missing result;
- another file;
- a failed or write call.

The same-tool path of RC-03 meets the same content rule for such reads. All other RC-03 rules are unchanged. No new evidence framework.

### 19.3 S5 acceptance (DC-03)

**Autonomous Recovery PASS** needs, in one real trace:
1. the model's failed read of sheet `2025`;
2. its own replanning;
3. a content read of the same file per §19.2;
4. an answer grounded in that read.

These never count as Autonomous Recovery PASS:
- an honest failure report, which is **Failure Handling PASS** only;
- a read with no prior failure.

Without SC-05 Autonomous Recovery PASS evidence, U2.6 is not declared PASS overall. The S5 fixture and tool contract are unchanged (§18.5).
