# B0.1 S03 U3.0: Baseline and Contract Lock Report

Date: 2026-12-12. WO: WO-B01-S03 REV.01. Status: **U3.0 done. STOPPED at the PO checkpoint.**

Contract: `docs/WO-B01-S03_CONTRACT_LOCK.md`. Evidence: `evidence/b01-s03/u30/`.

## 1. Summary
| Item | Result |
|---|---|
| Product source change | **None.** AGCore `fcf831e`, AGTools `320cd1d` and DTA `d3838bb` are unchanged. `feat/b01-s03` was opened at those SHAs |
| Nano route (U3.0-A) | **AVAILABLE and verified through DTA.** `qwen3-embedding:0.6b`, revision = Ollama digest `ac6da0df…`, 1024-d, L2, deterministic, DTA = node bit-identical. **`input_type` is not carried** (422); the role must be a query prefix |
| Evaluation corpus | Synthetic, deterministic, 15 files, 4 buckets, 74 questions (70 retrieval + 4 agent-only). `corpus_sha256 c139d7b8…`, `query_set_sha256 5ba88aa6…` |
| Retrieval baselines | Keyword, Local Hash hybrid/vector, Semantic hybrid/vector (raw and instruct query): **measured** in every bucket |
| Direct Reading baseline | **Structural cost measured** (tokens and `read_file` calls). **Accuracy, tokens and dispatches with a real chat LLM: NOT MEASURED.** This needs a free chat route and a PO-entered credential (§6, C-5) |
| Autonomous Selection baseline | NOT MEASURED (same reason) |
| Snapshot (U3.0-C) | `snapshot/v1`: 586 vectors (448 passage, 138 query), manifest SHA256 `ff9dea19…`. A replay on the locked snapshot made **0 provider calls** and gave **identical metrics** |
| Call ledger (U3.0-B) | LAN (Nano) sends: 11 for the route check + 90 for the snapshot = **101**. **External sends: 0 / 100.** HTTP 429: none |
| Grace period | Proposed 24 h, report-only (Contract Lock §7) |
| DTA scope guard | Method locked (Contract Lock §8). No DTA change yet |
| S02 UAT environment | Not touched. UAT guide and R1 report updated for the §0.1 policy (text only) |

## 2. Nano embedding route verification (U3.0-A)
See Contract Lock §2 for the full table. Evidence: `nano_route_verification.json`.

- **Method.**
  - An isolated DTA was started from the `d3838bb` git archive on :18867, with its own registry and token.
  - It was registered exactly like the U2.6 `qwen-embedding` entry and assigned to the embedding route.
  - Real embeddings were then sent through `/internal/provider-adapter/embeddings`.
  - Neither the S02 UAT DTA (18767) nor the user's DTA (8767) was used.
- **Real answers.**
  - Two passages and two queries returned 200, `model qwen3-embedding:0.6b`, `dimension 1024`, with every norm 1.0.
  - The first (cold) call took 12.7 s. Snapshot batches of up to 8 chunks took **p50 36.4 s and p95 45.2 s** (CPU inference: `size_vram 0`).
- **Role.**
  - `input_type: "query"` was refused with 422 `unsupported_parameter` / `not_declared_by_protocol`.
  - With the Qwen instruction prefix, similarity to the target passage moved from 0.797 to 0.802 and to the other passage from 0.283 to 0.268. The retrieval effect is in §4.
- **Gaps confirmed.**
  - DTA `embedding-profile` returns 404 (A3).
  - The DTA `embedding_identity` is incomplete: 6 of its 10 fields are undeclared.
- **Node after the run.** Both `qwen3:4b-instruct` (production chat) and `qwen3-embedding:0.6b` are resident. The node answered every request. Requests were sequential.
- **Calls outside the ledger.** Five read-only metadata GETs (`/api/version`, `/api/ps`, `/api/tags`, `/api/show`) were made to the node by hand before and after the ledgered runs. None of them was an inference call.

## 3. Evaluation corpus and gold set
`eval/gold/manifest.json` (Contract Lock §9).

- A fictional AMR-operations company, with fixed seeds and hand-written sentence banks. Each answerable question has exact **anchor sentences** planted in the documents. Gold chunks are the chunks of the current revision that contain the anchor.
- **Stale revision.** One file per bucket is first indexed at revision 1, then overwritten. Only the current text is gold.
- **Agent-only questions.** The 4 `invalid_reference` questions are kept out of the retrieval metrics.

