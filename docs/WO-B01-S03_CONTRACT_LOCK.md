# WO-B01-S03 Contract Lock (U3.0)

Date: 2026-12-12. WO: WO-B01-S03 REV.01 (EXECUTION AUTHORIZED). Status: **LOCKED** (PO Checkpoint Decision 2026-12-12, reference RH `96e6c1b`: U3.0 ACCEPTED, U3.1–U3.6 AUTHORIZED).

U3.1 to U3.6 implement this document. A change to a locked item needs PO approval.

## 1. Baseline and branches
| Component | Frozen SHA | S03 branch | S03 scope |
|---|---|---|---|
| AGCore AGPilot0005 | `fcf831e` (tag `b01-s02-u26-freeze-v2`) | `feat/b01-s03` | S03 contracts and implementation |
| AGTools AGPilot0006 | `320cd1d` (tag `b01-s02-agtools-freeze-v2`) | `feat/b01-s03` | Attachment embedding, vector index, retrieval (U3.3) |
| DTA CDXPilot0007 | `d3838bb` (tag `b01-network-freeze`) | `feat/b01-s03` | Embedding profile route and identity exposure only (§8) |
| Gateway AGPilot0010 | `70eb0c3` | — | FROZEN |
| Frontend AGPilot0011 / Desktop AGPilot0017 | `497facc` / `b6fd650` | — | FROZEN; final integration pin only |

- No existing tag is deleted or moved.
- The S02 UAT candidate, the portable ZIPs, `.uat-s02/` and the Pi candidate units are not touched by S03.
- U3.0 changed no product source.

## 2. Nano embedding route (verified, U3.0-A)
Evidence: `evidence/b01-s03/u30/nano_route_verification.json`.

| Item | Verified value |
|---|---|
| Type / boundary | Local/edge Ollama node on the LAN, `http://192.168.219.110:11434`. DTA boundary `private`, `private_network_authorized: true`, no credential. **Not** a cloud provider |
| Transport | AGCore/bench → DTA `/internal/provider-adapter/embeddings` → Ollama native `/api/embed` |
| Registered route | DTA model config `qwen-embedding`, embedding route assigned |
| Model ID | `qwen3-embedding:0.6b` (Qwen3-Embedding 0.6B, Q8_0, Apache-2.0) |
| Model revision | Ollama digest `ac6da0dfba84a81fdbfbaf330198c33cd77c4cdfc53e8bc50eb581914a15621d` (from `/api/tags`; the same as in the DTA README) |
| Node runtime | Ollama `0.40.13`; pooling type 3 (last token), add_eos true, context 32,768 |
| Dimension | 1024 (measured) |
| Normalization | L2 (every measured norm is 1.0) |
| Distance | cosine (= dot product on unit vectors) |
| Determinism | The same request twice gives identical vectors (max abs diff 0.0) |
| Transport parity | DTA vectors equal the node's own `/api/embed` vectors (cos 1.0, max abs diff 0.0) |
| Query/passage role | **`input_type` is not supported on this route.** DTA refuses it with 422 `unsupported_parameter` / `not_declared_by_protocol` (Ollama has no such field). The role is expressed by a query instruction prefix (Qwen3-Embedding model card); passages are raw |
| Prefix / normalization settings | No prefix is applied by DTA or by Ollama. Normalization is done by the model/runtime and was measured, not declared |
| DTA identity | DTA returns `embedding_identity` with `complete: false`. Missing: model_revision, distance_metric, query/document encoding, preprocessing revision, chunk policy. The current registration declares none of them |
| Embedding profile route | `GET /internal/provider-adapter/embedding-profile` → **404** (gap A3 confirmed) |
| Co-residency | The node also keeps the production chat model `qwen3:4b-instruct` resident. The bench sends requests sequentially, at most 8 texts per request |

**Bench registration** (bench only): `timeout_seconds 600` and `context_window 8192`. DTA sends `context_window` as Ollama `num_ctx`, so a 1,024-token chunk is never truncated (DTA sends `truncate: false`).

## 3. Embedding contract (U3.1)
### 3.1 DTA embedding profile endpoint
`GET /internal/provider-adapter/embedding-profile` (bearer auth as for the other internal routes, read-only).

**Common keys.** These have the same names and meaning as the Gateway `70eb0c3` `/internal/{route}/embedding-profile`:
- `available`, `state`, `profile_id`, `model`, `dimensions`, `version`, `max_batch`, `semantic`, `capability_source`.
- `state` is `granted` when an enabled embedding model is assigned to the embedding route, otherwise `not_granted` or `disabled`, with `available: false`.
- `capability_source` is `dta_embedding_route`.

