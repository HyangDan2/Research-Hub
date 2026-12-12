# WO-B01-S03-HF01 REV.01 — Embedding Provider Interoperability & Retrieval Policy Correction

**Status: ACCEPTED by the PO (ENGINEERING ACCEPT / FREEZE, 2026-12-12). `b01-s03-hf01-freeze-v1` is the S03 Final Engineering Baseline.** Decisions and the Deferred Verification list: `reports/WO-B01-S03_PO_CLOSURE_ORDER.md`.

- No main merge and no production deployment.
- Production Gateway route, settings and state were not changed (sha256 compare, §7).
- NVIDIA default adoption remains a separate PO decision. The operational default model is unchanged.

## 0. Summary
| WP | Result |
|---|---|
| WP-01 Gateway embedding profile | Done. The profile now declares `input_types`, `input_type_required` and `input_type_source`, which come from the registry and the recorded model check only. It also declares `embedding_identity` and `model_revision: REVISION_UNKNOWN` with `revision_available: false`. A required role that is missing is refused (422) before any provider call. Ollama never receives `input_type`. DTA serves the same additive fields. |
| WP-02 Retrieval policy | Done. `retrieval_policies.json` and `retrieval_policy.resolve()` bind thresholds to the index fingerprint document, never to the index key. Changing a threshold re-embeds nothing (test). Product defaults are unchanged. The NVIDIA 0.30 policy is `diagnostic_candidate`: listed, never applied. |
| WP-03 Calibration | Done, PRELIMINARY DIAGNOSTIC. Stratified group K-fold (K=4), 0 provider calls. NVIDIA selects sim 0.30 in 4/4 folds. Not promoted. |
| WP-04 Unknown-revision safety | Done (AGCore workspaces and AGTools attachments). After a restart: 0 automatic reuse and 0 automatic re-embeds. State is `reindex_required`, search is keyword-only and the reason is recorded. An explicit reindex rebuilds the index. Known revisions are still reused. |
| WP-05 Product-path E2E | Server path (AGCore/AGTools → isolated HF01 Gateway → NVIDIA): PASS. Desktop path (AGCore/AGTools → DTA → Nano): PASS. Desktop path with DTA → NVIDIA: **NOT VERIFIED**, because there is no Desktop NVIDIA credential. |
| Defects found by WP-05 and fixed | (1) AGTools could not parse the Gateway's `{"embeddings": [...]}` response, so every AGTools → Gateway embedding failed. (2) The policy binding did not see the provider model behind a Gateway profile, so the NVIDIA candidate was not listed on the Server path. |
| External requests | Cumulative S03: **30/100** (HF01: 11; 19 before). No HTTP 429. |

## 1. Updated Component Manifest
| Component | Repo | Branch | SHA | New tag | Base | HF01 change |
|---|---|---|---|---|---|---|
| Gateway | AGPilot0010 | `feat/b01-s03-hf01` | `31b9de9` | `b01-s03-hf01-freeze-v1` | `70eb0c3` | Embedding profile contract only. Chat, credential, auth and routing are unchanged. **Not deployed.** |
| DTA | CDXPilot0007 | `feat/b01-s03-hf01` | `e1e5858` | `b01-s03-hf01-freeze-v1` | `12e516a` | 3 additive profile fields. Scope guard against `d3838bb`: PASS |
| AGCore | AGPilot0005 | `feat/b01-s03-hf01` | `6853511` | `b01-s03-hf01-freeze-v1` | `474686b` | WP-01 consumer, WP-02 policy, WP-04 restart safety, binding fix |
| AGTools | AGPilot0006 | `feat/b01-s03-hf01` | `7eeb4bc` | `b01-s03-hf01-freeze-v1` | `1f1096a` | WP-04 restart safety, admin reindex endpoint, Gateway response shape fix |
| Desktop | AGPilot0017 | `feat/b01-s03-hf01` | `d21acb3` | `b01-s03-hf01-freeze-v1` | `c569d38` | Pins only. The bundled engine is still Gateway `70eb0c3` `packages/hd2_inference_engine` |
| Frontend | AGPilot0011 | — | `497facc` | (S02) | — | none |

