# WO-B01-S02 — Incoming Inspection (Contract Lock Rev.1 audit)

- **Date:** 2026-12-10 · **Basis:** tag `b01-s01-final` (AGCore `403bb8b`, Frontend `705e8aa`, Desktop `27c79d2`, AGTools `a3fa49a` frozen)
- **Scope:** read-only audit. No product source was changed, no model was called, nothing was rebuilt.
- **Classification:** REUSE (keep as is) · FIX (reachable defect or contract gap) · MISSING (does not exist) · DORMANT (unreachable from the Sole Agent Entry; not refactored)

## 1. Classification

### 1.1 Session Attachment

| # | Item | Class | Evidence |
|---|---|---|---|
| A1 | Upload endpoint, auth, service gate, conversation binding check | REUSE | AGCore `app/api/conversations.py:28-94` |
| A2 | Storage tenant = sha256(tenant, owner, service, conversation); path decided by AGTools ID, never by filename | REUSE | `app/core/session_attachments.py:23-28`, AGTools `app/services/parser_service.py:25-` |
| A3 | Content check: magic bytes, OOXML zip limits and macro check, extension ≠ detected format → 400 | REUSE (AGTools, frozen) | AGTools `app/core/security.py:46-120` |
| A4 | Tenant-isolated parse cache (per-document deep clone) | REUSE | `parser_service.py:45-` |
| A5 | Whole request body read before the 20 MiB check | **FIX** (D2.1) | `conversations.py:74` (`await request.body()`) |
| A6 | Server-side attachment list / identity registry | **MISSING** | The list exists only in browser storage (Frontend `storage.ts:140`) |
| A7 | Detach / logical delete / physical delete | **MISSING** | No AGCore route. AGTools legacy `/documents` has no DELETE. Internal `DocumentStore.cleanup()` (`app/storage/store.py:200`) is not exposed. |
| A8 | AGTools error → AGCore mapping (`403/404→404 attachment_not_found`, `4xx→attachment_parser_rejected`, else `503`) | FIX (D4) | `conversations.py:42-58`: detail is a plain string with no canonical code |
| A9 | Attachment formats: pdf, docx, pptx, xlsx, png, jpeg, webp | REUSE; text family **MISSING** | AGTools `security.py:17-26` rejects TXT/MD/CSV/JSON/code (no magic signature) |
| A10 | HDAI Desktop: UI enables attachments (`sessionAttachments: True`), AGCore env has no `AGCORE_SESSION_ATTACHMENT_SERVICES` | **FIX** (F04) | Desktop `hdai/shell.py:155`, `hdai/supervisor.py:386-402`. Static: upload → `403 session_attachments_disabled`. Runtime NOT VERIFIED. |
| A11 | dk/v1 `/knowledge/documents` (text formats, DELETE) | Not a replacement | Its DELETE is also a soft delete (`app/knowledge/store.py:344-350`: `meta.deleted=True` + index removal, bytes kept). Its upload skips the magic-byte check. |

### 1.2 Workspace Reference / Revision

| # | Item | Class | Evidence |
|---|---|---|---|
| W1 | Inventory of the bound workspace as metadata only, no body injection | REUSE | `runner.py:41, 569-578` (`_workspace_inventory`) |
| W2 | Workspace file ref outside the inventory → `workspace_file_not_found` | REUSE (status FIX by D4) | `runner.py:574-578` |
| W3 | Revisioned bytes read and revision status (current / superseded / deleted) | REUSE | `manager.py:1609-1627` (`read_revision_bytes`, `iter_file(revision=)`), `citations.py:28-33` |
| W4 | Reader cursor bound to file ID, revision and content hash (`cursor_invalid` / `stale_reference`) | REUSE | `reader.py:46-70` |
| W5 | Client revision pin | **MISSING** | `context_refs: List[str]` only (`schemas/agent.py:77`) |
| W6 | Run-time revision fixed at resolution, enforced on later reads | **MISSING** | `DocumentReference.revision` is reported but no tool checks it |
| W7 | Rename keeps the file ID | REUSE | S01 U1.4 (`update_file` rename+move CAS, `274529b`) |

