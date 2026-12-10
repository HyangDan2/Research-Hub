# WO-B01-S02 — Contract Lock (Attachment & Reading)

- **Date:** 2026-12-10 · **Status:** DRAFT. Items marked **PO-D** need a PO decision before the unit that uses them starts.
- **Baseline:** tag `b01-s01-final`. Branch `feat/b01-s02` in AGCore (`403bb8b`), Frontend (`705e8aa`), Desktop (`27c79d2`), Research-Hub.
- **Frozen:** AGTools `a3fa49a`, Gateway `70eb0c3`, DTA `d3838bb`.
- **Sole Agent Entry:** `POST /api/v1/agent/runs`. No new agent, document runtime or execution path.

## 1. Existing Implementation Audit (read-only, 2026-12-10)

| Area | What exists | Where |
|---|---|---|
| Attachment upload | `POST /api/v1/conversations/{cid}/attachments`. Requires authentication, `AGCORE_SESSION_ATTACHMENT_SERVICES`, and a valid conversation binding. Exactly one multipart file, 20 MiB per file. Rejects `/ \ NUL CR LF` and filenames over 240 chars. Forwards to AGTools `POST /documents` and returns `att-<id>`. | AGCore `app/api/conversations.py`, `app/core/http_uploads.py` |
| Attachment read | `GET …/attachments/{att}/{status\|text\|outline}`. Text is cut to 40 000 chars. AGTools 403/404 → `404 attachment_not_found`. | same |
| Attachment storage scope | AGTools tenant = `session-attachment-` + sha256(tenant, owner, service, conversation). Storage path is chosen by AGTools from a server ID, never from the filename. | AGCore `app/core/session_attachments.py`, `app/adapters/document.py` |
| Content check | AGTools checks magic bytes (PDF, OOXML with zip limits and macro check, PNG/JPEG/WEBP). Extension ≠ detected format → 400. Images are capped at 20 MB, other files at 100 MB. | AGTools `app/core/security.py` (frozen) |
| Allowed formats (client) | `.pdf .docx .pptx .xlsx .png .jpg .jpeg .webp`, 20 MiB | Frontend `hd2ai-beta/src/services/sessionAttachments.ts` |
| Attachment list / delete | **None on the server.** The list exists only in browser storage. AGTools legacy `/documents` has **no DELETE**; the `dk/v1` `/knowledge/documents` DELETE belongs to a different store. | — |
| Request body bound | `await request.body()` reads the whole body **before** the 20 MiB check. | AGCore `conversations.py` |
| Run references | `context_refs` (≤10 IDs, `att-*`, workspace file IDs). Attachments must be `completed`. Workspace refs must be in the bound workspace's inventory. Unified `resolve_references` → `DocumentReference(revision)` + citation `src:doc@rev#loc`; coverage reports `missing_references`. | AGCore `app/runtime/runner.py:422-610`, `app/knowledge/references.py` |
| Revision pinning from client | **None.** `context_refs` carries IDs only, so a stale revision cannot be detected at run time. | `app/schemas/agent.py:77` |
| Reference error mapping | Every `DocumentReferenceError` → HTTP 422 with a free-text detail. Existing canonical codes are in `WorkspaceErrorCode`. | `app/api/agent.py:261`, `app/workspace/contracts.py:119` |
| PDF `parser_failed` | Workspace ingest maps **any** AGTools HTTP error (`HTTPStatusError`: 400 format mismatch, 413, 5xx) and job state `failed` to `parser_failed`. The reason is lost. No UAT reproduction file is on record in Research-Hub. | AGCore `app/workspace/ingest.py:195, 331` |

## 2. Error Taxonomy (reuse; no new codes)

Codes come from `WorkspaceErrorCode`, and the HTTP status from `ERROR_STATUS`.

| Meaning | Code | HTTP |
|---|---|---|
| File / attachment not found, deleted, or not visible to the caller | `file_not_found` (same answer for "not yours" → existence is not disclosed) | 404 |
| Revision changed since it was referenced | `revision_conflict` | 409 |
| External file changed under the workspace | `content_conflict` | 409 |
| Workspace closed / disconnected | `workspace_closed` | 409 |
| Workspace root unavailable | `root_unavailable` | 409 |
| Scope mismatch (other session/workspace/tenant) | `file_not_found` (no disclosure). `forbidden` only where the caller already owns the target. | 404 |
| Size over limit | `file_too_large` | 413 |
| Format not allowed / content does not match the extension | `unsupported_media_type` | 415 |
| Attachment not yet parsed / incomplete upload | `index_not_ready` | 409 |
| Parser failed (with sub-reason, see §6) | `parser_failed` | 422 |

Existing `attachment_*` detail strings stay as they are for current clients. The canonical code is added beside them (additive).

## 3. Units