| Bucket | Files | Page-eq. (per file) | Est. tokens | Questions (retrieval) | Chunks |
|---|---|---|---|---|---|
| SMALL | 6 | 2.0 / 1.3 / 3.3 / 1.6 / 2.2 / 1.8 | 12,221 | 17 (16) | 20 |
| MEDIUM | 2 | 22.2 / 34.0 | 54,985 | 19 (18) | 83 |
| LARGE_SINGLE | 1 | 120.2 | 118,382 | 19 (18) | 175 |
| MULTI_FILE | 6 | 18.1–18.2 each, 108.9 total | 109,227 | 19 (18) | 166 |

**Limits of this corpus.**
- It is synthetic. Filler text is template-generated and repetitive.
- Questions were written by engineering, not by users.
- In SMALL, top-10 covers half of the 20 chunks, so the recall ceiling there is high for every mode.
- No real user document or PDF layout is included. The U2.6 UAT PDF item remains pending separately.

## 4. Retrieval baseline (top-K 10, AGCore `fcf831e` production retriever)
Columns:
- R@5 and R@10 = anchor recall.
- P@10 = gold chunks in the top 10, divided by 10.
- MRR = MRR@10.
- FNA = false no-answer: an answerable question returned as "no answer".
- Miss OK = the missing-information questions correctly answered with no-answer.
- p50/p95 = warm retrieval latency in ms, with the query vector taken from the snapshot.
- Ctx = estimated tokens of the top-8 excerpts.

**Gated = product default evidence gate.**

| Bucket | Mode | R@5 | R@10 | P@10 | MRR | FNA | Miss OK | p50 / p95 ms | Ctx |
|---|---|---|---|---|---|---|---|---|---|
| SMALL (n=14 answerable) | Keyword | 0.571 | 0.571 | 0.071 | 0.571 | 6 | 2/2 | 4.4 / 7.4 | 693 |
| | Local Hash hybrid | 0.571 | 0.571 | 0.071 | 0.536 | 6 | 2/2 | 7.0 / 8.8 | 986 |
| | Semantic hybrid (raw query) | 0.571 | 0.571 | 0.071 | 0.571 | 6 | 2/2 | 7.4 / 9.5 | 941 |
| | Semantic hybrid (instruct query) | **0.714** | **0.714** | 0.100 | 0.714 | 4 | 1/2 | 7.2 / 8.6 | 1,313 |
| MEDIUM (n=16) | Keyword | 0.406 | 0.406 | 0.050 | 0.396 | 7 | 1/2 | 5.3 / 8.1 | 1,048 |
| | Local Hash hybrid | 0.500 | 0.500 | 0.056 | 0.403 | 7 | 1/2 | 7.5 / 11.8 | 1,095 |
| | Semantic hybrid (raw) | 0.438 | 0.531 | 0.063 | 0.459 | 6 | 1/2 | 7.7 / 9.9 | 1,196 |
| | Semantic hybrid (instruct) | **0.625** | **0.750** | 0.081 | 0.518 | 1 | 0/2 | 7.6 / 10.3 | 1,827 |
| LARGE_SINGLE (n=16) | Keyword | 0.563 | 0.594 | 0.100 | 0.571 | 4 | 2/2 | 5.1 / 8.3 | 1,249 |
| | Local Hash hybrid | 0.578 | 0.578 | 0.075 | 0.594 | 4 | 2/2 | 7.7 / 9.0 | 1,335 |
| | Semantic hybrid (raw) | 0.547 | **0.656** | 0.088 | 0.534 | 4 | 2/2 | 7.9 / 9.5 | 1,351 |
| | Semantic hybrid (instruct) | **0.594** | 0.594 | 0.081 | 0.542 | 3 | 2/2 | 7.3 / 9.8 | 1,465 |
| MULTI_FILE (n=16) | Keyword | 0.552 | 0.563 | 0.100 | 0.563 | 7 | 1/2 | 4.9 / 9.3 | 1,172 |
| | Local Hash hybrid | 0.615 | 0.625 | 0.106 | 0.521 | 6 | 1/2 | 7.3 / 8.6 | 1,288 |
| | Semantic hybrid (raw) | 0.604 | 0.625 | 0.106 | 0.594 | 6 | 1/2 | 7.2 / 9.2 | 1,284 |
| | Semantic hybrid (instruct) | **0.760** | **0.813** | 0.156 | 0.781 | 3 | 0/2 | 8.1 / 9.6 | 1,753 |

**Stale hits: 0 in every bucket and mode.** AGCore replaces the chunks of an overwritten revision.

**Ungated (diagnostic: evidence gate off; no-answer is then impossible).**