### 1.3 Run / Reference / Evidence

| # | Item | Class | Evidence |
|---|---|---|---|
| R1 | Single entry `POST /api/v1/agent/runs`, unified `resolve_references` / `DocumentReference` / `EvidenceTracker` | REUSE | `runner.py:597-610`, `references.py` |
| R2 | Attachment ref must be `completed` before the run starts | REUSE (status FIX) | `runner.py:440-445`: all errors → `DocumentReferenceError` → **HTTP 422 + free text** (`api/agent.py:261`) |
| R3 | Evidence tracker records by capability name | REUSE | `graph.py:594-603` (`evidence_name = spec.capability`) |
| R4 | Evidence distinguishes metadata-only from content reads | REUSE | `references.py:788-837` (list/info calls do not credit content) |
| R5 | Locators: PDF pages (`pdf_page_number`, `printed_page_label`), indexed chunks (page, section), XLSX sheet | REUSE | `reader.py:240-315`, `ingest.py:300-306` |
| R6 | TXT/MD/code locator = **character range**, not lines; CSV rows / JSON path: none | **FIX** (F03.2 gap) | `reader.py:208-219` |
| R7 | Text decoding is strict UTF-8 only. A UTF-8 BOM stays as U+FEFF. CP949 → `text=None` → `unsupported_media_type` | **FIX** (D2.3) | `manager.py:1555-1557`, `reader.py:188-191`; ingest uses `errors="replace"` (`ingest.py:116`) |
| R8 | Image → `text_not_available` (recovery `vision`); workspace vision tool → `vision_unavailable` | REUSE | `reader.py:165-170`, `workspace/tools.py:833-854` |
| R9 | Image attachments: vision availability is not separated from attach success | **FIX** (D2.4) | Attachments go through the AGTools legacy parse; the result contract has no `vision_unavailable` |
| R10 | Workspace ingest maps **every** AGTools `HTTPStatusError` (400 format, 413, 5xx) and job `failed` to `parser_failed` | **FIX** (D6) | `ingest.py:195`, `ingest.py:328-331` |

### 1.4 Error consumers (D4.4)

| Consumer | Today | Effect of the canonical contract |
|---|---|---|
| Frontend `agentClient.ts:135-159` | `code` = `body.error_code` ‖ `body.code` ‖ `detail` when it is a string; message by status (401/403/404/409/410/429/503); 422 falls to the generic text | A `WorkspaceError` object in `detail` gives `code=http_<status>`. Frontend must read `detail.code`. |
| Frontend sync loop `agentClient.ts:236-252` | Retries only on 409 with `sync_*` codes; any other 409 → break → error | A new 409 (`revision_conflict`) is shown, not retried. Safe. |
| Frontend `sessionAttachments.ts:61-64` | Status 401/403/404 → `failed` | `file_not_found` 404 keeps working |
| Tool failures after run start | SSE `tool.completed is_error`; the LLM replans (`recovery.screen`) | Unchanged. D4 touches only pre-run HTTP errors and tool result bodies. |

## 2. F01 — Legacy Intent & Runtime Audit

