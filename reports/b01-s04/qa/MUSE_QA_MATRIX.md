# Muse QA Matrix — QA-B01-S04-CORE-FINAL

Candidate: HF02 tag `b01-s04-core-hf02-qa1` → `db9a71a50f56092b64b1483650b7eb2d49f54431`; AGCore `b34bca0196d765d3f08ea2e79b1891623b827b99`; MCPilot0001 v0.1.0-alpha; MCP 2025-11-25. Date 2026-12-13. Independent execution at final candidate BLOCKED (execution-risk check, no bypass); verdicts below separate independent / inherited / engineering evidence.

## QA-00~09

| QA | Scope | Verdict | Basis |
|---|---|---|---|
| QA-00 | Incoming inspection, pins, hashes, diff scope | PASS (inspection) | Tag=assembly=desktop pin; AGCore parent chain incl. HF01; pins verified; asset download/checksum NOT RUN |
| QA-01 | S04 core regression contracts | BLOCKED | Prior Muse PASS inherited (0ba5451); re-run at b34bca0 NOT RUN |
| QA-02 | HF01 persistent evidence | BLOCKED | `test_b01_s04_hf01_evidence.py` exists at pin; independent run NOT RUN |
| QA-03 | HF02 F04 output schema | BLOCKED | Static/evidence consistent; independent run NOT RUN |
| QA-04 | HF02 F06 catalogue sync | BLOCKED | Static/evidence consistent; independent run NOT RUN |
| QA-05 | MCPilot interop stdio+HTTP | PASS (evidence-conditional) | Real frozen server evidence reviewed; independent E2E re-execution NOT RUN |
| QA-06 | Architecture & security | PASS (static) | Sole runner/registry/runtime/gate; no HF02 violations found |
| QA-07 | Package & runtime | BLOCKED / NOT RUN | Eng claims inherited only; arm64 runtime NOT RUN |
| QA-08 | Real provider | BLOCKED | No approved provider/credential; 0 calls |
| QA-09 | Findings loop | OPEN | No P0/P1; P2×4 to Codex; blocker is execution access (PO decision) |

## G01–G18 (MCP protocol compliance)

Engineering claims all PASS. Independent evidence assessment:

| G | Item | Independent verdict |
|---|---|---|
| G01 | Input schema preservation | PASS (evidence) |
| G02 | Output schema preservation | PASS (evidence) |
| G03 | Structured content validation | PASS (unit-fixture evidence only) |
| G04 | Optional output schema compat | PASS (evidence) |
| G05 | Tool error (isError) handling | PASS (unit-fixture evidence only) |
| G06 | Attach module | PASS (evidence) |
| G07 | Detach module | PASS (evidence) |
| G08 | Schema change | PASS (conditional: detach+synthetic variant, not in-place) |
| G09 | Connection handling | PASS (evidence) |
| G10 | Empty catalogue | PASS (unit-fixture evidence only) |
| G11 | Allowlist preservation | PASS (evidence) |
| G12 | Atomic refresh | PASS (unit-fixture evidence only) |
| G13 | Discovery failure / stale | PASS-weak (P2: recovery verified only to empty catalogue; matrix overstates) |
| G14 | Legacy / listChanged-unsupported compat | PASS (evidence) |
| G15 | Multi-server isolation | Unit PASS; real independent multi-server NOT RUN |
| G16 | Native/AGTools registry preservation | NOT RUN (30+13 test + smoke claims not re-executed) |
| G17 | Session/run consistency | PASS (evidence) |
| G18 | MCPilot interoperability | PASS (evidence-conditional; sandboxed stdio NOT RUN, disconnect NOT RUN) |

## Platform (engineering claims, inherited only)

Windows x64 59/59, Linux x64 58/58, macOS arm64 58/58, Linux server 6/6 — claimed, tied to candidate indirectly via manifest hashes + CI narrative. Linux arm64 STATIC, runtime NOT RUN. Independent reproduction: NOT RUN.

