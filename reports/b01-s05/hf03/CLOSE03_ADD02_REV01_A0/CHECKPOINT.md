# ADD02 REV.01 Phase A — checkpoint 1 (A0 profiling only, interim; engineering self-audit)

- Pins: AGCore 3708d13 (= remote), FE 266946e (= remote), Research-Hub fc9bab7 (= remote), AGTools 50a0225. All clean.
- Stopped because the 5-hour usage window is ~90% and the stop point is 95%. **No code changes. Phase A not complete → HOLD.**
- Profile (cProfile, **with profiler overhead, not a gate latency**). Harness `phase0.py` switch section, 3 cycles, WS-L 3,038 files, Mock/stub:

| Measurement | ADD01 pre-F04 profile (`CLOSE03_ADD01_PERF/profile_shared.txt`) | 3708d13 `shared_services` |
|---|---|---|
| Function calls per pass | 471,144 | 1,064,682 |
| Total time | 0.415 s | 0.444–0.497 s |
| `manager.file_identity` calls / cumulative | 1,453 / 0.052 s | **6,570 / 0.308 s** (of which `_capabilities` 0.095 s) |
| sqlite connect+close | 461 close | 652 connect / 652 close |
| `rootfs._expand` | — | 168 calls / 0.050 s |

## Root-cause table (interim)
| Hypothesis | Trace | Status |
|---|---|---|
| H1: per-read `get_file_metadata` in R02 builds a FileIdentity (`_capabilities`, path) on every read | file_identity calls ×4.5 | **Partly supported, unconfirmed**: 6,570 ≈ 2×3,038 + some, so a full-identity build per file (or a full listing) is suspected. Caller breakdown (pstats callers) not yet taken. |
| H2: repeated SQLite connections (no reuse) | 652 connect/close per pass | Unconfirmed (no pre-R02 shared_services comparison at the same point) |
| H3: external-file re-read / hash | No read/hash hotspot in top 18 by tottime | Not supported (provisional) |
| H4: commands catalogue regression (16.8→322.8 ms) | Harness hook did not catch the WS-L commands call (only general scope, 5 ms) | **Not measured**: the profiling hook point needs fixing |
| Memory 666.5 MiB | Not measured | Unconfirmed |

## Next window (Phase A continued)
1. Add pstats callers (`print_callers('file_identity')`), and point the commands hook at the real WS-L path.
2. Make the same profiled measurement on ADD01 a6ded5e (separate worktree), with tracemalloc and RSS idle/peak/quiescent.
3. Fix only confirmed causes (per-pass validation snapshot, check_read pin, R01 streaming cap, R06 permission check before stat, R05 generation), then A-04 40 runs and catalogue 20 runs.
