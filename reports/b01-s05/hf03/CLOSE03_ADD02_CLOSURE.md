# WO-B01-S05-UAT-HF03-CLOSE-03 — ADDENDUM 02 Closure (Engineering self-audit)

- Date: 2026-12-17 KST · Assignee: Claude (Opus 5.5) · **Engineering self-audit: not independent QA (Muse) and not Human PO UAT.**
- **Gate A verdict: HOLD.** R02 introduced a performance regression (commands 17→323 ms, U04 under-reindex p95 0.525 s, A-04 FAIL). R05 and R06 have no real-App or Live evidence. F03 is BLOCKED (Human Author auth). A-02 and A-06 were NOT RUN. The final SHA has not been deployed to the pi. No QA4 was released.

## 1. Code base and pins

| Repo | QA3 baseline | ADD01 HEAD | **ADD02 final HEAD (pushed)** | Branch |
|---|---|---|---|---|
| AGCore (AGPilot0005) | 2aa8f5f | a6ded5e | **3708d13** | `fix/b01-s05-hf03-close03-wpa` |
| FE (AGPilot0011) | 864804e | ea7ec9f | **266946e** | same |
| AGTools (AGPilot0006) | 50a0225 | — | 50a0225 (unchanged) | — |
| Desktop (AGPilot0017) | ac39cb1 | — | ac39cb1 (unchanged) | — |

- Research-Hub: 6c6153f (ADD01) and the remote Muse document 9035d07 were merged (feb4d42, no force) and pushed to `fix/b01-s05-agentic-uat-hf03`. This document goes on top of that.
- pi testbench: still the **8fa8e8a** deploy (`qa-code-close03-wpa2`). The final HEAD **was not deployed (NOT RUN)**. The Live results in ADD01 do not stand in for this HEAD.
- WP-B (`exp/b01-s05-hf03-close03-wpb-readpaging`, R1–R1c) is preserved unchanged, with no cherry-pick or merge.

## 2. Finding register

