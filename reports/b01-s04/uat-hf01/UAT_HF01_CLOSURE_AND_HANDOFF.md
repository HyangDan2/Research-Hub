# WO-B01-S04-UAT-HF01 — Maintenance Handoff, RCA, Correction & QA/PO Handoff

- **Work Order**: `WO-B01-S04-UAT-HF01` (Finding `UAT-S04-001`)
- **Maintenance Engineer**: Antigravity (S04 Maintenance & UAT Hotfix Owner; Codex CHECKED OUT to S05)
- **Baseline**: `b01-s04-core-hf02-qa1` (preserved untouched for rollback)
- **New Candidate**: `b01-s04-uat-hf01-qa1`
- **Finding Status**: **FIXED IN CANDIDATE / PENDING REAL-PROVIDER & WINDOWS PO RETEST** (Finding stays OPEN until real-provider E2E and PO Windows UAT confirm)
- **Main Merge / Production Deploy**: **HOLD**

---

## 1. Regression Audit (WP-00)

Audited frozen HF02 pins (`AGCore b34bca0`, `Desktop db9a71a`, `Frontend 038e79b`, `DTA e1e5858`, `Engine 70eb0c3`):

| Contract | Status | Finding |
|---|---|---|
| AGCore readiness ownership (`GET /api/v1/agent/status`) | PASS | Single verdict built from DTA `/ready` (`routes.chat.ready`) + `/internal/provider-adapter/limits`. Fail-closed; mock never ready. |
| Shell has no duplicate readiness engine | PASS | `/profile.js` sets `gateway.chatApi = "/api/v1/agent"`; shell proxies `/api/v1/*` unchanged. |
| No `model=route` leakage | PASS | AGCore sends no `model` in chat body; DTA uses assigned `chat` route model. |
| DTA `/ready` & `/limits` contract | PASS | Returns `model_not_assigned`, `model_disabled`, `external_transfer_not_authorized`, `credential_not_configured` (credentials are memory-only; restart requires re-entry). |
| Canvas feature flag vs AGCore backend | **DRIFT** | Desktop `/profile.js` set `features.canvas: true` and `assemble_b01.sh` set `VITE_ENABLE_CANVAS=true`, while `hdai/supervisor.py` never enables `AGCORE_CANVAS_ENABLED` -> guaranteed HTTP 503 `canvas_disabled`. |
| Windows host proxy vs loopback IPC | **HARDENING GAP** | `hdai/shell.py` used `trust_env=False`, but `AGCore` (`httpx.AsyncClient` default `trust_env=True`) did not receive `NO_PROXY=127.0.0.1,localhost,::1` from `supervisor.py`. |

---

## 2. Root Cause Analysis (WP-01 & WP-02)

1. **UAT-S04-001 (Frontend Stale Readiness + Opaque Error)**:
   - `AGPilot0011/hd2ai-beta/src/App.tsx` called `checkServer()` only once on mount and on manual refresh icon click.
   - Because Desktop model configuration happens out of band in the separate DTA console (`http://127.0.0.1:8767`, opened via `target="_blank"`), switching back to HDAI left `serverReady = false` and kept the banner `"서버 모델 설정이 아직 준비되지 않았습니다."`, blocking chat submission.
   - Additionally, `App.tsx` discarded AGCore's `reason` code (`model_not_assigned`, `external_transfer_not_authorized`, `credential_not_configured`, `model_runtime_unavailable`), making genuine DTA configuration/proxy failures indistinguishable from stale UI state.
2. **Windows Loopback Proxy Risk (Secondary Hardening)**:
   - On Windows environments with `HTTP_PROXY` / `HTTPS_PROXY`, AGCore's loopback requests to `http://127.0.0.1:{dta_port}` could be routed through the system proxy if `NO_PROXY` omits `127.0.0.1,localhost`, causing `model_runtime_unavailable`.
3. **Canvas HTTP 503 (WP-02 — Confirmed Independent of Readiness)**:
   - Desktop profile advertised `features.canvas = true`, triggering Frontend Canvas initialization against AGCore `/api/v1/canvas/*`, which returned `503 canvas_disabled` because Canvas is S06 scope and intentionally disabled in Desktop `supervisor.py`. Canvas 503 does not feed `/api/v1/agent/status`.

---

## 3. Engineering Corrections (WP-03)

Minimal, fail-closed corrections on isolated branch `fix/b01-s04-uat-hf01`:

| Component | Base SHA | New SHA | Summary |
|---|---|---|---|
| `AGPilot0011` (Frontend) | `038e79b73bd4a458755411a411ab72ebc9566e42` | `31ba4948bfdd8500cc537e4393320eb044315b9b` | Re-read `${chatApi}/status` on window `focus`/`visibilitychange` and every 5 s while `serverReady === false`; append validated AGCore `reason` code to notice. Still strictly fail-closed (`ready === true` only). |
| `AGPilot0017` (Desktop) | `db9a71a50f56092b64b1483650b7eb2d49f54431` | `d2263a12465f0b2260bb153a7c9171889643a4ac` | Set `features.canvas: false` in `hdai/shell.py` and `VITE_ENABLE_CANVAS=false` in `scripts/assemble_b01.sh`; enforce `NO_PROXY=127.0.0.1,localhost,::1` on loopback child envs (`agcore`, `agtools`, `shell`) without altering DTA outbound proxy; pin Frontend SHA + add 2 contract tests. |

Unchanged components: `AGCore (b34bca0)`, `AGTools (01f212b)`, `DTA (e1e5858)`, `Engine (70eb0c3)`, `Gateway (31b9de9)`.

---

## 4. Verification Matrix (WP-04)

