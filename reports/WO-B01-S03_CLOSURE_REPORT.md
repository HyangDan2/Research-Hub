# WO-B01-S03 REV.01 — Closure Report (RAG / Embedding / Index / Retrieval Contract & Quality)

Date: 2026-12-12. Status: **S03 ENGINEERING CLOSED (PO CLOSURE ORDER, ENGINEERING ACCEPT / FREEZE).** Final baseline: `b01-s03-hf01-freeze-v1` (§9). Formal closure pending PO UAT and Deferred Verification: `reports/WO-B01-S03_PO_CLOSURE_ORDER.md`.
- No main merge, no production deployment, no S04 work.
- The S02 UAT environment, its candidate, portable builds, state directory and freeze tags are unchanged.

## 1. Final Component Manifest
| Component | Repo | Branch | SHA | Freeze tag (new) | Change in S03 |
|---|---|---|---|---|---|
| AGCore | AGPilot0005 | feat/b01-s03 | `474686b` | `b01-s03-freeze-v1` | U3.1 embedding role and template, U3.2 index identity, U3.4 B3 validator and guards, U3.5 GC report |
| AGTools | AGPilot0006 | feat/b01-s03 | `1f1096a` | `b01-s03-freeze-v1` | U3.3 vector identity and gateway route |
| DTA | CDXPilot0007 | feat/b01-s03 | `12e516a` | `b01-s03-freeze-v1` | U3.1 embedding profile endpoint and query template; U3.6 console identity fields. Chat and credential unchanged |
| Desktop | AGPilot0017 | feat/b01-s03 | `c569d38` | `b01-s03-freeze-v1` | Pins only |
| Frontend | AGPilot0011 | feat/b01-s02 | `497facc` | (S02 tag) | none |
| Gateway | AGPilot0010 | fix/b01-uat-hf03.1 | `70eb0c3` | `b01-network-freeze` | none (frozen) |

- Candidate bundle: `AGPilot0017/dist/candidate-s03/HDAI.app`, with `assembly-provenance.json` inside. Smoke 52/52.
- No existing tag was moved or deleted. No S03 portable ZIP was built; that was not requested.

## 2. PO decisions C-1..C-6: implementation status
| Decision | Status | Evidence |
|---|---|---|
| C-1 instruct query template (Nano default, applied once, passages raw, no `input_type`) | Done. The template is in the DTA profile, in the contract and in the fingerprint (`query_prefix`). Live parity: cosine 1.0 against snapshot v1 | U3.1 record, `u31/u31_live_parity.json` |
| C-1 LARGE_SINGLE regression tracking | **Still −0.0625 (2/32)**: raw 0.656, instruct 0.594 | KPI report §1 |
| C-2 GC: 86,400 s grace (min 3,600), report-only, no TTL delete | Done. Dry run: 11 docs, 2 candidates, 9 protected, idempotent, registry unchanged. **No deletion performed** | U3.5 record, `u35/gc_dry_run_report.json` |
| C-3 fingerprint v1 with guard | Done. Full canonical document and SHA stored; collisions fail closed; `REVISION_UNKNOWN` never reused across processes. All 5 mandatory tests present | `docs/B01-S03_EMBEDDING_FINGERPRINT_SCHEMA.md`, U3.2/U3.3 records |
| C-4 B3 deterministic validator only | Done. 0 grounded dispatch, 0 system tool calls, 0 forced argument mutation, 0 answer replacement. Invalid, stale and unauthorized detection PASS. No evaluator LLM | U3.4 record |
| C-5 agent baseline, Phase A and B | **NOT VERIFIED**. No credential or model was provided; no substitute reported | KPI report §4 |
| C-6 gate defaults kept; offline sweep | Done. Defaults unchanged (coverage 0.5, similarity 0.55) | KPI report §1 |

## 3. KPI summary (full detail in `reports/WO-B01-S03_KPI_REPORT.md`)
- **Semantic hybrid R@10:** SMALL 0.714, MEDIUM 0.750, LARGE_SINGLE 0.594, MULTI_FILE 0.813.
  - All targets are met, but only at the U3.0 baseline values; there is no improvement over U3.0.
  - No bucket is below keyword. LARGE_SINGLE is equal to keyword, not above it.