| ID | Reproduction / confirmed cause | Fix (SHA · file) | Tests (red→green) | Verdict |
|---|---|---|---|---|
| R01 | `dynamic_discovery` sent `iter_file` chunks joined with `b"".join` and skipped pin and hash checks. Any `doc_*` id passed by name pattern alone. | **daee866** · `manager.read_file_bytes` (new, additive: access and lifecycle checks, `check_read`/`check_bytes`, size from metadata checked first, cumulative cap, real-byte sha256 = revision hash, otherwise `content_conflict`). Resolver: no name patterns; workspace file id / relative path / session attachment only; `ambiguous_file_input` when inline bytes come with a ref. | `test_r01_bytes_are_verified_before_upstream`, `test_a5_without_a_workspace_any_unowned_reference_is_refused_locally` (fail on HEAD, pass after) | **PASS (local deterministic)**. AGTools doc ids are now refused before upstream (`workspace_context_required`), so no unowned id reaches AGTools. Real upstream 403/404 for AGTools doc ids is NOT RUN. Live is NOT RUN. |
| R02 | A cache hit trusted the memoized listing as the authorization. Folder-backed external files were cached by metadata alone. There was a count limit only, no byte budget. | **3230a96** · `library/project.py`: per-read `get_file_metadata` (delegated scope / owner) + `_require_open` + current rev/hash; only immutable blobs are cached; folder-backed files are re-verified on every read; reads go through `read_file_bytes`; total-byte LRU (default 32 MiB, `AGCORE_PROJECT_CONTENT_CACHE_BYTES`, oversized items excluded, lock held). | `test_r02_*` ×4 (revoke/close on a hit, hash mismatch not cached, external file re-read 3/3, byte budget and eviction) | **PASS (unit)**. Performance: see §4. |
| R03 | After a restart, a summary existing only in memory was lost: `last_scan_at` alone was promoted to READY, and the cause of a quota partial disappeared. | **62f2107** · new column `workspace_watch_state.last_scan_summary` (idempotent migration, no separate DB), written by `_record_sync`; restored after restart; legacy/corrupt summary → UNKNOWN; server-managed gets `scan_applicable=false`; list/find/search keep a caveat when coverage is UNKNOWN or the lookup fails | `test_r03_*` ×5 (restart identical, legacy NULL, corrupt JSON, full index without caveat, lookup failure) | **PASS (unit)** |
| R04 | `item.get("valid", True)` failed open, every item showed as valid; `[:100]` truncated silently; only `start==0` returned workflows. | **3708d13** · reuses `workflows_library._summary` (valid = no validation.errors); disabled items get `enabled:false`; one integer cursor across skills, workflows and all; `*_total`, `next_cursor`, `complete` | `test_r04_*` ×2 (105 + invalid_json + id_mismatch + disabled; union of all pages equals the authoritative list with no gaps or duplicates; degraded source gives `complete:false`) | **PASS (unit)** |
| R05 | `scopeIdentity` was the fixed string `'caller'`: after a user switch or logout in the same App, the cache key stayed the same. | **266946e** (FE) · identity = `/auth/session` username+role (no token), `unverified` until known, re-checked on focus/visibility. On a change: purge both caches, bump the version (in-flight results discarded), clear the catalogue/skills/workflows/details shown, reload. | `close03-scope-cache` R05 (static invariants) + the existing A3 ScopeCache tests | **PARTIAL**: no integration evidence from the real App (A→B→A, delayed response, user A→B/logout). NOT RUN. |
| R06 | Live rep3 (8fa8e8a): two `read_file` calls on the excluded file returned a plain `file_not_found`, which `delivery_gate` RC-03 classed as `tool_failed_unrecovered` and the run failed, even though the answer was accurate. | **8451dcd** · `workspace_read_file`: unregistered path + last scan has exclusions + one confined `stat_relative` confirms it exists → `quota_exceeded` with `scope_limited/effect:not_applied/retryable:false` and a message not to claim the file is absent (nothing registered, no scan). Gate: such a read refusal → `completed partial, outcome scope_incomplete` (writes, retryable errors, empty answers and a plain file_not_found keep the existing policy). Repeats are limited by the existing `recovery.repeated_failure`. | `test_r06_*` ×2 | **PARTIAL**: deterministic PASS; the 3 required Live reps are NOT RUN. |
| R07 | The fixture (`close03`, `close03q`) has **42 files + 1 folder (`같은이름`)**. The "43" came from `ls \| wc -l` counting the folder, an error in my report. The product's 42/25/17 was correct (42 = 25 + 17). | No code change | `R07/fixture_manifest.tsv` (2 fixtures, 84 file lines with sha256-16, 2 folders). Existing `test_f01_..._separate_counts` [24/25/26/43] + resync/restart tests | **PASS (cause confirmed)**. QA3 comparison: QA3 had no discovery/exclusion counts at all, so the symptom cannot be compared (UNKNOWN, by code comparison). |

## 3. ADDENDUM 01 follow-up items

| Item | Status | Basis |
|---|---|---|
| F01 | PARTIAL | R03, R06 and R07 are fixed in code. Final-HEAD Live (R06 ×3) NOT RUN. |
| F02 | PARTIAL | The 17/17 direct and 6/6 live evidence in ADD01 came from the A5 resolver. The R01 resolver change (byte source → `read_file_bytes`) touches the analysis path, so **live re-verification on the final HEAD is NOT RUN**. Session attachment ids: code path present, E2E NOT RUN. AGTools doc ids: now refused locally (contract change, see the R01 note). DOCX/PDF: NOT RUN. |
| F03 | **BLOCKED** | The testbench credential is a machine credential (`principal_kind` machine) → `human_author_required` 403, the intended policy. No forging. |
| F04 | **FAIL (regression)** | Final HEAD, Mock: under-reindex p95 0.525 s |
| F05 | PARTIAL | Server catalogue re-measured in §4 (Mock). Real FE warm paint p95 and the race/identity integration are NOT RUN. |

## 4. Performance re-measurement (final HEAD 3708d13, Mock/stub, same 3,038-file corpus and harness as ADD01)