| Gate | Scenario | Result | Evidence |
|---|---|---|---|
| G01 | No model configured -> Not Ready | **PASS** | Local stack + packaged macOS runtime: `DTA /ready` 503 (`model_not_assigned`), `Shell /api/v1/agent/status` 200 (`ready=false, reason=model_not_assigned`). |
| G02 | Provider connect & Chat assignment | **PASS** | Local mock OpenAI-compatible provider registered + assigned to `chat` route (`201` / `200`). |
| G03 | AGCore Readiness transition | **PASS** | `Shell /api/v1/agent/status` transitioned to `ready=true`, `context_tokens=16384`, `max_output_tokens=2048`. |
| G04 | Frontend Ready reflection | **PASS (Static/Build)** | `tsc --noEmit` PASS; packaged bundle `/assets/index-DCFKqgO-.js` contains `visibilitychange` + focus refresh; interactive Windows browser check pending PO UAT. |
| G05 | Model switch updates status | **PASS** | Switching `chat` route to model #2 immediately reflected `model_label=mock-chat-2`, `context_tokens=32768`, `revision=4`. |
| G06 | Credential / transfer-auth missing -> Not Ready | **PASS** | Cloud model returned `ready=false` with `external_transfer_not_authorized`, then `credential_not_configured`. |
| G07 | Inactive/cleared route blocked | **PASS** | `DELETE /api/routing/chat` -> `ready=false, reason=model_not_assigned` (no fallback). |
| G08 | Real LLM Chat | **BLOCKED (NOT RUN)** | No PO-approved real provider credential / call ledger in this session. |
| G09 | Real Agent Tool Calling | **BLOCKED (NOT RUN)** | Depends on G08 real provider. |
| G10 | Restart credential lifecycle | **PASS** | Restarted stack with same `state_dir`: memory-only cloud credential cleared -> `ready=false, reason=credential_not_configured`. |
| G11 | Canvas 503 root cause & isolation | **PASS** | `/profile.js` returns `features.canvas=false`; direct `/api/v1/canvas/artifacts` returns `503 canvas_disabled` with zero impact on `/api/v1/agent/status`. |
| G12 | Windows Portable runtime path | **PARTIAL (Package Integrity PASS; Windows host run PENDING)** | `HDAI-B0.1-win-x64.zip` assembled & integrity-verified (`HDAI.cmd`, `shell.py`, `supervisor.py`, Frontend `31ba494`); live Windows execution pending PO host. |
| G13 | S04 Core regression | **PASS** | Frontend: `test:markdown` (7/7), `test:canvas` (73/73), `test:knowledge` (6/6), `tsc --noEmit` PASS. Desktop `pytest`: 51 passed, 1 pre-existing baseline failure (`test_release_manifest_matches_assembly_pins`: S03-HF01 DTA pin vs S01 `network_freeze`). |

---

## 5. Muse Independent QA Handoff (§11)

- **Review Scope (targeted)**:
  - `AGPilot0011` `038e79b..31ba494` (`hd2ai-beta/src/App.tsx`)
  - `AGPilot0017` `db9a71a..d2263a1` (`hdai/shell.py`, `hdai/supervisor.py`, `scripts/assemble_b01.sh`, `release-manifest.json`, `tests/test_shell_contract_r1.py`)
- **Confirm**: Fail-closed readiness preserved; no duplicate readiness logic in Shell; Canvas disabled cleanly without S06 work; loopback `NO_PROXY` does not break DTA outbound proxy; SHA-256 matches `RELEASE_MANIFEST.json`.
- Do not repeat full S04 QA.

---

## 6. S05 Forward-Port Handoff (§12)

- **Forward-port required**: **YES** (both `AGPilot0011` `31ba4948bfdd8500cc537e4393320eb044315b9b` and `AGPilot0017` `d2263a12465f0b2260bb153a7c9171889643a4ac` touch shared Frontend/Desktop files).
- **Architecture / Security Contract Delta**: None. Fail-closed readiness and S06 Canvas boundary remain intact.
- **Action**: After Muse QA PASS, cherry-pick both commits onto S05 (`feat/b01-s05-adaptive`) via Codex; Antigravity did not touch S05 branches.

---

## 7. PO UAT Retest Guide (Windows x64 Portable)

1. Download `HDAI-B0.1-win-x64.zip` from release `b01-s04-uat-hf01-qa1` and verify SHA-256:
   `Get-FileHash -Algorithm SHA256 HDAI-B0.1-win-x64.zip` -> `13ae629327f0a15090f48fab6aa6dac841ca867f4d560195bcaf00fb7ecaea5a`
2. Extract to a fresh directory and start with a clean state dir:
   `HDAI.cmd --state-dir C:\hdai-uat-hf01 start`
3. Open `http://127.0.0.1:8780`:
   - Confirm notice shows `서버 모델 설정이 아직 준비되지 않았습니다. (model_not_assigned)` and browser Console has **zero** Canvas 503 errors.
4. Click **Model Settings (DTA)** (`http://127.0.0.1:8767`):
   - Register your approved Provider/Model, check **External Transfer Authorized** (for Cloud models), enter API Key, and assign the model to the **Chat** route.
5. Switch back to the HDAI tab (`http://127.0.0.1:8780`):
   - Within ~1–5 seconds (without reloading), the status should switch to **에이전트 게이트웨이 연결됨** and the Send button should enable.
   - If it remains Not Ready, copy the `(reason)` code shown in the banner and the JSON from `http://127.0.0.1:8767/ready` and `http://127.0.0.1:8780/api/v1/agent/status` (no credentials).
6. Run one real chat turn (G08) and one tool-calling turn (G09) under the PO call ledger (stop on first HTTP 429).
7. Rollback: stop `hf01` and revert to `b01-s04-core-hf02-qa1` (untouched).
