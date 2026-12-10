# WO-B01-INT04-HF02-R1 — Final Contract Correction

- Baseline: AGCore `6eed7e5`, Desktop Shell `0e63dbd`
- Result: AGCore **`403bb8b5c6b38028a606dc38f5b3c52bf859966a`**, Desktop Shell **`66dcb3e9328322cd0d992afc340ec7b727a1a3f6`** (pushed)
- Gateway / DTA / AGTools / Frontend: not modified. No new API or adapter. No real provider call. No full regression.

## FIX-01 Fail-Closed Readiness (`app/gateway/client.py`)
PO review finding: `6eed7e5` reported Ready from a valid `/limits` alone when `/ready` was missing or invalid (`adapter_limits` fallback),
and `test_adapter_without_ready_falls_back_to_limits` accepted it.

Now Ready requires **both**:
1. DTA `/ready` (200 or 503 per the d3838bb contract) with a valid `routes.chat` object: `ready` bool, `assigned` bool, and `ready=true`
   (a `ready=true` with `assigned=false` is a schema mismatch).
2. `/internal/provider-adapter/limits` 200 with positive integer `context_tokens` and `max_output_tokens`.

| Case | Verdict | reason |
|---|---|---|
| `/ready` 404 / 5xx / non-JSON / wrong shape / contradictory | Not Ready | `model_readiness_unavailable` |
| `/ready` chat not ready (e.g. credential missing) | Not Ready | adapter's reason (`credential_not_configured`, …) |
| `/ready` ok + `/limits` missing/invalid | Not Ready | limits reason or `model_contract_unavailable` |
| `/ready` ok + `/limits` ok | Ready | — |

- The `adapter_limits` fallback is removed; `readiness_source` is always `adapter_ready`.
- Mock mode: reported `ready=false`, `reason=mock_mode`, `source=mock`, no model label — never a ready provider.
- Test doubles now follow the real DTA `/ready` contract (top-level `ready` = all routes, so an unassigned embedding route answers 503;
  `routes.<fn>` = `{assigned, ready, reason}`). The bypass test is replaced by fail-closed cases.
  `tests/test_desktop_adapter_separation.py` relied on the same fallback (mock without `/ready`); its mock now serves the real contract
  and asserts `/ready` is consulted. Intent of the test unchanged.

## FIX-02 Verification (changed scope only)
- `test_hf02_r1_contract_normalization.py` + `test_desktop_adapter_separation.py`: **33 passed** (includes ready+limits → Ready,
  invalid ready + valid limits → Not Ready ×9, valid ready + invalid limits → Not Ready ×4, credential missing → Not Ready, mock mode).
- Readiness-adjacent files (`test_demo_api`, `test_r1_2_stage_a`, `test_r36_pre_step1_gate1`, `test_wo_int03_console`, …): failure set
  **identical** at `6eed7e5` and `403bb8b` (6 pre-existing, unrelated; not fixed per scope).
- **Server contract vs frozen Gateway `70eb0c3`** (previous evidence used `39a55b5`): the real Gateway app from `git archive 70eb0c3`,
  in process, provider = MockTransport. AGCore `get_route_status('hd2ai-beta')` parses `/internal/{route}/status` (exact key set),
  a wrong caller token is refused (403), and `execute()` chat completes with exactly one mocked provider call → **COMPAT PASS**.
- Reused PASS evidence: Mock E2E 21/21, C1/C3/C4 results from `0e63dbd`. Windows real-machine verification remains PENDING (PACK01 / PO UAT).

## FIX-03 Closure
| Pin | SHA | `assemble_b01.sh` | `release-manifest.json` |
|---|---|---|---|
| AGCore | `403bb8b5c6b38028a606dc38f5b3c52bf859966a` | updated | updated |
| AGTools | `a3fa49a599d915537d034466668e16b3a4ea2f0f` | = | = |
| DTA | `d3838bbf884bda04e66be828f042a0d3f20430b6` | kept | kept |
| Engine | `5806381939592b0ec5d2ae85fb20d381d8b4dd26` | = | = |
| Frontend | `705e8aa66d4d5052dfac041b6ba0dbb50c19b6a6` | = | = |

Pins and manifest match for all five. The Windows assembler parses the same pins. Assembled-SHA ↔ `assembly-provenance.json`
match is checked on the PACK01 build (this WO forbids no build, but produces no intermediate candidate per PO direction).

Evidence: `evidence/b01-int04-hf02-r1-final/`. Checkpoint 1 HOLD. Next: PACK01.