### U2.1 Session Attachment CRUD — AGCore (+ Frontend list/delete)
- **State ownership:** AGCore keeps an attachment registry (SQLite, next to the workspace store). It records `attachment_id`, scope key (tenant, owner, service, conversation), filename, size, detected MIME, AGTools document ID, status, `created_at`, `deleted_at`. AGTools keeps the bytes and the parse.
- **API (resource CRUD, not an agent entry):** `POST` (existing), `GET /conversations/{cid}/attachments` (list, new), `GET …/{att}/{view}` (existing), `DELETE …/{att}` (new; tombstone).
- **Security:** body read is bounded (stream cap = per-file limit + 64 KiB multipart overhead; one file per request, so total = per-file). Filename is display-only. Every read checks the registry first, so a deleted or other-scope attachment → `file_not_found`. AGTools content check stays the source of truth for format.
- **Tests:** CRUD; size over limit; blocked type; MIME forged/extension mismatch; traversal filename; other session/tenant/owner; access after delete; failure leaves no registry row as `completed`; restart persistence; S01 workspace regression.

### U2.2 Workspace Reference Binding — AGCore
- Reference input gets an optional revision pin (see **PO-D3**). With a pin: actual revision ≠ pin → `revision_conflict`. Without a pin: the revision is pinned at resolution, so a change during the run → `revision_conflict` on read (never a silent read of the newer revision).
- Deleted file, closed workspace, missing binding, other workspace → codes from §2. The inventory must not list deleted files.
- Run-level reference errors return their canonical code and status instead of a blanket 422.

### U2.3 Attachment Reference Binding — AGCore
- `att-*` references resolve through the U2.1 registry (scope + not deleted + `completed`). Same filename with different IDs stays distinct (identity = ID). A failed read is never empty content.

### U2.4 Unified Reference Contract — AGCore
- Keep the existing `resolve_references` / `DocumentReference` / coverage path as the single contract. Dedupe by ID. Run result separates `resolved` / `unresolved` (with code) / `missing_references`. Evidence citation stays `src:doc@rev#loc`. The LLM never sees storage paths or AGTools tenant keys. Tests are contract-level (no LLM).

### U2.5 LLM File Reading & PDF — GATED
- Entry gate: U2.1–U2.4 done + **PO-D5** (real LLM calls allowed for the E2E).
- PDF root cause first (§6). No OCR, decryption, repair or RAG changes.

## 4. Regression Target
AGCore full suite failset must equal the S01 baseline (114 pre-existing, 0 new). Also the S01 stage regression (134), Frontend `tsc -b` + Beta build, and Desktop smoke on ports 1878x. The user's running `HDAI.app` is not touched.

## 5. Out of Scope
RAG/Embedding/Index (S03), Harness/Skills/Rules (S04), tool namespace (S05), Canvas (S06), OCR, Gateway/DTA changes, Main merge, production deploy.

## 6. PDF `parser_failed` — investigation plan (U2.5)
1. Reproduce with real text PDFs (Latin, Korean/CJK, multi-column), plus scanned, encrypted and damaged samples. Use the PO's UAT file if available (**PO-D6**).
2. Record the AGTools status and `error_message` per file. Classify scanned / encrypted / damaged / unsupported **only from parser output and metadata**.
3. Stop mapping every AGTools HTTP error to `parser_failed` (`ingest.py:331`): 400/413/415 keep their meaning. If the defect is inside AGTools' parser, the fix needs **PO-D1**.

## 7. PO Decisions Required

| ID | Decision | Recommendation | Blocks |
|---|---|---|---|
| PO-D1 | AGTools stays frozen in S02? Physical attachment delete and any parser fix live in AGTools. | Keep frozen for U2.1–U2.4: delete = AGCore tombstone (all access blocked, bytes remain in AGTools storage). Revisit at U2.5 if the PDF root cause is in AGTools. | U2.1 delete, U2.5 |
| PO-D2 | Attachment limits and formats | Keep the existing product policy: 20 MiB per file, one file per request, `.pdf .docx .pptx .xlsx .png .jpg .jpeg .webp`. No TXT/MD attachments (TXT/MD stay workspace files). | U2.1 |
| PO-D3 | Additive run-request field for revision pins, e.g. `reference_pins: [{id, revision}]` (optional; old clients unaffected) | Approve. It is the only way to fail closed on a stale revision chosen by the user. | U2.2 |
| PO-D4 | Run-level reference errors change from blanket `422 + free text` to canonical code + status (§2). Existing consumers that match on 422 may see 404/409. | Approve. Frontend is updated in the same stage. | U2.2–U2.4 |
| PO-D5 | Real LLM calls for the U2.5 E2E (cost) | Approve a bounded scenario set at U2.5 entry. | U2.5 |
| PO-D6 | The PDF from the earlier UAT `parser_failed` observation | Provide it if available; otherwise samples are generated. | U2.5 |
