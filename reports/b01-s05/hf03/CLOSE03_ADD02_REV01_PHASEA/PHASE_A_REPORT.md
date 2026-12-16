# CLOSE-03 ADDENDUM 02 REV.01 — Phase A report (Engineering self-audit, Mock/stub)

- **Engineering self-audit. Not independent QA (Muse) or Human PO UAT.** Every number is from the Mock LLM (stub DTA) on the same 3,038-file corpus, same harness, same machine (macOS). Not Live.
- **Final SHA**: AGCore **ccf2e91** (`fix/b01-s05-hf03-close03-wpa`, pushed), FE **9e72bec** (same branch, pushed), AGTools 50a0225 / Desktop ac39cb1 (unchanged).
- Comparison base: ADD01 a6ded5e (separate worktree `wt-agcore-a6ded5e`, detached; nothing changed in the remote or in QA3).
- Raw data: `raw/` (per-request rows `requests.jsonl.gz`, `phase0_result.json`, tracemalloc snapshots, harness code).

## 1. A0 root-cause table

| Hypothesis | Measurement (trace) | Verdict | Fix | Effect |
|---|---|---|---|---|
| H1 `file_identity` 6,570 calls (checkpoint 1) | Python 3.12 cProfile records **every thread** (sys.monitoring); its callers included impossible paths such as `_joinrealpath → file_identity` | **Rejected** (instrument noise). Switched to per-request counters bound to the request context; indexer threads excluded | — | — |
| H2 R02 per-read validation repeated | `/commands` WS-L, one request: a6ded5e SQLite `_connect` **6** vs 3708d13 **607**; `get_workspace` 278, `get_file` 271, `_workspace_record` 223, `proj.read` 55 (0.365 s) | **Confirmed**. The `.agcore` files in a folder-backed Workspace are external, so R02 never caches them, and each of the 55 reads repeated `get_file_metadata` (display-path parent walk), `_workspace_record`/`_require_open`, and the same checks again inside `read_file_bytes` | f406b32: `project.read` = `_file_record` + `check_read` + lifecycle, no display path; `validation_snapshot()` (one pass, one identity; failures not kept) · 23c1512: `_file_record` not run twice | connect 607 → 169 (f406b32; 23c1512 not measured with counters); catalogue p50 322.8 → 146.5 ms |
| H3 external file read/hash | f406 counters: `read_file_bytes` 55 calls 0.124 s, `_read_content` 0.027 s, `get_revision` 0.045 s | **Confirmed as remaining cost** (an integrity check, so not removed) | Not removed (WO: external files are not trusted on metadata/mtime alone) | See the catalogue residual below |
| H4 RSS 666.5 MiB | tracemalloc (40+40 runs): traced 520 MiB; `copy.py:71` 276 MiB, `store.py:658` 66 MiB, `runner.py:199-200` 56 MiB, `references.py:120` 17 MiB; **243,040 references = 80 runs × 3,038 files** | **Confirmed: Python heap retention, not native memory, not a leak.** Each run deep-copies an inventory of every Workspace file (DocumentReference ×3,038) and keeps it in its finished session. Bounded by `max_finished_sessions=256` / TTL 3600 s | **No fix** (retention is the existing run contract; same rate at a6ded5e) | See §3 |

## 2. Gate measurements (final ccf2e91, uninstrumented)

