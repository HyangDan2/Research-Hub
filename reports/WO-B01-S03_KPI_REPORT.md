# WO-B01-S03 REV.01 — KPI Report

Date: 2026-12-12. Final heads: AGCore `474686b`, AGTools `1f1096a`, DTA `12e516a`, Desktop `c569d38`.

**Measurement rules.**
- No KPI value in this report was estimated. A value not measured is marked **NOT VERIFIED**.
- Index build, query embedding, retrieval and agent time are reported separately.
- Load on the Nano was never parallel: one request at a time.

## 1. Retrieval quality (snapshot v1 replay, 74-question corpus, default evidence gate)
Source: `evidence/b01-s03/u36/kpi_table.json`, `final_v1/summary.json`. 0 provider calls.

The configuration is semantic hybrid with the C-1 instruct query template, gated (coverage 0.5, similarity 0.55).

| Bucket | R@10 | Target | Met | Keyword R@10 | Not below keyword | P@10 | MRR@10 |
|---|---|---|---|---|---|---|---|
| SMALL | **0.7143** (10/14) | ≥0.714 | YES | 0.5714 | YES | 0.100 | 0.714 |
| MEDIUM | **0.7500** | ≥0.750 | YES | 0.4062 | YES | 0.081 | 0.518 |
| LARGE_SINGLE | **0.5938** (19/32) | ≥0.594 | YES, equal | 0.5938 | YES, **equal and not above** | 0.081 | 0.542 |
| MULTI_FILE | **0.8125** (13/16) | ≥0.813 | YES, equal | 0.5625 | YES | 0.156 | 0.781 |

**Note on the targets.** 0.594 and 0.813 are rounded forms of 19/32 = 0.59375 and 13/16 = 0.8125, which are the U3.0 baseline values. The final values are exactly equal to U3.0 in every bucket. That is "met" only at the baseline, with no improvement.

### C-1 LARGE_SINGLE regression tracking
| Bucket | Raw query (hybrid) | Instruct query (hybrid, C-1 default) | Δ |
|---|---|---|---|
| SMALL | 0.5714 | 0.7143 | +0.143 |
| MEDIUM | 0.5312 | 0.7500 | +0.219 |
| LARGE_SINGLE | **0.6562** | **0.5938** | **−0.0625 (2/32)** |
| MULTI_FILE | 0.6250 | 0.8125 | +0.188 |

The regression is still present on the final heads: the instruct template costs 2 of the 32 LARGE_SINGLE gold passages. It is tracked here; no change was made.

### Answerability and integrity (default gate)
| Bucket | False no-answer | Missing info: correct no-answer | Missing info: false acceptance | Stale hits | Cross-fingerprint reads |
|---|---|---|---|---|---|
| SMALL | 4/14 (0.286) | 1/2 | 1 | 0 | 0 of 1,764 vector reads |
| MEDIUM | 1/16 (0.063) | 0/2 | 2 | 0 | 0 of 1,980 |
| LARGE_SINGLE | 3/16 (0.188) | 2/2 | 0 | 0 | 0 of 1,980 |
| MULTI_FILE | 3/16 (0.188) | 0/2 | 2 | 0 | 0 of 1,980 |

- **Missing-information accuracy (all buckets): 3/8 correct no-answer.**
- **Cross-fingerprint comparisons: 0.** This also held in the identity-switch probe, where the template was switched live: the index went to `building`, search degraded to keyword, and 0 reads crossed fingerprints.
- **Stale hits: 0.**

### C-6 evidence-gate diagnostic sweep (offline, snapshot v1)
- Grid: coverage {0, 0.25, 0.5, 0.75} × similarity {−1, 0.45, 0.5, 0.55, 0.6, 0.65}, per mode and per bucket.
- Calibration and held-out were split by sha1(id) mod 2.
- No question was added and no default was changed.

| Bucket, semantic hybrid instruct | Best on calibration | Held-out at default (R@10, FNA, MI-FA) | Held-out at best |
|---|---|---|---|
| SMALL | ungated (0, −1) | 0.80, 1, 0 | 1.00, 0, 0 |
| MEDIUM | ungated | 0.93, 0, 1 | 0.93, 0, 1 |
| LARGE_SINGLE | cov 0.5 / sim 0.45 | 0.75, 0, 0 | 0.75, 0, 0 (vector-only: 0.75 → 1.00) |
| MULTI_FILE | ungated | 1.00, 0, 1 | 1.00, 0, 1 |