**Additive keys.** These are DTA only, and absent from the Gateway response:
- `model_revision`: declared, or `REVISION_UNKNOWN`.
- `normalization` and `distance_metric`.
- `input_types`: the roles the protocol can carry. `[]` for `ollama_native`; `["query", "passage"]` only where the protocol carries `input_type`.
- `query_template`: declared, or `null`.
- `passage_template`: always `null` in S03.
- `embedding_identity`: the existing DTA `resolve_identity()` dict.

**Values and secrets.**
- `dimensions` is the declared dimension. If none is declared, it is the dimension measured on the last successful call, marked so in `embedding_identity.sources`. If neither exists, the value is `null` and `available` stays true only if the model is assigned.
- No credential, base URL with credentials, or provider key appears.

The existing model metadata (`embedding_dimension`, `embedding_model_revision`, …) and the `/capabilities` model list are reused. No new storage.

### 3.2 Role encoding (AGCore)
1. AGCore reads the profile once per embedder build. It does this for the Desktop route (DTA) and the Server route (Gateway).
2. If `input_types` contains the role, AGCore sends `input_type: "query"` for `embed_query` and `"passage"` for `embed_documents`, and applies **no** text template.
3. Otherwise AGCore sends no `input_type`. A query template is applied only if one is configured. The order is: profile `query_template`, then the existing `AGCORE_WORKSPACE_EMBEDDING_QUERY_TEMPLATE`. The template must contain `{query}`.
4. A prefix is applied in exactly one place (AGCore) and never twice:
   - DTA and Gateway send text unchanged. DTA `embedding_query_encoding` stays `raw` for Ollama routes.
   - If text already starts with the template prefix, the template is not applied again. A test is required.
5. Passages are never prefixed in S03.
6. No parameter the profile does not declare is sent. A refusal (422 `unsupported_parameter`) is final; there is no silent retry without the field.
7. The Gateway profile has no `input_types` key, so Server behaviour is unchanged: no `input_type` is sent.

**Query template decision (PO checkpoint item C-1).** The default template for the Nano route is decided from the U3.0 measurement (`reports/B01-S03_U30_BASELINE_REPORT.md` §4). The value is recorded in the fingerprint (§4 C).

## 4. Index fingerprint schema v1 (U3.2)
`schema: "hdai-index-fingerprint/v1"`. Canonical serialization:
- JSON with keys sorted, separators `(",", ":")`, `ensure_ascii=False`, UTF-8.
- `null` is written for every unset field. A missing key is never used.
- `fingerprint = "sha256:" + sha256(canonical)`.

| Group | Field | Notes |
|---|---|---|
| A Provider / model | `provider_kind` | `dta` \| `gateway` \| `remote` \| `local_hash` |
| | `route_identity` | `dta:embedding->qwen-embedding`, `gateway:<route>/<profile_id>@v<version>`, `local_hash` |
| | `endpoint_identity` | Scheme and host:port of the model server, no path secrets or credentials (for example `http://192.168.219.110:11434`); `null` for local_hash |
| | `model_id` | e.g. `qwen3-embedding:0.6b`, `local-hash-v1` |
| | `model_revision` | Provider digest or declared revision. **`REVISION_UNKNOWN`** when it cannot be established. A model name alone never proves the revision |
| | `dimension` | int |
| | `provider_config` | Only settings that change vectors: `truncate`, `num_ctx`, `dimensions` request, `encoding_format`. Timeouts and keep-alive are excluded |
| B Chunking / parser | `parser` | Name and version. AGCore: `CompositeIngestor` + format family. AGTools: `PROJECT_VERSION` |
| | `chunker` | `r2w-chunker-v1` (AGCore) / AGTools chunker id |
| | `chunk_size`, `chunk_max`, `overlap` | ints |
| | `chunk_unit` | `agcore_estimate_tokens` (Hangul/1.5 + other/3.5) or `agtools_estimate_tokens` |
| | `preprocessing` | Text normalization and truncation that apply before embedding, e.g. AGTools `t[:4000]` |
| C Vector space | `normalization` | `l2` \| `none` |
| | `storage` | `float32` \| `int8_l2` (AGCore matrix cache quantizes to int8) |
| | `distance_metric` | `cosine` \| `l2` \| `ip` |
| | `query_input_type` / `passage_input_type` | `query` / `passage` / `null` |
| | `query_prefix` / `passage_prefix` | The exact template text, or `null`. "No prefix" is recorded explicitly as `null` |
| D Contract | `schema`, `fingerprint` | Above |

