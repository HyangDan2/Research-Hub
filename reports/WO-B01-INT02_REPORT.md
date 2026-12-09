# WO-B01-INT02 — Final Assembly & UAT Preparation

- Date: 2026-12-09 · Assignee: Claude · Release Authority: PO
- AGCore and Desktop code are **frozen** at `a362612` / `84203d5` (PO, 2026-12-09).
- Pickle follow-up: superseded. On 2026-12-09 the PO allowed Claude to modify the Gateway. Claude fixed the Chat filter, the Embedding status and O-2 on `feat/b01-net01-fix` `eb65ebc`. Pickle's `feat/b01-net01` (`5806381`) is untouched. DTA unchanged (`d3838bb`). See `evidence/b01-int02/net01-fix/`.
- O-2 fix (auto model check default OFF) is in `eb65ebc` and on the isolated Pi candidate. Shared Gateway cutover still needs separate PO approval.
- Gate: Checkpoint 1 HOLD. Shared Gateway Cutover, S02, main merge and production deployment are **HOLD**.
- Model and provider calls: **0**. No connection tests, capability probes, auto model checks, inference evaluations or benchmarks were run. Real LLM use is reserved for the PO UAT scenario.
- Evidence: `evidence/b01-int02/`. Reused, not repeated: HF02 (`evidence/b01-s01/hf02/`) and Pickle's NET01 PASS evidence (`handoffs/HANDOFF_B01_NET01_TO_CLAUDE.md`, INT01–INT06).

## 1. HF02 review items

| Item | Result |
|---|---|
| HF02-B1 (false "unverified save" notice) | **Fixed, minimal scope.** AGCore `a362612`. `truthfulness` maps the tool-message name (`workspace.<op>`, and pre-HF02 `builtin.workspace_<op>`) to its capability before the check. Unverified claims are still corrected. `test_b01_int02_truthfulness_names.py` 7 passed; the existing truthfulness suite 4 passed. |
| HF02-B2 recovery / B4 conversation state | Moved to **S02 Backlog** (not changed) |
| HF02-B3 grounded synthesis | Moved to **S03 Backlog** (not changed) |
| Rule / permission / approval compatibility after the namespace change | **0 differences.** Tool policy: 14 workspace tools × 9 services, covering all 3 profiles (`admin-full`, `chat-only`, `public-safe`) = 126 checks. Rules: 7 deny/allow/approval rule shapes on bare `workspace_*` patterns × 14 = 98 checks. Old (`builtin.workspace_<op>`) and new (`workspace.<op>` + capability) outcomes are identical (`rule_policy_compat.py` / `_result.json`). No stored rule in local Desktop data uses tool patterns. |
| 114 regression backlog | Not changed |
| Desktop dependency lock | Kept (`runtime/python-runtime.lock`, unchanged; NET01 DTA dependencies unchanged) |
| AGCore/AGTools lock merge, runtime refactoring | Not done |

## 2. Integrated SHAs (HF02 + NET01)

| Component | Repo / branch | SHA |
|---|---|---|
| AGCore | AGPilot0005 `feat/b01-s01` | `a362612d56f0bdb3bf3351e5e1ccaf0800a9221c` (HF02 final + B1) |
| Desktop assembly | AGPilot0017 `feat/b01-s01` | `84203d5b` (pins updated) |
| Gateway | AGPilot0010 `feat/b01-net01-fix` | `eb65ebc59b35c3364163f8e9a83e85ae4418e8f3` (PO review fix on Pickle `5806381`) |
| Inference engine (Desktop) | AGPilot0010 `packages/hd2_inference_engine` | `5806381939592b0ec5d2ae85fb20d381d8b4dd26` (tree identical at `eb65ebc`) |
| DTA | CDXPilot0007 `feat/b01-net01` | `d3838bbf884bda04e66be828f042a0d3f20430b6` (Pickle delivery) |
| AGTools | AGPilot0006 `feat/r36-pre` | `a3fa49a` (frozen) |
| Frontend | AGPilot0011 `feat/b01-s01` | `705e8aa` (frozen) |

S02 is excluded (no S02 results exist). DTA was not modified by Claude. The Gateway was modified only on `feat/b01-net01-fix`, with PO approval: the Chat filter, the Embedding status and O-2.

## 3. HDAI Desktop integrated candidate

- `AGPilot0017/dist/candidate/HDAI.app`; the existing `dist/HDAI.app` is untouched. Provenance: `HDAI_ASSEMBLY_PROVENANCE.json`, with 0 uncommitted assembly inputs.
- **Real runtime SHAs:** the installed `hd2_inference_engine` and `provider_adapter` are byte-identical to `5806381` and `d3838bb`. The AGCore/AGTools/DTA component trees come from `git archive` of the pinned SHAs. All four processes run from the bundle: their cwd is in the bundle and `lsof` shows 0 files opened from the source checkouts or the shared `.venv`.
- **Changed-part regression:**
  - AGCore full suite at `a362612`: 689 passed / 51 failed / 63 errors. The failset is identical to the 114 baseline (`suite_a362612_failset.ids`), with 0 new failures.
  - Selected 134/134. HF02 + INT02 tests passed.