- **Candidate.** `AGPilot0017/dist/candidate-s03-hf01/HDAI.app`, provenance inside (the component SHAs above). Smoke **52/52** on alternate ports (`evidence/b01-s03/hf01/candidate_s03_hf01_smoke.json`).
- **Untouched.**
  - `dist/HDAI.app`, `candidate-s03`, the portables;
  - the S02 UAT stack (PIDs 49144/49146/49147/49156/49163, same before and after);
  - all existing tags (`b01-s03-freeze-v1`, `b01-network-freeze`, …).

## 2. Gateway Embedding Profile Contract Diff
`GET /internal/{route}/embedding-profile` keeps every existing key. Additive keys, Gateway (`gateway.py::_embedding_contract`):

| Key | Value | Source |
|---|---|---|
| `embedding_identity` | `gateway:<model ref>-><provider model>@<host>` for a custom engine, otherwise `gateway:<model ref>` | registry (no secret, no path) |
| `model_revision` | `REVISION_UNKNOWN` | never invented |
| `revision_available` | `false` | — |
| `input_types` | `["query","passage"]` only when the recorded model check says `input_type: required`, otherwise `[]` | model check |
| `input_type_required` | bool | model check; always false for `ollama` |
| `input_type_source` | `model_check` / `local_engine` / `not_declared` | — |
| `dimension_source` | `profile` | — |
| `query_template`, `passage_template` | `null` | — |
| `embedding_checked` | bool | — |

`POST /internal/{route}/embeddings` (granted path):
- An `input_type` that is not declared is dropped and never forwarded.
- A required role that is missing returns 422 `embedding_input_type_required` before any provider call. Live: 19.7 ms, no provider round trip.
- Ollama never receives `input_type`.
- The legacy and admin paths are unchanged.
- No model-name rules anywhere: AGCore and AGTools follow the profile only.

DTA (`provider_adapter/api.py`), same contract names:
- `input_type_required: null`;
- `input_type_source: protocol | not_supported`;
- `revision_available` = a declared revision exists.

Tests:
- Gateway `tests/test_b01_s03_hf01_embedding_contract.py` (4 tests). `test_embedding_profiles.py` was extended with the additive keys; the old keys are asserted unchanged.
- DTA `tests/contract/test_s03_embedding_profile.py`.

## 3. Retrieval Policy Contract
- **Files.** `AGPilot0005/app/workspace/retrieval_policies.json`, schema `hdai-retrieval-policy/v1`, and `retrieval_policy.py`.
- **Fields per policy.** `policy_id`, `version`, `status` (`product_default` / `calibrated` / `diagnostic_candidate`), `min_term_coverage`, `min_similarity`, `binds_to` or `reference_bindings`, `evidence_ref`.
- **Binding fields.** Read from the index fingerprint document; never the epoch, never a credential:
  - `semantic`, `model_id`, `dimension`, `query_input_type`, `query_prefix`;
  - `served_model`: the provider model behind a Gateway profile, from `embedding_identity`. Added by the binding fix.
- **Resolution.**
  1. A `calibrated` policy whose binding matches the active index wins.
  2. Otherwise the product default applies, with thresholds from settings (unchanged).
     - `calibration_status` is `product_default` for the Local Hash and Nano reference bindings.
     - It is `uncalibrated_for_index` for any other index, for example NVIDIA.
  3. Matching `diagnostic_candidate` policies are only listed in `evidence.policy.candidates`.
- **Exposed on every search.** `evidence.policy = {policy_id, policy_version, calibration_status, evidence_ref, candidates}`.
- **Thresholds are not part of the index key.** Swapping the policy file leaves the key and fingerprint the same and re-embeds nothing (test: at most 1 query embed call, 0 missing vectors).
- **Current registrations.**

| Policy | Status | Thresholds | Binding |
|---|---|---|---|
| `product-default` v1 | `product_default` | from settings (cov 0.5 / sim 0.55) | Local Hash; Nano `qwen3-embedding:0.6b` 1024-d with the C-1 template |
| `nemotron-3.5-embed-8b-diagnostic` v1 | `diagnostic_candidate` | cov 0.5 / sim 0.30 | `nvidia/nemotron-3.5-embed-8b`, 4096-d, query role. Never applied |

