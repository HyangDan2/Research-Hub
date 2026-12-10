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

## Final Closure & Freeze (2026-12-10)

### SHA
| Item | SHA |
|---|---|
| UAT target (PO UAT 7/7 PASS) | `70eb0c3cfa58f9022e55cc5fd7899b159d7d94a7` |
| Production before closure | `3537a43` (release `b01-3537a43`, HF03.1) |
| **Production after closure** | **`70eb0c3cfa58f9022e55cc5fd7899b159d7d94a7`** (release `b01-70eb0c3`) |

UAT target vs production: production ran `3537a43` during UAT, so the two differed. HF03.2 features (embedding check, model-based assignment)
exist only in `70eb0c3`, and production had no embedding store file at deploy time, so the PO UAT did not run against production.
After the switch, production = UAT target (file-identical, see below). Change-impact re-check (no provider calls):
deployed files, startup/health, state preservation and UI bundle; the changed-scope mock suites for `70eb0c3`
(106 passed, UI smoke 73 ok) are reused from `evidence/b01-uat-hf03-2/`.

### Deployment (approved, HF03.2 approval re-confirmed by this WO)
- Package: `git archive 70eb0c3` (tgz sha256 `0c085863…0582643`, identical before/after transfer).
- `current` → `releases/b01-70eb0c3` (atomic symlink swap), runtime `runtimes/b01-eb65ebc/venv` reused, systemd drop-ins unchanged.
- Release check: 59/59 tracked files blob-identical to `70eb0c3`, 0 extra files; process cwd = `releases/b01-70eb0c3`.
- Health: service `active`, `/health` 200 `{"ready":true}`, no errors in journal after restart.
- UI bundle: cache tag `uat-hf03-2`, no `open-emb-dialog`.

### Production data preserved
- State backup taken before switch (root-only backup directory on the Pi, `b01-hf032-deploy-20261210T123032`).
- sha256 of `gateway.json` (Registry rev 163, 10 routes: service assignments + system prompt policies), `custom-keys.json` (credentials),
  `model-checks.json`, `registry-requests.json`: **identical before and after**.
- Embedding store file: still absent (no embedding assignment exists in production; first assignment will switch the store to configured).
- Automatic model checks: **OFF** (`GATEWAY_AUTO_MODEL_CHECKS` not set). No provider call was made during deployment.

### Rollback
`current` → `releases/b01-3537a43`, then restart `hd2lab-ai-gateway` (runtime and drop-ins unchanged; state needs no restore).

### Network Layer FREEZE
| Repo | Frozen SHA | Tag |
|---|---|---|
| AGPilot0010 (Gateway) | `70eb0c3cfa58f9022e55cc5fd7899b159d7d94a7` | `b01-network-freeze` |
| CDXPilot0007 (DTA) | `d3838bbf884bda04e66be828f042a0d3f20430b6` (`feat/b01-net01`) | `b01-network-freeze` |

> **Correction (WO-B01-NET-FREEZE-CORRECTION, 2026-12-10):** the DTA freeze was first recorded and tagged at `bbc97e8`
> (`refactor/dta-model-runtime`) in error. `bbc97e8` is the parent of `d3838bb` and is the pre-NET01 baseline; the B01 assembly
> pins DTA `d3838bb`. The `b01-network-freeze` tag on CDXPilot0007 was deleted and re-created at `d3838bb`. Metadata only:
> no source change, rebuild, test rerun, provider call or Gateway change.

No further development on either. No full regression, no automatic provider checks, no main merge, no S02.
Checkpoint 1 remains **HOLD**.