- **Latency:**
  - Query embedding p50 258 ms; cached retrieval p50 13 ms (live) and 7–8 ms (replay).
  - Search E2E: cold 744 ms, warm p50 270 ms.
  - Index build: SMALL 89 s; full corpus about 2,147 s of Nano time.
- **Identity:** 0 cross-fingerprint reads, 0 stale hits. Missing-information accuracy: 3/8.
- **Agent cold and warm E2E:** NOT VERIFIED.

## 4. Gate recommendation (C-6, recommendation only, nothing applied)
1. **Keep the defaults for B0.1.** The sweep shows the gate is the only protection against missing-information false acceptance. Held-out sets are 2–7 questions per bucket, which is too few to justify a change.
2. **Candidate for a later corpus version (v2):** a per-mode similarity floor of **0.45** for semantic modes (coverage 0.5).
   - It was the best calibration point for LARGE_SINGLE.
   - It raises vector held-out R@10 from 0.75 to 1.00 with no added false acceptance.
   - It must be validated on new questions in a new corpus version, never on v1 held-out.
3. False no-answers at the default gate are 1–4 per bucket (rate 0.06–0.29). That is the main quality cost of the gate, and it should be weighed with the agent baseline (C-5) once that is measured.

## 5. Evidence index
| Item | Path |
|---|---|
| Contract lock and U3.0 baseline | `docs/WO-B01-S03_CONTRACT_LOCK.md`, `reports/B01-S03_U30_BASELINE_REPORT.md` |
| Fingerprint schema | `docs/B01-S03_EMBEDDING_FINGERPRINT_SCHEMA.md` |
| Unit records | `reports/b01-s03/U3.1_RECORD.md` … `U3.6_RECORD.md` |
| DTA scope guard | `evidence/b01-s03/u31/dta_scope_guard_25a3a81.json`, `evidence/b01-s03/u36/dta_scope_guard_final.json` (PASS vs `d3838bb`) |
| GC dry run | `evidence/b01-s03/u35/` |
| Final KPI, sweep and identity probe | `evidence/b01-s03/u36/final_v1/`, `kpi_table.json`, `identity_switch_probe/` |
| Live latency and ledgers | `evidence/b01-s03/u36/live_latency.json`, `live_ledger/` |
| Regression | `evidence/b01-s03/u36/agcore_suite_474686b.log`, `agcore_failset_474686b.ids`, `e2e/`, `candidate_s03_smoke.json` |

## 6. Provider usage (cumulative, S03)
- **LAN (Nano):** U3.0 101, U3.1 2, U3.6 38, for a total of 141. All HTTP 200, one at a time.
- **External: 0 of 100. HTTP 429: none.** No paid provider was used.

## 7. Open items for the PO
1. **Agent baseline (C-5, Phase A and B): NOT VERIFIED.** It needs a chat credential and model from the PO. Run Phase A on an isolated S02-frozen stack and Phase B on the S03 final heads, paired, with external cap 100.
2. **LARGE_SINGLE instruct regression (−2/32).** Decide whether to keep a single template or allow a per-bucket or document-size policy (S04 or later).
3. **A template, revision or chunk change forces a full re-index.** On the Nano that is about 36 minutes per 448 passages, run in the background. Search is keyword-only until it completes (`index_building`).
4. **Declare the revision and dimension when registering the embedding model in DTA.** The console has the fields since `12e516a`. Otherwise `REVISION_UNKNOWN` means AGCore re-embeds after every restart.
5. **Server route parity.** The Gateway `70eb0c3` profile exposes no `input_types`, template or revision (frozen). On the Server, AGCore therefore needs `EMBEDDING_QUERY_TEMPLATE`, and the identity is `REVISION_UNKNOWN`.
   - Embedding on the Server is unverified at the product level (no server deployment in S03).
   - Desktop uses the DTA profile, verified by the route probe and live parity.
6. **AGTools legacy private embedding endpoint.** It is kept and reported (`connection=legacy_private_endpoint`).
   - Desktop AGTools is not wired to DTA embedding, which avoids extra Nano load; it uses the hash document index.
   - PO decision needed on wiring it or removing the endpoint.
7. **`_grounded_step` and the ABSTAIN replacement code are now unreachable** (guarded). Removal is proposed for a later cleanup WO; it was not done here, to stay in scope.
8. **GC actual deletion** remains unapproved (C-2). Only report mode exists.
9. **No S03 portable ZIPs and no Windows verification** in this WO.