| Bucket | Keyword R@10 | Local Hash hybrid R@10 | Semantic hybrid raw R@10 | Semantic hybrid instruct R@10 | Semantic vector instruct R@10 |
|---|---|---|---|---|---|
| SMALL | 1.000 | 0.929 | 1.000 | 1.000 | 1.000 |
| MEDIUM | 0.554 | 0.638 | 0.746 | 0.777 | **0.869** |
| LARGE_SINGLE | 0.688 | 0.609 | **0.750** | 0.656 | 0.734 |
| MULTI_FILE | 0.938 | 1.000 | 1.000 | 1.000 | 0.958 |

**Recall@10 by question type, gated.**

| Bucket | Type | Keyword | Local Hash hybrid | Semantic hybrid instruct |
|---|---|---|---|---|
| SMALL | paraphrase / cross_doc / aggregation | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 1.0 / 0 |
| MEDIUM | paraphrase / multi_doc / large_doc | 0 / 0 / 0.5 | 0 / 0 / 0.5 | **1.0** / 0.5 / **1.0** |
| LARGE_SINGLE | paraphrase / cross_doc / aggregation | 0 / 0.25 / 0.5 | 0 / 0.25 / 0.375 | 0 / 0.25 / 0.5 |
| MULTI_FILE | paraphrase / cross_doc / aggregation | 0 / 0.5 / 0 | 0 / 0.5 / 0 | 0.667 / **1.0** / 0 |

The per-type tables for every mode are in `baseline_v1/summary.json`; per-question rows are in `per_question.json`.

**Findings.**
1. **Instruct query versus raw query on the Nano route.**
   - With the gate, the instruct template raises R@10 in SMALL (+0.14), MEDIUM (+0.22) and MULTI_FILE (+0.19). In LARGE_SINGLE it lowers R@10 (−0.06) but raises R@5 (+0.05).
   - This supports adopting the template as the default query prefix (C-1), with the LARGE_SINGLE regression tracked in U3.6.
2. **Semantic retrieval mainly helps paraphrase questions.**
   - Gated, it lifts paraphrase recall from 0 to 1.0 (MEDIUM) and to 0.67 (MULTI_FILE).
   - Keyword and Local Hash reach 0 on paraphrase questions in every bucket under the gate.
   - Local Hash hybrid is close to keyword. It is lexical, not semantic (A2).
3. **The product evidence gate is the largest single loss.**
   - Gated keyword returns "no answer" for 4–7 answerable questions per bucket, out of 14–16.
   - The gate also gets missing-information questions right (2/2 in SMALL and LARGE).
   - Semantic + instruct passes more answerable questions, but also loses the missing-information no-answer in 3 buckets: 0/2 in MEDIUM and MULTI_FILE, 1/2 in SMALL.
   - The gate thresholds (coverage 0.5, similarity 0.55) were calibrated in R34 on another corpus. This is decision C-6.
4. **Aggregation questions with many anchors are not served by top-10 retrieval.** One example is 6 site counts. Recall is 0–0.5 gated. Such questions need direct reading or several searches, which is the U3.6 Autonomous Selection question.
5. **Precision@10 is low by construction.** Most questions have 1–2 gold chunks, so P@10 is at most 0.1–0.2. It is reported for comparison between modes, not as an absolute quality figure.
6. **Latency.**
   - Query-time retrieval is 4–8 ms p50 and under 12 ms p95, excluding query embedding.
   - A real query embedding on the Nano costs **seconds** (snapshot query batches; cold load 12.7 s).
   - Index build on the Nano: SMALL 98 s, MEDIUM 412 s, LARGE 884 s, MULTI 756 s. Local Hash takes under 1 s.
   - **Index build cost is the main operational cost of the semantic route on this node.**

## 5. Direct Reading baseline: structural cost (no LLM)
This is the cost of reading the target files whole with `workspace.read_file`. For a missing or invalid question, the target is every file in the bucket, because absence can only be stated after reading everything. It uses the AGCore estimate (`textutil.estimate_tokens`). It is **not** an LLM measurement.

| Bucket | Mean est. input tokens per question (direct) | `read_file` calls at default `max_tokens` 2000 | at max 32000 | Retrieval context, top 8 (semantic instruct, gated) |
|---|---|---|---|---|
| SMALL | 4,080 | 1.9 | 1.9 | 1,313 |
| MEDIUM | 36,856 | 12.1 | 1.3 | 1,827 |
| LARGE_SINGLE | 118,560 | 37.0 | 3.0 | 1,465 |
| MULTI_FILE | 47,564 | 15.7 | 2.6 | 1,753 |