## Resume 2026-12-13 23:16 KST

PO explicit execution approval received; checkout at AGCore b34bca0 again blocked by execution-risk check, stopped, no bypass. QA-01~04, QA-07 remain BLOCKED/NOT RUN; QA-05 evidence-conditional PASS, QA-06 static PASS, QA-08 BLOCKED unchanged. G01~G18 verdicts unchanged. Overall BLOCKED.

## Closure qualification matrix — WO-B01-S04-HF02-FINAL-QA (2026-12-14)

| QA | Verdict |
|---|---|
| QA-01 G13 recovery | PASS (evidence; test-only 32117a1, product code unchanged) |
| QA-02 MCP/sandbox | PARTIAL (bwrap Linux x64 PASS; sandboxed stdio NOT RUN; ARM64 runtime NOT RUN) |
| QA-03 Live provider | BLOCKED (0 calls, no approved provider/credential/ledger) |
| QA-04 Regression classification | PASS (AGCore 18/18 at pin; Frontend 49 identical failset = inherited debt, S04 +5 pass) |
| QA-05 Architecture integrity | PASS (inherited, unchanged) |
| QA-06 Release integrity | PASS (evidence-conditional; no reassembly needed) |
| **Overall** | **BLOCKED** (mandatory QA-03 + sandboxed stdio; PO decision required; P0/P1=0) |

G13 upgraded PASS-weak → PASS (populated recovery + execution). Other G01–G18 unchanged. S05 readiness: fit only after PO deferral decision or provider/sandbox evidence. Formal Acceptance + S05 entry decision requested from PO. S05/main/production HOLD.

## Final closure — PO DEFER decision (2026-12-14)

PO explicitly DEFERRED provider / sandboxed-stdio / ARM64 ("provider/sandboxed-stdio/ARM64 DEFER 수용해, QA PASS로 종결해"). Deferred = NOT RUN / NOT VERIFIED, not PASS.

| QA | Final verdict |
|---|---|
| QA-01 G13 recovery | PASS (evidence) |
| QA-02 MCP/sandbox | PASS (verified scope); sandboxed stdio DEFERRED; ARM64 runtime DEFERRED |
| QA-03 Live provider | DEFERRED (0 calls, NOT VERIFIED) |
| QA-04 Regression classification | PASS |
| QA-05 Architecture integrity | PASS (inherited, unchanged) |
| QA-06 Release integrity | PASS (evidence-conditional) |
| **Overall** | **PASS — S04 closure, PO UAT recommended (P0/P1=0)** |

G13 PASS; other G01–G18 unchanged (G15 real multi-server NOT RUN, G16 NOT RUN, G18 sandboxed stdio DEFERRED). S05 readiness: fit with deferred items as entry risks. QA PASS ≠ Formal Acceptance; PO Formal Acceptance + S05 entry decision requested. S05/main/production HOLD.

## DEFER re-judgment (2026-12-14, PO-accepted)

PO accepted the disposition draft ("재판정 수용해, QA 문서 업데이트해"). Structured `closure-evidence.json` independently re-checked against VERIFICATION_REPORT text (pins, hashes, 58/58 ARM64 checks, MCP lifecycle, provider 0 calls — all match). QA PASS / Formal Acceptance unchanged.

| Item | Re-judged status |
|---|---|
| Linux ARM64 runtime | **PASS (evidence-conditional)** — Pi 5 tagged ZIP 58/58 smoke; Muse independent execution 0 |
| Sandboxed MCPilot stdio (Linux) | **PASS (evidence-conditional, Linux scope)** — bwrap Pi 0.8.0 + Ubuntu 22.04/aarch64 0.6.1, stdio+HTTP lifecycle, 4 notifications/transport/host; `--node-inline-wasm-bounds` fixture condition attached; macOS EPERM OPEN (P3) |
| Live provider | **DEFERRED, NOT VERIFIED** — 0 calls, unchanged; sole remaining DEFER entry risk for S05 |
| Overall | **PASS (unchanged)** |
