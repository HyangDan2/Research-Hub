# WO-B01-UAT-HF03.2 — Embedding Assignment Normalization

- Target: AGPilot0010 `fix/b01-uat-hf03.1` (PR #11), baseline `3537a43` (deployed HF03.1)
- Commits: `f3203a4` (implementation), `70eb0c3` (UI smoke)
- Status: **Committed / pushed. Not deployed** (production deploy needs separate approval). Checkpoint 1 HOLD.

## Objective
Embedding is managed as a **capability of the existing Model Registry**, not as a separate management system.
Registration → check → assignment → execution stay separate responsibilities.

## FIX-01 Model Check
- The existing model check (`model_checks.run`) now decides what to check from the model's declaration:
  chat features unless declared Chat-unsupported; an `embedding` check when declared Embedding-capable.
- An embedding-only model gets **no chat probe**. A model with neither declaration is refused (422) with nothing called.
- The embedding check embeds two short texts through the **existing embedding adapter**, and stores
  `state`, `dimensions`, `latency_ms` (and `input_type: required` when detected) in the existing check result file.
- The provider is called **only when a check is explicitly started** (automatic checks remain OFF).
- No new check engine or registry. `capabilities.py`: embedding moved out of `NON_PROBEABLE`;
  registry exposes `embedding_dimensions` / `embedding_latency_ms` from a passed check.
- Failure detail is sanitized with the HF03.1 key-aware sanitizer.

## FIX-02 Service Assignment
- `PUT service-profiles/{route}` accepts `embedding_model` (a registered, enabled, Embedding-declared model, or null).
- Dimensions come from the model check result; otherwise from an existing enabled profile for that model.
  If unknown: **409 `embedding_check_required`** ("모델 검사에서 Embedding 검사를 먼저 실행하세요").
- The internal profile store is reused: a matching profile (same model + dimensions) is reused, else one internal
  profile (`m-<hash>`) is created. Operators never create or manage profiles.
- **No provider call** during assignment. Revision guard kept (`embedding_revision`).
- `GET service-profiles` adds `embedding_candidates` (model, name, dimensions, source, latency).

## FIX-03 UI
- Removed: 「임베딩 프로파일 관리」 button and the profile dialog (markup + JS).
- Model check detail: 임베딩 result with dimensions / latency / input_type requirement; 「다시 검사」 is enabled for
  embedding-only models (tooltip lists the check items).
- Assignment table: Embedding select lists declared models directly (`이름 · N차원`); unchecked models are shown
  disabled as `모델 검사 필요` with a hint. Existing service/model settings untouched. Cache tag `uat-hf03-2`.

## FIX-04 Backend Compatibility
- Existing embedding APIs and profile structure kept (`embedding_profile_id` assignment and `embedding-profiles` API still work).
- NVIDIA `input_type` contract (public docs): requirement is model-dependent; query vs passage is caller semantics.
  Adapter change is minimal: forward the **caller's** `input_type` (`query`/`passage`) only, never to local Ollama.
  The explicit check retries once with `query` when the provider's 400/422 names `input_type`, and records it.
  No per-model hardcoding.

## Tests (changed scope only, mock providers)
- New `tests/test_b01_uat_hf03_2.py`: 8 passed (check stores dims/latency, no chat probe, nothing without explicit
  check, input_type detect/forward, Ollama never gets input_type, assignment with 0 provider calls + profile reuse,
  unchecked refused / existing profile dims, legacy profile API kept).
- Updated contract assertions (behaviour intentionally changed by this WO): `test_b01_uat_hf03.py` (3),
  `test_net01_net05_gateway.py` (2), `tests/ui/panel_smoke.cjs` (embedding dialog checks → model selection checks).
- Changed-scope suites: **106 passed**. UI smoke: **73 ok, 0 FAIL**. Full regression not run (per WO).

## Screens
`evidence/b01-uat-hf03-2/screens/` — `before-*` = 3537a43, `after-*` = 70eb0c3 (desktop 1366 / mobile 390):
assign table, embedding profile dialog (before only), model check detail for a local and a cloud embedding model.

## Known constraints
- Production embedding store does not exist yet: the **first** embedding assignment switches the store to configured,
  after which services without an assignment cannot embed (existing behaviour).
- Internal profiles are not garbage-collected when unassigned.
- Real provider embedding checks are for PO UAT only.

## PO UAT (2026-12-10, performed by PO with real providers)
| Result | Item |
|---|---|
| PASS | Gemini 3.6 Reasoning 재검사 |
| PASS | Qwen3 Embedding 검사 |
| PASS | NVIDIA Nemotron Embedding 검사 |
| PASS | 서비스 할당 표에서 Embedding 모델 직접 선택 |
| PASS | 할당 전후 Provider 호출량 증가 없음 |
| PASS | Passthrough / Merge / Override 저장 |
| PASS | 기존 HD2AI Chat 정상 동작 |

Recorded as reported by the PO. Production deploy of 70eb0c3 still requires separate approval. Checkpoint 1 HOLD.