- **Live, NVIDIA via the Gateway.**
  - `policy_id product-default`, `calibration_status uncalibrated_for_index`.
  - Candidate listed after the binding fix: `evidence/b01-s03/hf01/e2e/server_gw_nvidia_policy_binding_offline.json`, resolved against the identities that the E2E run stored, with 0 calls.
- **Contract gap kept open for the PO.** A non-reference model, such as NVIDIA, runs on the Nano-scale default (0.55), which makes its semantic leg evidence-blind (U3.6). Fixing that means promoting a calibrated policy, and that is a PO decision.

## 4. Preliminary Calibration (summary)
Full report: `reports/b01-s03/HF01_PRELIMINARY_CALIBRATION_REPORT.md`. **PRELIMINARY DIAGNOSTIC — NOT FOR PRODUCTION PROMOTION.**
- **Design.** K=4 stratified group folds of 17, 17, 18 and 18 questions, each with 2 missing-information questions. Questions sharing a gold anchor stay in one fold. Thresholds are chosen on training folds only, with a pre-declared rule, and results are summed out-of-fold. 0 provider calls.
- **NVIDIA hybrid.**
  - Selected point: sim 0.30 in 4/4 folds; coverage 0.75 in 3 folds, 0.5 in 1.
  - OOF: R@10 43.5/62, FNA 15/62, MI-FA 2/8.
  - Default gate: R@10 38/62, FNA 22/62, MI-FA 2/8.
  - Candidate, full set: FNA 10/62, MI-FA 2/8. This equals U3.6.
- **Nano hybrid.**
  - Selected point: sim 0.60 under the declared objective.
  - OOF: R@10 37/62, FNA 20/62, MI-FA 3/8.
  - Default: 44.5/62, 11/62, 5/8.
  - No change is recommended; the result reflects the objective's weighting of 8 questions.
- **No common threshold works.** NVIDIA's region equals "ungated" for Nano (MI-FA 8/8). This supports per-fingerprint binding.

## 5. Unknown Revision Safety Evidence
**Mechanism**
- **AGCore** (`index_identity.reindex_required`). The active identity carries `unverified_epoch`, and the store holds vectors of the same identity minus the epoch from an earlier process. Then:
  - `backfill_vectors` and new-file embedding skip that workspace. A new file records `index_error = index_reindex_required`.
  - Hybrid search degrades to keyword with `provider_status.embedding = reindex_required`. The reason contract is unchanged (`vector_index_empty`), and the query is not embedded.
  - `index_identity_status` returns `state: reindex_required` and `reindex_reason: revision_unknown_restart`.
  - The existing `POST /{ws}/index/reindex` authorises a rebuild for the current, process-local key.