Credentials and API keys are never part of the fingerprint.

**Index key.**
- Current format: `{model_id}:{dimension}`.
- S03 format: `{model_id}:{dimension}:fp-{fingerprint[7:23]}`.
- The full fingerprint document is stored next to the key, in a new index-identity table.

**Rules.**
1. **Same configuration, same fingerprint.** Deterministic; tested twice in one process and across processes.
2. **Any change creates a new key.** A change to A, B or C gives a new key: model revision, chunk size or overlap, parser version, normalization or storage, metric, prefix or input_type. The old key is marked `stale`, and only the active key is searched.
3. **No cross-key comparison.** Two keys with the same dimension and different fingerprints are never compared. A test is required.
4. **Legacy vectors.** Rows under an old `{model_id}:{dimension}` key with no fingerprint document are `legacy_unverified`. They are never adopted automatically into a fingerprinted key.
5. **Re-index job.** When the active fingerprint changes, a re-index job is queued.
   - Build status: `building` → `ready` | `failed` | `partial`. Counts are reported.
   - Until it is `ready`, vector search on that workspace is unavailable, not served from the stale key.
   - Retrieval reports `mode_effective: keyword`, `degraded: true`, `degradation_reason: index_building` (or `index_incompatible`).
6. **Reuse.** A chunk or vector is reused only when its fingerprint equals the active fingerprint. This is the existing `(workspace, index_key, content_hash)` cache, now keyed by the fingerprinted key.
7. **Purge.** An old key is deleted only by an explicit, audited purge call: workspace, key, row count, actor and time. There is no automatic purge.

Local Hash also gets a fingerprint (`provider_kind: local_hash`, `semantic: false`). It is never reported as semantic.

## 5. Attachment index alignment and D1 (U3.3)
AGTools `app/services/vector_index.py` at `320cd1d`:

**Defect D1.**
- `document_chunk_vectors(document_id, chunk_id, dim, vector)` has no identity.
- `embed_texts` falls back **per batch** to signed-hash vectors when the remote call fails.
- `embed_query` also falls back to hash on its own. The result is one of two bad cases: a hash query against remote vectors, or a remote query against hash vectors whenever the dimensions are equal.
- Inputs are silently cut to 4,000 characters.

**Contract.**
1. A vector row carries `index_key` plus a fingerprint (§4). It uses the same embedding connection as the workspace: Desktop via DTA, Server via the AI Gateway. There is no private `AGTOOLS_EMBEDDING_URL` path for semantic indexes.
2. A semantic batch failure never writes hash vectors into the semantic key.
   - The document's vector status becomes `failed`, or `partial` with counts.
   - Search on it is keyword-only and says so (`mode_effective`, reason).
3. A query is embedded only in the document's active fingerprint space. If the query cannot be embedded, the search is keyword-only and says so. There is no hash-query fallback into a semantic index.
4. Local Hash mode stays as it is, as its own fingerprinted space.
5. Session, attachment, revision and delete contracts are unchanged. Deleting a document deletes all of its vector keys.
6. Truncation becomes part of the fingerprint (`preprocessing`) and is reported. It is not silent.
7. The S02 attachment E2E contracts (U2.1–U2.6, 136/136) are preserved.

## 6. Grounded synthesis / HF02-B3 (U3.4)
State at `fcf831e`:
- `grounded_synthesis.packet_for()` matches the bare name `workspace_retrieve`. The live wire name is canonical, so B3 never runs (A10).
- **Correcting only the name would activate two paths that REV.01 prohibits:**
  - **(a)** `graph._grounded_step` makes up to **2 additional LLM dispatches**: a synthesis call with a JSON response format, plus one repair re-ask.
  - **(b)** `final = answer or packet.abstention()` and the `ABSTAIN` action in `langgraph_r1` **replace the LLM answer with a system-generated abstention text.**
- Path (b) through `ABSTAIN` uses `inspect_only=True`. It is therefore **not** gated by `AGCORE_GROUNDED_SYNTHESIS_ENABLED`; it becomes live as soon as the name matches.

**Contract.**
1. B3 is a **deterministic Evidence Integrity Validator** run on the LLM's final answer and the run's evidence (EvidenceTracker and citation records). It checks:
   - the citation id exists;
   - the referenced chunk exists;
   - the page exists;
   - the citation is linked to evidence actually retrieved in this run;
   - the file/document revision is current;
   - the workspace, session and attachment scope is authorized.