FNA = false no-answer; MI-FA = missing-information false acceptance.

**Reading.**
- Removing the gate removes every false no-answer (ungated R@10: SMALL 1.0, MEDIUM 0.78, LARGE 0.66, MULTI 1.0).
- But the gate is the only defence against missing-information acceptance, and the held-out sets are 2–7 questions each.
- **The sweep does not support changing defaults.** The recommendation is in the closure report.

## 2. Latency and throughput (live, AGCore → DTA `25a3a81` → Nano, serial)
Source: `evidence/b01-s03/u36/live_latency.json`. 13 LAN calls; ledger `live_ledger/calls_run3_measured.jsonl`.

| KPI | Value | Notes |
|---|---|---|
| Query embedding (Nano via DTA), p50 / max | **258 ms / 720 ms** | 6 queries. The first is the slowest |
| End-to-end search, cold (first search of a new retriever) | **744 ms** | Includes the vector-cache build and the query embedding |
| End-to-end search, warm p50 | **270 ms** | Dominated by query embedding |
| Retrieval with the query vector cached, p50 / max (live store) | **13.0 / 15.8 ms** | 0 provider calls asserted |
| Retrieval with the query vector cached, snapshot replay p50 / p95 | 7.4–7.9 / 8.6–10.5 ms | Per bucket; `kpi_table.json` |
| Index build, SMALL (6 files, 20 chunks) | **89.3 s wall**, 7 requests, 4.5–22.3 s each | Real embedding, `index_state=active` |
| Index build, full corpus (U3.0 snapshot ledger, 448 passages) | **2,147 s provider time**, 68 batches, p50 36.8 s per batch of 8 (about 4.8 s per passage) | From `u30/baseline_v1/calls.jsonl`; no new calls |
| Agent time, cold and warm E2E | **NOT VERIFIED** | No chat credential or model was provided (C-5) |

- The DTA in the latency run was `25a3a81`. `12e516a` differs only in the console HTML and a test; the code path is identical.
- The Nano runs the chat model alongside, and its model-load state was not controlled.

## 3. Context reduction
The 3–80× context reduction is **structural only**: top-8 context of 1.3–1.8k tokens against whole-document context. It is **not** an agent token saving, because no agent run was measured.

## 4. Agent baseline (C-5)
| Phase | Status |
|---|---|
| A: historical, on an isolated S02-frozen stack | **NOT VERIFIED**. No credential or model was provided. No mock or structural substitute is reported |
| B: S03 final, paired per question | **NOT VERIFIED**, same reason |

External calls used in S03: **0 of 100** (cumulative). HTTP 429: none.

## 5. Regression
| Check | Result |
|---|---|
| AGCore full suite `474686b` | 51 F / 990 P / 167 S / 63 E. Failset equals the 114 baseline (node ID plus reason). 0 new |
| AGTools full suite `1f1096a` | 246 passed, 1 skipped, 0 failed |
| DTA suite `12e516a` | 110 passed |
| DTA scope guard vs `d3838bb` | PASS. Chat and credential handlers AST-identical |
| S02 E2E regression on the final heads | **136/136** (plus 2 S03 parity checks) |
| Candidate bundle smoke | **52/52** |

## 6. Addendum: model comparison (Nano 0.6B vs NVIDIA 8B)
See `reports/b01-s03/U3.6_NV_COMPARISON_RECORD.md` §3–§5 for the full tables (capability, latency, gated, ungated, NVIDIA-scale sweep).

**Default-gate hybrid R@10 (SMALL / MEDIUM / LARGE / MULTI):**
- Nano: 0.714 / 0.750 / 0.594 / 0.813.
- NVIDIA: 0.571 / 0.500 / 0.750 / 0.625.

**Key latency:** NVIDIA passage batch of 32 takes 2.4 s (p50); the full corpus takes 39 s.

**External calls:** 19 of 100.