- **Integrated product smoke** (real app, alternate ports, temporary state, no LLM): **20/20 PASS** (`hdai_smoke_result.json`). It covers the shell (AGCore, AGTools and DTA all ok), the frontend, the desktop session, Workspace/Binding, R-01/R-02 through the API, a clean stop with **0 orphans and all ports released**, and **user data unchanged**.
- **NET01 DTA in the product:** `/health` 200 (version 0.2.0, bind 127.0.0.1). `/ready` 503 because no model is assigned, which is expected with an empty registry. The console APIs `/api/dashboard`, `/api/models` and `/api/routing` return 200 with the browser session and 403 without it.
  - The routing readiness shows `chat`, `embedding` and `reranking` as `model_not_assigned`.
  - Provider, embedding, rerank, probe and model-check calls in all service logs: 0.
  - The LAN boundary, diagnostics classification and console UI rely on Pickle's NET-04/05 PASS evidence and were not repeated.

## 4. HD2AI Beta integrated candidate (Pi, isolated) — READY

The candidate was applied after Pi access was restored (2026-12-09). Only the isolated AGCore candidate changed. The production Beta, `hd2lab-agcore-public`, the shared Gateway and nginx were not touched: all four were `active` before and after.

| Component | Unit / location | Runtime SHA verification |
|---|---|---|
| AGCore | `hd2lab-int05-agcore` :18200, cwd `/var/lib/hd2lab-int05-beta/agcore-a362612` | `a362612`. `git archive` payload, sha256 582/582 OK. Process cwd and PYTHONPATH point to `agcore-a362612`. Health 200, `runtime_engine: langgraph_r1`, `gateway_connected: true` |
| Gateway | `hd2lab-gw-int03-cand`, UDS `/run/hd2lab-gw-int03/api.sock` | `5806381`. 53/53 files hash-identical. The AGCore candidate's `AI_GATEWAY_SOCKET` points to this candidate socket |
| AGTools | `hd2lab-int05-agtools` :18006 | `a3fa49a`. 144/144 files hash-identical |
| Frontend | `/var/lib/hd2lab-int05-beta/frontend` | `705e8aa` deployed bytes (INT05 verification reused, unchanged) |

- Isolation is the same as INT05:
  - egress allowed to localhost only, `NoNewPrivileges`, `PrivateTmp`
  - candidate-only state, Gateway token read-only via `LoadCredential`
  - candidate env `agcore-a362612.env`: the same keys as the INT05 env, with only the code path changed
  - Runtime venv is the existing `/opt/hd2lab-r32/agcore-venv` (no dependency change since `71b737a`).
- Tool names in the Pi runtime: an offline registry dump of `agcore-a362612` in the same venv shows 25 tools. The 14 workspace tools are all `workspace.<op>` with wire `workspace_<op>` and source `builtin`. No `builtin.*` names remain and there are no wire collisions.
- Rollback: `agcore-71b737a` and `agcore.env` were kept unchanged. To roll back, restart the transient unit with those.

## 4a. Existing user rules — namespace compatibility (Pi Beta stored data, read-only)

- `/var/lib/hd2lab-agcore/tool_policy.json` has profiles `admin-full`, `beta-r2` (custom, bound to `hd2ai-beta`), `chat-only` and `public-safe`. The `beta-r2` profile lists the 13 bare `workspace_*` names.
- `rule_policy_compat.py` with `COMPAT_POLICY_FILE` set to that stored policy: 14 tools × 11 services = **154 policy checks with 0 differences**, and 98 rule checks with 0 differences (`rule_policy_compat_beta_stored.json`). The bare-name profile still applies through the capability.
- No stored rule (`tools.deny`, `tools.allow`, `tools.approval_required`) exists in Beta state or Desktop user data.
- Old names appear only in history: `trajectory.db` (display history) and `workflow_ledger.db` (2 rows, both `succeeded`, not resumable). These are records and were **not altered**.

## 5. PO UAT request

Desktop candidate (ready):
- [ ] Quit the running B0.1 app, then start `dist/candidate/HDAI.app`. Check that the UI and session load.
- [ ] In the DTA console (`/models`), check the readiness display for Chat / Embedding / Reranking. Register a model if desired; the private LAN address needs the explicit `private_network_authorized` approval.
- [ ] Workspace: check the " Project A " trim, open-folder, file read/write, and that disconnect keeps the source files.
- [ ] **PO-approved LLM scenario:** ask the agent to save a short note into the workspace. Check that the tool trace shows `workspace.create_file`/`workspace.create_document`, the file exists, and **no "unverified save" warning** appears (HF02-B1).
- [ ] Quit the app and check that no HDAI processes remain.

Beta candidate (ready, isolated):
- [ ] The same Workspace and save scenario against the isolated candidate (AGCore :18200 via the candidate Gateway). It is not connected to nginx; exposing it for browser UAT is a configuration change that needs PO approval.

Decisions requested from the PO:
- Promote the Desktop candidate to `dist/HDAI.app`.
- Beta cutover.
- Shared Gateway cutover (NET01).
- Stage 01 closure.