Raw data: `CLOSE03_ADD02_METRICS.json` (Mock/stub; harness `phase0.py add02_final20`, `add02_u04`; same corpus and settings as ADD01).

| Measurement | ADD01 a6ded5e (reference, non-independent) | **ADD02 3708d13** | Verdict |
|---|---|---|---|
| commands WS-L warm 20 runs p50 / p95 / max | 16.8 / 19.1 / — ms | **322.8 / 357.2 / 357.2 ms** | **Significant regression** |
| commands WS-S p50 / p95 | — | 114.7 / 170.0 ms | Regression |
| context WS-L p95 / files WS-L p95 | 89.8 / 88.6 ms | 93.8 / 87.6 ms | Same |
| Recursive listing (commands) | 0 | 0 | A-01 holds |
| event-loop lag max | 24.4 ms | 37.6 ms | |
| U04 first SSE idle, 40 runs, p50 / p95 / max | 0.148 s p95 | 0.187 / 0.289 / 0.309 s | PASS (<0.5) |
| **U04 first SSE under reindex, 40 runs, p50 / p95 / max** | 0.190 s p95 | **0.312 / 0.525 / 0.600 s** | **FAIL (≥0.5 s)** |
| Errors / timeouts | 0 | 0 (40/40, 20×6 all 200) | |
| AGCore RSS peak (switch / u04) | 199.6 MiB | 202.4 / 666.5 MiB | u04 peak needs explanation (not separated from cache estimate, unexplained) |

**Assessment:** R02 (per-read authorization: `get_file_metadata` + `_workspace_record`/`_require_open` + current rev/hash, plus `read_file_bytes` hashing for external files) is the **suspected** cause of the commands-catalogue regression, by timing. **The cause is not confirmed: no profiling was run.** Per the WO ("no patch based on an assumed cause", "do not pass performance by removing integrity checks"), no fix was made. The minimal next fix needs profiling first (candidate: memoize the Workspace record and open check once per pass, keep per-file checks). The u04 RSS of 666 MiB is also unexplained.

## 5. Gate A

| Gate | Verdict |
|---|---|
| A-01 | PASS (Mock): commands recursive calls 0 |
| A-02 | **NOT RUN** (real FE warm paint p95) |
| A-03 | **BLOCKED** (needs Human Author E2E / F03); the R04 catalogue contract passes at unit level |
| A-04 | **FAIL** (Mock, under reindex p95 0.525 s ≥ 0.5 s). Idle 0.289 s. Real TTFT NOT RUN. |
| A-05 | **PARTIAL**: R01 negatives pass locally. XLSX Live on the final HEAD, DOCX/PDF and attachment-id E2E are NOT RUN. |
| A-06 | **NOT RUN** (Windows/macOS native, Server/Docker) |
| A-07 | Regression: AGCore 76 failed / 63 errors, **0 new failure IDs** (ID comparison against the baseline fingerprint, 1218 passed). FE: failure names identical to the baseline (55), **0 new**. R05 and R06 are not PASS. |
| Cache | Unit: 32 MiB bound confirmed. Real RSS: u04 666.5 MiB peak unexplained → **not confirmed** |

→ **HOLD.** Not released: QA4 candidate, Main, RC2, Production.

## 6. Residual risk

- AGTools doc ids (`doc_*`) are now refused when they aren't Workspace files or attachments. If a flow depends on an AGTools-created document id being passed again, this is a regression (no such flow seen in the code; needs Muse confirmation).
- R06 reveals whether a file exists, but only within the user's own folder root (one confined stat), and only when exclusions exist.
- R05 identity is a plain string from `/auth/session` (username+role). Its integrity depends on the edge session.

## 7. Next action (one only)

(Engineering next task, does not need PO: profile the R02 regression and make a minimal fix that keeps integrity, then re-measure. This continues on the same branch.)

**PO: designate one QA Human Author authentication path on the pi testbench** (either a real-login trusted proxy holding the proxy secret, or a QA credential scope with `principal_kind:"user"`). With that, the following can run in one batch: F03/A-03, then deploy the final HEAD to the pi with R06 Live ×3 and the F02 recheck.