| Measurement | ADD01 a6ded5e | ADD02 3708d13 | **Final ccf2e91** | Verdict |
|---|---|---|---|---|
| commands WS-L 20 runs p50/p95/max | 16.8 / 19.1 / — ms | 322.8 / 357.2 / 357.2 | **146.5 / 214.4 / 214.4 ms** | Regression reduced 55%; **residual ~130 ms is the cost of verifying external `.agcore` files** (55 reads + sha256 + 2 SQL each). Not removed |
| commands WS-S p50/p95 | — | 114.7 / 170.0 | 38.7 / 61.1 ms | |
| context / files WS-L p95 | 89.8 / 88.6 | 93.8 / 87.6 | 102.6 / 89.5 ms | Same |
| Recursive listing: catalogue | 0 | 0 | **0** | A-01 PASS |
| Recursive listing: run init (U04) | 1 (that run's own inventory) | — | 1 (same) | No duplicates, same as ADD01 |
| **first SSE idle, 40 runs, p50/p95/max** | 0.148 s p95 | 0.289 s p95 | **0.105 / 0.198 / 0.237 s** | PASS |
| **first SSE under reindex, 40 runs, p50/p95/max** | 0.190 s p95 | 0.525 s p95 (FAIL) | **0.153 / 0.339 / 0.413 s** | **A-04 PASS (<0.5 s)** |
| total (request → terminal) p95 idle / reindex | — | — | 0.213 / 0.358 s | Mock; real TTFT NOT RUN |
| Errors / timeouts | 0 | 0 | 0 (40+40, 20×6 all 200) | |
| event-loop lag max | 24.4 ms | 37.6 ms | 29.3 ms | |
| RSS switch phase (min/max/last) | 191 / 200 / 200 | — | 193 / 213 / 211 MiB | |
| RSS u04 phase / quiesce after 60 s | (20 runs) 193 → 436 | 666.5 peak | 208 → 671 / 659–684, settled 666 | See §3 |

p95 is the nearest-rank (ceil(0.95·n)) value of the raw samples. No censored values (0 timeouts).

## 3. Memory verdict
- Content cache: unit tests confirm the 32 MiB default bound and eviction (R02).
- Process RSS is a separate quantity. The u04 peak is **finished-run retention**: about 6.5 MiB per run for a 3,038-file Workspace, and it does not drop in the quiet period (the sessions are still within their TTL).
- Upper bound: 256 sessions × ~6.5 MiB ≈ **1.6 GiB** (estimate, 3,038-file case). pi testbench: 8 GiB total, 5.9 GiB available (`free -m`, at measurement time).
- This is not an ADD02 regression (same growth at a6ded5e: 20 runs 193 → 436 MiB). It needs a **PO decision** (Phase A Memory gate: whether this is "abnormal growth"): a change to what finished sessions keep, i.e. a run contract change, was out of scope for this work.

## 4. Residual-defect fixes (commit · test)

| ID | Fix | Tests | Verdict |
|---|---|---|---|
| R01 | f406b32: blob reads stream under the cap (stop at the first chunk over it). With no Workspace bound, a reference is forwarded unchanged as an AGTools document id (schema: "Workspace path or AGTools document ID"); AGTools `_owned_ref` decides (another owner looks like not-found). No name pattern | `test_rev01_r01_blob_reads_stop_at_the_cap_while_streaming`, `test_a5_without_a_workspace_a_reference_is_an_agtools_document_id_checked_upstream`, existing R01 negatives | PASS (local). Real AGTools 403/404 is Phase B |
| R02 | f406b32: a cache hit applies the run pin through `check_read` (revision_conflict / content_conflict) and never substitutes the current revision; per-pass validation snapshot | `test_rev01_r02_a_cache_hit_honours_the_run_pin`, `test_rev01_a1_validation_snapshot_…`, existing R02 ×4 | PASS |
| R03 | ccf2e91 (AGCore): scan ERROR and failed indexing (`files_index_failed`) also keep the search caveat · 9e72bec (FE): UNKNOWN (`discovered_count:null`) is not shown as "완료" | `test_rev01_r03_scan_error_and_failed_indexing_keep_the_search_caveat`, FE `REV.01 R03` | PASS |
| R05 | 7c70aa9 (FE): an unverified principal neither reads nor commits caches; success/error/details apply only for the same principal; the catalogue effect re-runs on a principal change; the `/auth/session` answer is order-guarded | FE `REV.01 R05` ×2 (invariants, in-flight invalidation) | **PARTIAL**: real-App browser integration is NOT RUN (no Playwright/jsdom here; installing needs a download approval). Identity = username+role (single-tenant edge session assumed; tenant is not included) |
| R06 | f406b32: exclusion is reported only for **paths the last scan recorded** (bounded list persisted with the summary), after re-checking Workspace access and the open lifecycle. Delegated runs, other owners, closed Workspaces and unrecorded paths get the ordinary not-found | `test_rev01_r06_exclusion_is_reported_only_for_recorded_paths_and_only_to_the_caller` | PASS (local). Live ×3 is Phase B |
| R04 · R07 | No changes (instructed) | Existing tests pass | — |

Regression: AGCore 76 failed / 63 errors, **0 new failure IDs** compared with the baseline fingerprint (1,223 passed). FE: failing test names compared with the baseline, **0 new**.

## 5. Phase A Hard Stop verdict

| Item | Verdict |
|---|---|
| Root cause | CPU/SQL confirmed (H2), H1 rejected, memory cause confirmed (H4) |
| A-01 | PASS |
| A-04 | PASS (Mock) |
| Catalogue | Regression reduced 55%. Residual quantified (verification of external files). **For the PO to judge** |
| Memory | Cause confirmed and bounded. **Whether to accept it is for the PO** (§3) |
| Integrity | Deterministic tests for R01–R06 pass; R05 real-App integration NOT RUN |
| Regression | 0 new |

→ **Phase A: HOLD (PO judgement needed on two items: catalogue residual, run-retention memory). R05 real-App integration NOT RUN.** QA4 not released, Phase B and WP-B not started.

## 6. Phase B preconditions
1. PO: designate a Human Author login path on the pi testbench (F03/A-03).
2. PO: judge the catalogue residual (external-file verification cost, 146.5 ms p50) and the run-retention memory (≤1.6 GiB estimate).
3. Approval to install the R05 browser integration environment (Playwright) or an equivalent environment.