## 8. Addendum (2026-12-12): Nano 0.6B vs NVIDIA nemotron-3.5-embed-8b
Record: `reports/b01-s03/U3.6_NV_COMPARISON_RECORD.md`. Evidence: `evidence/b01-s03/u36nv/`.

- **Shared Gateway (QA), read-only:**
  - `custom/nv43ba082fdf81` is registered and has a PO model check: 4096-d, `input_type` required.
  - No embedding profile exists and no route has an embedding assignment.
  - The NVIDIA credential (`key_ref nvidia`) is reusable.
  - Nothing on the shared Gateway was changed (state hashes identical).
- **NVIDIA facts:**
  - 19 external calls, no 429. L2-normalized; revision not exposed (`REVISION_UNKNOWN`).
  - The full corpus embeds in 39 s against about 2,147 s on the Nano.
  - Independent snapshot `nv8b-v1` and fingerprint; cross-fingerprint reads 0.
- **Quality:**
  - Under the default gate, NVIDIA is worse in 3 of 4 buckets (hybrid R@10 0.571 / 0.500 / 0.750 / 0.625 against Nano 0.714 / 0.750 / 0.594 / 0.813).
  - The cause is the gate's absolute 0.55 similarity threshold: NVIDIA's top-1 cosine never exceeds 0.51.
  - Ungated, NVIDIA ranks as well as or better than Nano (MRR higher in MEDIUM, LARGE and MULTI; equal in SMALL).
  - On its own scale (sim 0.30) it beats Nano on SMALL, and on LARGE it is ahead with or without the gate, with fewer missing-information false acceptances.
  - This is diagnostic only; the defaults are unchanged.
- **Additional open PO items:**
  - NVIDIA on the Server route is blocked by the frozen Gateway profile (no `input_types`).
  - The evidence gate must be calibrated per model or fingerprint before any NVIDIA adoption.
  - With `REVISION_UNKNOWN`, NVIDIA re-embeds after every restart (external quota).
  - Desktop NVIDIA through DTA is compatible by contract but not verified live.

## 9. Addendum (2026-12-12): WO-B01-S03-HF01 REV.01 — re-freeze `b01-s03-hf01-freeze-v1`
Full record: `reports/WO-B01-S03-HF01_REPORT.md`. Calibration: `reports/b01-s03/HF01_PRELIMINARY_CALIBRATION_REPORT.md` (PRELIMINARY DIAGNOSTIC — NOT FOR PRODUCTION PROMOTION).

**Updated component manifest**
| Component | Branch | SHA | Tag |
|---|---|---|---|
| Gateway | `feat/b01-s03-hf01` | `31b9de9` (base `70eb0c3`) | `b01-s03-hf01-freeze-v1`. Embedding profile only; **not deployed** |
| DTA | `feat/b01-s03-hf01` | `e1e5858` | `b01-s03-hf01-freeze-v1` |
| AGCore | `feat/b01-s03-hf01` | `6853511` | `b01-s03-hf01-freeze-v1` |
| AGTools | `feat/b01-s03-hf01` | `7eeb4bc` | `b01-s03-hf01-freeze-v1` |
| Desktop | `feat/b01-s03-hf01` | `d21acb3` (pins) | `b01-s03-hf01-freeze-v1` |

- **Candidate.** `AGPilot0017/dist/candidate-s03-hf01/HDAI.app`, smoke 52/52. The `b01-s03-freeze-v1` tags and `candidate-s03` are unchanged.
- **NVIDIA nemotron-3.5-embed-8b is now a supported semantic provider on the Server path.** Verified through an isolated HF01 Gateway candidate, on a test route granted in a state copy only; production state is unchanged.
  - The operational default model is unchanged (Nano / Local Hash).
  - The NVIDIA gate 0.30 is a diagnostic candidate only.
- **Unknown-revision restarts** no longer re-embed automatically. The index waits in `reindex_required` (keyword-only) for an explicit reindex.
- **NOT VERIFIED.** Desktop DTA → NVIDIA (no Desktop credential).
- **External requests.** Cumulative S03: 30/100, no HTTP 429.
- **STOPPED at the Final Gate.** NVIDIA default adoption is a separate PO decision.
