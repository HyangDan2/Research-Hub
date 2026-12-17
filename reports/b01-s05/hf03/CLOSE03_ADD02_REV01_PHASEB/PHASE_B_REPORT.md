# CLOSE-03 ADD02 REV.01 — Phase B report (Engineering self-audit)

- **Engineering self-audit. Not independent QA (Muse) or Human PO UAT.**
- **Gate A: HOLD. QA4 not released.** F03/A-03 BLOCKED. R05 real App, A-02 and A-06 NOT RUN.

## 1. Deployment (pi QA testbench)
- AGCore **ccf2e9107831d2c9e0b76a3813421940df9041e8**: bundle → `repositories/AGCore.git` `refs/close03/wpa3-ccf2e91` (existing refs untouched).
- AGTools 50a0225 (pin unchanged). Code copy `qa-code-close03-wpa3`, new data root `/var/lib/hd2ai-beta-qa/upstreams-close03-wpa3`, drop-in `zz-close03-wpa3.conf`. The earlier wpa/wpa2 drop-ins, code and data are kept; rollback = delete the drop-in.
- Ready (no model calls): `/health` 200, `gateway_connected: true`; `/commands` 200.
- Route `hd2ai-beta-qa` (nemotron-3.5-super-vl-120b-a12b, Gateway rev 169, route v3). 429s: 0. Live calls: 15 runs + 3 streams.
- FE 9e72bec was not deployed (the pi testbench is the AGCore/AGTools upstream bench; there is no FE serving path).

## 2. Live results (`live/`, driver `live/phaseb_live.py`)

| Item | Result | Verdict |
|---|---|---|
| R07/F01 counts | discovered 42 / registered 25 / excluded 17 (quota_exceeded 17), discovery_complete=true, scan_partial=true | PASS (manifest consistent) |
| R06 excluded-file question ×3 | 3/3 `completed` (outcome COMPLETED). **Unnecessary run failures 0/3.** **False "does not exist" claims 0/3**: every answer says "not confirmed in the registered/indexed range" and "may be among the 17 excluded". The model did not call `read_file` (find/list/search only), so the R06 `scope_limited` read path was **not exercised in Live**; it is covered by the deterministic tests | PASS (no run failure, no false absence). Residual: rep2/3 open with "찾을 수 없습니다" (wording) |
| Truly absent file ×3 | 3/3 completed, "not confirmed in the registered range" | Existing policy |
| F02 XLSX ×3 (registered, under quota) | **`office.xlsx.analyze` completed 3/3**, total **725** (same as ADD01 expected value); `read_file` called alongside it | PASS (R01 `read_file_bytes` path, Live) |
| F04 streaming ×3 | first SSE 0.069–0.097 s, first answer delta (TTFT) 0.60–1.00 s, terminal 0.82–1.28 s, all `run.completed` | PASS |
| R01 Live negatives / AGTools document id 403/404 | Not run (the model cannot be made to choose an arbitrary invalid reference; deterministic tests only) | NOT RUN (Live) |

## 3. Unrun / blocked items and why

| Item | Verdict | Reason (precondition) |
|---|---|---|
| F03 / A-03 Human Author E2E | **BLOCKED** | The pi testbench `upstreams.json` has only service credentials (`agcore_token`, `agtools_token`). No trusted proxy, no `principal_kind:user` credential. No forging or privilege escalation was done. |
| R05 real-App race / user isolation | NOT RUN | No browser integration environment: the e2e stack needs the Gateway and Server-HQ sibling checkouts plus Playwright, and installing them needs a download approval. Deterministic invariant tests pass (Phase A). |
| A-02 FE warm paint p95 | NOT RUN | Same as above (needs a real paint measurement) |
| A-06 Native macOS/Windows, Server/Docker | NOT RUN | No Windows machine; no native package built from the final pins |
| QA4 release | Not released | Gate A requires everything to pass |

## 4. Gate A summary
A-01 PASS (Mock) · A-02 NOT RUN · A-03 BLOCKED · A-04 PASS (Mock p95 0.339 s, Live first SSE ≤0.097 s) · A-05 PARTIAL (XLSX Live PASS; DOCX/PDF/attachment ids/AGTools document id Live NOT RUN) · A-06 NOT RUN · A-07 0 new regressions; R01–R04, R06, R07 PASS; R05 PARTIAL.

## 5. Next action (one only)
**PO: designate one QA Human Author login path on the pi testbench** (a real-login trusted proxy holding the proxy secret, or a QA credential scope with `principal_kind:"user"`). This is the most direct blocker to Gate A; with it, F03/A-03 can run, and the R05/A-02 browser stack can be set up the same way.