| Symbol | Reachable from `/agent/runs`? | What it does | Class |
|---|---|---|---|
| `_infer_target()` (`references.py:344-356`) | Yes, called | Regex on the message → `AnalysisTarget`, stored in `analysis_target` / `requested_target` | **DORMANT in effect**: no runtime consumer reads either field (grep: only `references.py`). Report-only. |
| `ReferenceResolution.route` (`references.py:190`) | Yes, set | `"document"` if anything requested | **DORMANT in effect**: only `for_report()` reads it; no branch selects a runtime by it. |
| `AnalysisTarget` | — | Enum for the above | DORMANT (data only) |
| `match_mentions()` (`references.py:329-341`) | **Yes** | A filename named in the message turns an *available* file into *requested* | **FIX — reachable violation.** A requested ref (1) injects a "read each of these before answering" system message (`runner.py:68-88, 609-610`), (2) reserves a synthesis budget, and (3) lets `graph.py:437-441` replace a tool-less model turn with system-built tool calls (`plan_enrichment`, `references.py:1119-1160`): `document.search` / `workspace_retrieve` with the **user's message as the query**. The tool choice, target and read range come from natural-language matching, not from the LLM. |
| `plan_enrichment()` for **explicit** UI refs | **Yes** | Same system-built calls for refs the user selected | **FIX (narrower).** Using the explicit ID is technical, but the system still chooses the tool and the query and overrides the model's turn. |
| First-step `document.get_outline` argument overwrite (`graph.py:499-502`) | **Yes** | On step 0 every `document.get_outline` call's `doc_id` is replaced by `document_ids[index]` | **FIX.** Silent substitution of the model's chosen document. |
| Attachment `doc_id` enum / auto-bind (`graph.py:263-264, 468-472`) | Yes, only when a **workspace binding** exists | Restricts `document.*` `doc_id` to the run's attachment IDs | REUSE (technical binding). Gap: without a workspace binding there is no enum; scope still holds through the attachment tenant. |
| HF02-B2 `recovery.py:97-105` | Dormant | Compares `name` with bare `workspace_read_file` / `workspace_retrieve`; calls are `workspace.<op>` | DORMANT. Activation is in S02 scope (index_not_ready / stale_reference recovery for reads). |
| HF02-B4 `conversation_state.py:206` | Dormant | Same bare-name compare for `workspace_read_file` | DORMANT. Activation is in S02 scope (F02 continuation). |
| HF02-B3 `grounded_synthesis.py:92,144` | Dormant | Bare `workspace_retrieve` | DORMANT, stays S03 (grounded synthesis). |
| AGCore Knowledge API `/api/v1/knowledge/*` + `SessionAttachmentProvider` (`knowledge/api.py`, `knowledge/providers.py:586-620`) | Off by default (`AGCORE_KNOWLEDGE_ENABLED=false`); no Desktop env sets it | Reads attachments through dk/v1 `/knowledge/read`, while attachments are stored in the **legacy** `/documents` store | DORMANT. A second attachment read path: it is not used and not extended in S02. |
| LB-01 `LLMPlannerAdapter` | Unreachable (CP1 audit) | — | DORMANT (unchanged) |

## 3. Regression baseline (F05.1)

| Evidence | Tracked at RH `2b8b89b` | sha256 |
|---|---|---|
| `evidence/b01-s01/hf02/suite_1042037_failset.ids` (114 IDs) | yes | `4781ed5228a7834ddb088270a93ea3af798eca0d932a3f6aaf2aae7e5b0c5de1` |
| `evidence/b01-s01/hf02/REGRESSION_DELTA.md` | yes | `739d16ca7529f12f7c5cfcab04418babf66fc4b3066a88318b8d43c324f4da33` |
| `evidence/b01-int01/cp1-audit/REGRESSION_FAILSET.md` | yes | `643fb8d9d80c68e60e1300ab8a6f6ea3e7afcc941dfd4e430da047aa77d3d6da` |

`403bb8b` had no full-suite record. It was measured for this audit (`evidence/b01-s02/baseline/`): the failset equals the 114 IDs. One extra failure appeared only because the isolated worktree had no sibling `AGPilot0006`; it passes with the sibling present.

## 4. Other facts

- Pi Beta runs AGCore `a362612` (INT03). S01 Baseline is `403bb8b`. S02 work and its candidates use `403bb8b`+; Pi Beta is not touched.
- The original UAT PDF for the `parser_failed` observation is **not** in Research-Hub or the workspace (searched `reports/`, `evidence/`, `handoffs/`, `TODO.md`). It is not available.