2. The result is recorded in `context_report.grounded_synthesis` (verdict and per-citation findings) and in the KPI. It never changes the answer text, never adds a dispatch, never calls a tool and never generates an answer.
3. Paths (a) and (b) stay inactive:
   - The canonical-name correction is applied to the validator's evidence lookup only. `packet_for` keeps its current matching, or is guarded, so `_grounded_step` and the ABSTAIN replacement cannot activate.
   - A test proves that they are unreachable with the B3 validator on.
   - Removing the dormant code is proposed as a minimal correction; it is not done silently.
4. Required counts: **Grounded-synthesis-induced LLM dispatch = 0**; **LLM answer replacement = 0**.
5. Semantic agreement between the answer and its evidence is judged only offline in U3.6, against the gold evidence and gold answers. Any evaluator LLM needs separate PO approval and is kept outside the runtime KPI.

## 7. Attachment lifecycle / orphan GC (U3.5)
**Orphan candidate.** A document qualifies only if **all** of these hold:
1. More than `grace_period` has passed since it was created.
2. It has no valid workspace, session or attachment reference.
3. Upload, binding, parsing and indexing are not in progress.
4. Session restore or recovery is not in progress.
5. No active run or in-flight operation uses it.
6. Both the AGCore attachment registry and the AGTools document state confirm it is unreferenced.

A document whose creation time or reference state is unknown is **excluded**.

**Locked values (proposed for PO confirmation, item C-2).**
- `grace_period = 24 h` (86,400 s), configurable through `AGCORE_ATTACHMENT_GC_GRACE_SECONDS`, minimum 3,600 s.
- Default mode: **report-only dry-run**. TTL auto-delete is **off**.

**Report contents.** Each candidate is listed with its reasons, together with the protected items and the reason each is protected.

**Idempotency.** Running the GC twice gives the same report.

**Deletion.** Actual deletion is a separate PO decision. If it is ever enabled, references and active state are checked again immediately before each delete.

## 8. DTA scope guard
- **Allowed** (from `d3838bb`):
  - The embedding-profile endpoint.
  - Exposure of existing embedding model metadata.
  - Embedding capability and route contract alignment.
  - The minimum tests for these.
- **Protected.** Must be unchanged; verified by a guard script in `evidence/b01-s03/u31/`:
  - Byte-identical files: `security.py`, `protocols/*` chat methods, `redaction.py`, `network.py`, `inference.py`.
  - Function-level AST hashes identical to `d3838bb` for:
    - every chat route handler (`/internal/provider-adapter/chat/completions`, `/v1/chat/completions`, `/v1/models`, `/limits`);
    - the credential handlers (`PUT /api/models/{id}/credential`, credential store);
    - `routing.py` chat selection;
    - `contracts.normalize_chat_request`.
- **Tests.** The DTA chat and credential test files pass unchanged, and the full DTA suite failset equals the `d3838bb` baseline.
- Any diff touching a protected item means **STOP and report**.

## 9. Evaluation contract (U3.0 / U3.6)
- **Corpus:** `evidence/b01-s03/u30/eval/`, generated by `build_corpus.py`.
  - Fully synthetic, seed 20261212, no user document. A rebuild is byte-identical.
  - `corpus_sha256 c139d7b80d1480738eff5454c4b91b66c412aa0f8c4cf4a39f9e637193af747e`, `query_set_sha256 5ba88aa694a6436448e21287e1a70da37e67e7466cbfde632a95a6167d5f510e`, 74 questions.
- **Page-equivalent:** 1 page = 1,800 Unicode characters of the Markdown file. The AGCore token estimate is recorded next to it.

| Bucket | Files | Page-eq. | Est. tokens | Questions |
|---|---|---|---|---|
| SMALL (1–5p each) | 6 | 12.2 | 12,221 | 17 |
| MEDIUM (20–50p each) | 2 | 56.2 | 54,985 | 19 |
| LARGE_SINGLE (≥100p) | 1 | 120.2 | 118,382 | 19 |
| MULTI_FILE (sum ≥100p) | 6 | 108.9 | 109,227 | 19 |

- **Question types.** Every bucket has all ten WO §6 types:
  - single lookup, multi-document, cross-document, large-document reading, aggregation;
  - semantic paraphrase, exact identifier, missing information;
  - stale revision (an older revision is indexed first and then replaced);
  - invalid reference / autonomous recovery (agent-only, 4 questions).