- **AGTools** (`semantic_index`).
  - A Gateway profile with `REVISION_UNKNOWN` gets a per-process epoch in its fingerprint, the same rule.
  - After a restart: `_claim_batch` returns nothing, `search` returns [] (the caller's keyword path), and `status()` returns `index_state: reindex_required` and `reindex_reason`.
  - New admin-only `POST /api/v1/settings/embeddings/reindex` authorises the rebuild.
  - Legacy private endpoints keep the C-3 rule: not configured without a revision.
  - The U3.3 test `test_unknown_revision_is_not_a_persistent_semantic_index` was updated to this contract. Its legacy assertion is kept.
- **Added:** one in-memory set, one status flag, one admin endpoint and one store query helper. **Not added:** scheduler, worker, dashboard, registry service, automatic re-index, frontend or schema change.

**Acceptance**
| Criterion | Evidence | Result |
|---|---|---|
| 0 automatic reuse of unverifiable indexes after restart | AGCore and AGTools tests; Server E2E (`after_restart.index_key_changed: true`, state `reindex_required`) | PASS |
| 0 automatic external re-embeds caused by restart | Tests: 3 worker passes plus a new upload, 0 calls. Server E2E: `after_restart.provider_calls = 0` (AGCore and AGTools); the ledger shows no send between build and explicit reindex | PASS |
| 0 cross-fingerprint reads | Restart search shows `vector_matched: false`, mode keyword; old-key vectors never compared | PASS |
| Explicit re-index works | AGCore `indexer.reindex` (API op), AGTools admin endpoint: 1 passage call each, then hybrid or semantic search hits again; idle passes afterwards make 0 extra calls | PASS |
| Keyword-only degradation with the reason recorded | `provider_status.embedding = reindex_required`, `reindex_reason = revision_unknown_restart`, file `index_error` | PASS |
| Existing revision and scope contracts kept | Full suites (§8); route scope 403 on the other route | PASS |
| Reuse kept for verified revisions | Known-revision tests; Desktop E2E (Nano digest): same key after restart, state active, only the query embedded, explicit reindex re-embeds 0 passages | PASS |
| Existing indexes and fingerprints protected | Nothing is deleted automatically, and identity rows are kept | PASS, with a note |

Note on protection:
- In the AGCore Server E2E, the explicit reindex replaced the reindexed file's chunk rows. Afterwards `stale` was `{}`, so the predecessor's unprovable vectors for that file went away.
- That is the pre-existing reindex behaviour, and it happened at an explicit request, not automatically.

## 6. Micro Fixture Manifest
Defined in `evidence/b01-s03/hf01/e2e/hf01_e2e.py` and reused unchanged by all 4 runs. **5 unique passages in total.** The 448-passage corpus was not re-embedded live.

| # | Used by | Text |
|---|---|---|
| 1 | Workspace file `hf01/출장_규정.md` | 출장 숙박비 상한은 1박 12만원이다. |
| 2 | same file | 출장비 정산은 귀임 후 30일 이내에 신청한다. |
| 3 | same file | 해외 출장 항공권은 이코노미석을 원칙으로 한다. |
| 4 | Attachment `doc_hf01_att` chunk c0 | 열 회수 환기 장치의 필터는 여섯 달에 한 번 교체한다. |
| 5 | Attachment chunk c1 | 보일러 배관 동파 방지 밸브는 영하 5도 이하에서 연다. |

- **Queries.** Workspace: "숙박비는 하루에 얼마까지 쓸 수 있나요?" (expect 12만원). Attachment: "환기 장치 필터 교체 주기" (expect c0).
- **Workspace chunking.** The production ingestor made 1 chunk from passages 1–3.
- **Attachment entry.** The attachment was registered as a completed document with these 2 chunks through the AGTools repository and store API; the PDF parser was not exercised.

## 7. Product-path E2E Record
**Server path**
- Environment: isolated HF01 Gateway candidate on the Pi.
  - `git archive 31b9de9` → `/home/pi/hf01-gw/code`, run with the production runtime venv, as user `pi`, on its own socket `/home/pi/hf01-gw/api.sock`, forwarded to `127.0.0.1:18990`.
  - State: copies of `gateway.json`, `model-checks.json` and `custom-keys.json` in `/home/pi/hf01-gw/state`.
  - Test caller tokens: fresh tokens, used only by the candidate.
  - Profile: `nv8b-hf01` (`custom/nv43ba082fdf81`, 4096-d), granted to the test route `hd2ai-beta-qa`, **in the copy only**.
- Credential: the existing `config.json` on the Pi, read by the candidate process itself, never copied or printed.
- Cleanup: the candidate was stopped, and the copies of `gateway.json`, `custom-keys.json` and `model-checks.json`, the caller tokens and the socket were removed.
- Production Gateway:
  - `gateway.json`, `model-checks.json`, `custom-keys.json` and `registry-requests.json` have identical sha256 before and after;
  - no `embedding-profiles.json` was created;
  - the service stayed active on release `b01-70eb0c3`.

**Desktop path**
- Isolated DTA, `git archive e1e5858`, on `127.0.0.1:18867`, using the Nano model with the declared digest (the U3.1 registration). Stopped after the run.

| Check | AGCore Server (NVIDIA) | AGTools Server (NVIDIA) | AGCore Desktop (Nano) | AGTools Desktop (Nano) |
|---|---|---|---|---|
| Profile and contract | `input_types [passage, query]`, required, `REVISION_UNKNOWN`, process-local identity | same, `embedding_identity …->nvidia/nemotron-3.5-embed-8b@integrate.api.nvidia.com` | `[]`, digest `ac6da0df…`, stable identity | same |
| Route grant and scope | test route only. Other route with the same token: profile 403, embeddings 403. No token: 403 | (same candidate) | — | — |
| `input_type` forwarding | index `passage`, search `query` | index `passage` (2 inputs), search `query` | none sent | none sent |
| Real embedding responses | 4/4 HTTP 200, 4096-d | 4/4 HTTP 200 on the re-run | 4/4 HTTP 200, 1024-d | 4/4 HTTP 200 |
| Retrieval | hybrid, vector-matched, top = expected passage | top chunk c0, score 0.6192 | hybrid, top = expected | top chunk c0, score 0.7616 |
| Restart | key changed, `reindex_required`, keyword-only, 0 calls | key changed, `reindex_required`, 0 hits, 0 calls | same key, active, reused (only the query embedded) | same key, active, reused |
| Explicit reindex | 1 passage call, then hybrid again; idle extra calls 0 | admin endpoint 200, 1 passage call, hits again; idle extra 0 | re-embeds 0 (vector cache) | 0 extra |
| Cross-fingerprint reads / stale hits | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Credential exposure | 0. Scanned on the Pi with the key in memory only: all E2E outputs, the ledger, the run logs, the DTA log and the candidate log; 0 files contain the key | | | |
| Result | **PASS** | **PASS** (after fix 7eeb4bc; run 1 recorded as `server_gw_nvidia_agtools_run1_defect.json`) | **PASS** | **PASS** |

- **Evidence.** In `evidence/b01-s03/hf01/e2e/`: `server_gw_nvidia_agcore.json`, `server_gw_nvidia_agtools.json`, `server_gw_nvidia_agtools_run1_defect.json`, `server_gw_contract_checks.json`, `server_gw_nvidia_policy_binding_offline.json`, `desktop_dta_nano_agcore.json`, `desktop_dta_nano_agtools.json`.
- **Which heads were exercised.**
  - The Desktop runs used AGCore `ad0cc0b` and AGTools `9a4b1fe`. The two later fixes do not touch the DTA `data[]` path or the Nano binding.
  - The final heads are covered by the full suites and the candidate smoke.
  - The Server runs used the final AGCore head without the binding fix. The binding was then verified offline against those runs' stored identities.
- **Product-path level.** These are in-process product components (AGCore `build_embedder`, ingestor, indexer, retriever and reindex operation; AGTools `semantic_index` worker, search, status and the FastAPI admin endpoint) over real HTTP to the Gateway or DTA. The AGCore and AGTools HTTP servers were not launched for these checks; the candidate smoke covers the assembled servers. None of these is a direct adapter call.

**NOT VERIFIED**
- **DTA → NVIDIA (Desktop path with NVIDIA).** There is no Desktop NVIDIA credential; the PO enters keys personally. The contract is covered by the DTA `nvidia` protocol profile, `input_types` query/passage, `input_type_source: protocol`.
- **Live PDF upload parsing into an attachment.** Not part of this WO.

## 8. External Request Ledger
- **Ledger.** `evidence/b01-s03/u36nv/pi_run/calls.jsonl`: the existing cumulative S03 ledger. Each send is reserved before it is made, the 100 cap is hard-coded, and a 429 writes a marker.
- **Before HF01:** 19 external. **WP-03:** 0 calls.

| Seq | Purpose | Inputs | HTTP |
|---|---|---|---|
| 55 | agcore.index_workspace | 1 | 200 |
| 57 | agcore.search | 1 | 200 |
| 59 | agcore.explicit_reindex | 1 | 200 |
| 61 | agcore.search_after_reindex | 1 | 200 |
| 63 | agtools.index_attachment (run 1, response not parsed: defect) | 2 | 200 |
| 65 | agtools.explicit_reindex (run 1, same defect) | 2 | 200 |
| 67 | agtools.index_attachment | 2 | 200 |
| 69 | agtools.search | 1 | 200 |
| 71 | agtools.explicit_reindex | 2 | 200 |
| 73 | agtools.search_after_reindex | 1 | 200 |
| 75 | gw.negative_missing_input_type (refused by the Gateway, provider not reached) | 1 | 422 |

- **Totals.** **External: 30/100** (HF01 11, of which 10 reached NVIDIA). LAN in HF01: 8 (Desktop path to Nano). **HTTP 429: none.** No retries.
- **Cross-check limits.** The candidate's `usage.sqlite3` does not count embeddings. The ledger, which hooks every HTTP request in the test process, is therefore the only call record.

## 9. Regression (one full suite per changed component)
| Component | Head | Result | Evidence |
|---|---|---|---|
| Gateway | `31b9de9` | 193 passed, 2 skipped | `hf01/regression/gateway_suite_31b9de9.log` |
| DTA | `e1e5858` | 110 passed; scope guard against `d3838bb` PASS | `hf01/regression/dta_suite_e1e5858.log`, `hf01/dta_scope_guard_e1e5858.json` |
| AGCore | `6853511` | 51 failed / 999 passed / 167 skipped / 63 errors. Failset = **114, identical** to the 114 baseline and to the S03 freeze failset (0 new) | `hf01/regression/agcore_suite_6853511.log`, `agcore_failset_6853511.ids` |
| AGTools | `7eeb4bc` | 250 passed, 1 skipped | `hf01/regression/agtools_suite_7eeb4bc.log` |
| Desktop candidate | `d21acb3` | smoke 52/52 | `hf01/candidate_s03_hf01_smoke.json` |

- **S02 E2E (136 checks) was not re-run (Lean policy).**
  - The HF01 code paths are inert for the S02 configuration (Local Hash or known revision): the policy resolves to `product_default` and `reindex_required` needs an unknown revision.
  - This is covered by the full suites and the candidate smoke.
- **`data/runtime_config.json`** was restored after every AGCore run.

## 10. Findings
1. **Fixed: AGTools → Gateway embeddings never worked.**
   - The Gateway's normalised response is `{"embeddings": [...]}`, and AGTools parsed only the DTA's `data[]`. U3.3 tested only the DTA shape, with mocks.
   - Fixed in `7eeb4bc`; a count mismatch is still a failure, with no hash fallback.
2. **Fixed: the policy binding was blind to the model behind a Gateway profile** (`6853511`).
3. **Open (PO): a non-reference model runs on the Nano-scale default gate.**
   - NVIDIA on the Server path resolves to `uncalibrated_for_index` with sim 0.55, so it is semantic-blind for evidence.
   - Promoting a calibrated policy needs independent verification and a PO decision.
4. **Open (PO): an unknown revision means every restart needs an explicit reindex** before NVIDIA's semantic leg is used again.
   - The external cost is one full re-embed of the corpus per explicit request (about 15 calls per 448 passages).
   - A declared, verifiable revision (PO-agreed) would allow reuse.

## 11. Backlog (out of scope, not implemented)
- Desktop NVIDIA credential path verification (DTA → NVIDIA live).
- Larger, independent missing-information set for calibration promotion.
- AGTools live document upload (PDF parsing) on the Gateway semantic path.
- A Gateway usage counter for embeddings: today embeddings are not counted in `usage.sqlite3`.
- Deploying Gateway `31b9de9` to the shared Gateway (production): not authorised here.

## 12. Constraint compliance
- **Gateway.** Production nginx, routes, SSO and cookies, and production settings were not changed. The Gateway was changed only within the embedding-profile scope; chat, credential, auth and routing code are unchanged (diff: `capabilities.py` +4 and `gateway.py` embedding functions only).
- **DTA.** Chat and credential code is frozen; scope guard PASS.
- **Model checks and consoles.** No automatic model check (`GATEWAY_AUTO_MODEL_CHECKS` unset on the candidate). No DTA console Test, Discovery or Testbench.
- **Credentials.** None in git, logs, evidence or CLI arguments. Tokens were passed in 0600 files and removed afterwards.
- **Out of bounds, untouched.** The user's `dist/HDAI.app` and its ports, the S02 UAT stack, Pi production state, and the beta-qa bridge.
- **Repos and tags.** No main merge, no deployment, no tag moved or deleted.
- **Process.** No subagents. No paid provider. No snapshot regenerated. No corpus or gold change.