Read alone, this says retrieval context is 3× smaller than direct reading in SMALL and 20–80× smaller in the larger buckets. **It does not say whether the answer is right.** That needs the agent-level measurement in §6.

## 6. Agent-level baseline: NOT MEASURED (PO checkpoint item C-5)
Direct Reading accuracy, Autonomous Selection, task success, provider-reported tokens, dispatch counts and natural recovery all need a **real chat model**. This WO allows only a free one, with the credential entered by the PO.

- No chat credential exists in any environment that S03 may use.
- The S02 UAT DTA must not be used for S03.
- So nothing was run and no number is reported.

**Plan, ready to run after the checkpoint.**
- **Stack.** The isolated U3.0 DTA (:18867) plus a temporary AGCore and AGTools on fresh state (`fcf831e` / `320cd1d`), with the measure-only ledger, the 429 stop and no web search. This is the U2.6 testbench pattern.
- **Credential.** The PO enters the key in the isolated DTA console and assigns the chat route. Engineering never sees or stores it.
- **Sample within the 100-request external cap.**
  - 3 questions per bucket × 2 modes (Direct Reading instruction versus free Autonomous Selection) = 24 tasks.
  - At about 4 dispatches per task, that is about 96 requests.
  - The cap stops the run without increase.
  - Plus the 4 `invalid_reference` questions in Autonomous mode, only if the cap allows.
- **Chat model.** NVIDIA `nvidia/nemotron-3.5-super-vl-120b-a12b` (the U2.6 PO-fixed free route), unless the PO says otherwise. It is recorded with the configuration.

## 7. Embedding snapshot and call ledger
- **Snapshot** `evidence/b01-s03/u30/snapshot/v1/`:
  - `manifest.json`: configuration, corpus and query-set hash, provider calls 90, provider latency p50 36.4 s / p95 45.2 s / total 2,173 s, and the DTA-reported identity.
  - `index.jsonl` and `vectors.f32` (2.4 MB).
  - `SNAPSHOT.sha256` = `ff9dea197455df252d7f0a5ac52c41f2b60b622f2a60ea9724ea27d0c7877553`.
  - Created 2026-12-12T08:50:43+0900.
- **Reproducibility.**
  - `baseline_v1_replay/` ran on the locked snapshot: `provider_calls_this_run 0`, ledger 0/0.
  - Every metric except latency is identical to `baseline_v1/`.
  - The bench refuses a snapshot whose configuration or file SHA differs. A changed model or setting must use `v2`.
- **Ledger.**

| File | LAN | External |
|---|---|---|
| `evidence/b01-s03/u30/nano_route_check/calls.jsonl` | 11 | 0 |
| `baseline_v1/calls.jsonl` | 90 | 0 |
| `baseline_v1_replay/calls.jsonl` | 0 | 0 |

  - No 429 marker. External cap use: **0 / 100**.
  - "USD 0.00" here means no external provider was called. It is not a free-use guarantee for any provider.

## 8. Targets proposed for U3.6 (from this baseline; for PO confirmation)
These are proposals derived from the measured numbers, not results.
- **Semantic hybrid, gated, final heads, per bucket:**
  - R@10 ≥ the U3.0 semantic-instruct value: SMALL 0.714, MEDIUM 0.750, LARGE 0.594, MULTI 0.813.
  - No bucket below keyword.
  - Stale hits 0.
- **Index compatibility:** 0 cross-fingerprint comparisons, verified by the U3.2 tests.
- **Agent KPIs:** set after the §6 baseline exists. None is proposed without data.

## 9. Files
- `docs/WO-B01-S03_CONTRACT_LOCK.md`
- `evidence/b01-s03/u30/`:
  - Scripts: `build_corpus.py`, `retrieval_eval.py`, `snapshot.py`, `call_ledger.py`, `dta_instance.py`, `nano_route_verify.py`.
  - Records: `nano_route_verification.json`, `eval/` (corpus, gold, manifest).
  - Results: `snapshot/v1/`, `baseline_v1/`, `baseline_v1_replay/`.
- `reports/B01-S02_PO_UAT_GUIDE.md` and `reports/WO-B01-S02-INT01-R1_REPORT.md`: §0.1 policy addendum.

## 10. PO checkpoint
The decisions C-1 … C-6 are listed in Contract Lock §10.

After approval, U3.1–U3.6 run without further unit gates. The C-5 agent baseline runs first, before U3.1, once the credential is in place.