- The 619p and 5,199p supplementary documents were not provided; there is no supplementary group.
- **Retrieval KPI definitions.** Measured at top-K = 10 through AGCore `WorkspaceRetriever.search`.
  - Recall@K: the share of gold anchors that have a gold chunk in the top K.
  - Precision@K: the number of gold chunks in the top K, divided by K.
  - MRR@10, file hit@10.
  - Missing-information no-answer accuracy; false no-answer count.
  - Stale hits.
  - Retrieval latency p50/p95 (warm, query embedding from the snapshot).
  - Context tokens: the excerpts of the top 8 results.
- **Gating.** Both settings are reported:
  - `gated`: the product default evidence gate (coverage 0.5, similarity 0.55);
  - `ungated`: diagnostic only.
- **Snapshot (U3.0-C).** `evidence/b01-s03/u30/snapshot/v1/`, immutable once its manifest exists.
  - A configuration change requires `v2`, never an overwrite.
  - The bench refuses a configuration mismatch and an SHA256 mismatch.
  - A locked snapshot makes zero provider calls.
- **Call ledger (U3.0-B).** `call_ledger.py`.
  - Every send is recorded before it is made.
  - External cap 100 in code, with no override.
  - Any HTTP 429 writes a marker that refuses every later send; there is no retry.
- **Separation.**
  - Index build cost is reported apart from query-time cost.
  - Provider embedding latency is reported apart from cached query latency.
  - Runtime KPI is reported apart from offline evaluation.
  - A model change makes a new experiment group.

## 10. PO checkpoint decisions (LOCKED 2026-12-12)
| Id | Decision |
|---|---|
| C-1 | **APPROVED.** The Nano route `qwen-embedding` / `qwen3-embedding:0.6b` (1024-d, L2, cosine, revision = Ollama digest `ac6da0df…`) uses this query template by default: `Instruct: Given a question, retrieve passages from the documents that answer it\nQuery:{query}` (the `\n` is one newline). It is applied once, passages stay raw and no `input_type` is sent. The full template text is part of the fingerprint. The LARGE_SINGLE R@10 drop against the raw query is tracked in U3.6. There is no forced per-bucket query routing |
| C-2 | **APPROVED.** `grace_period` 86,400 s (minimum 3,600 s), report-only, TTL auto-delete OFF. Every §7 protection is mandatory. Physical deletion is **not** approved |
| C-3 | **APPROVED WITH GUARD** (see §4.1) |
| C-4 | **APPROVED.** B3 is a deterministic validator only, and the prohibited paths (a) and (b) are blocked by an **explicit guard plus regression tests**, not by the old name mismatch. A failed validation is recorded through the existing evidence/delivery contract. A run with an invalid citation is not counted as a verified success. The LLM answer is never replaced. No evaluator LLM |
| C-5 | **DEFERRED TO U3.6.** Phase A is the historical baseline on an isolated S02-frozen stack (AGCore `fcf831e`, AGTools `320cd1d`, DTA `d3838bb`). Phase B is S03 final, with the same model, configuration, questions, gold and rubric, compared per question (paired). The external cap is 100 in total. Without a credential the agent KPIs are reported as **NOT VERIFIED**. A mock or a structural estimate never stands in for them |
| C-6 | **Product default kept** (coverage 0.5, similarity 0.55). A diagnostic sweep runs offline on snapshot v1: default gate, ungated, coverage/similarity sweep per mode and bucket, with calibration and held-out sets kept apart. It makes no provider call and changes no default. Recommendations go in the U3.6 closure report |

### 4.1 Fingerprint guard (C-3)
1. The full canonical fingerprint document and the full SHA256 are stored for every index key.
2. Compatibility is decided on the **full** fingerprint, never on the truncated key alone.
3. If the same truncated key is found with a different full fingerprint, it is a **collision**: fail closed (no vector search, `index_identity_collision`).
4. `REVISION_UNKNOWN` never proves the model revision is the same.
5. When the revision cannot be verified, existing persistent vectors are **not** reused automatically.
6. A profile change, a dimension mismatch or a change of any vector-affecting setting causes the active identity to be re-validated.
7. Parser and chunker behaviour carry versions, so a behaviour change changes the fingerprint.

Mandatory tests: full-fingerprint mismatch, truncated-key collision, unknown model revision, profile/dimension drift, parser/chunking revision change.

### 4.2 U3.1 guard (PO §7)
- DTA chat and credential logic and Gateway `70eb0c3` stay frozen.
- Only declared parameters are sent. No capability is guessed or injected.
- An unsupported parameter is never stripped and retried silently.
- STOP only if a profile field missing from the Gateway blocks a required contract.
