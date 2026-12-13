# HANDOFF — QA-B01-S04-CORE-FINAL Local Engineer Execution

- From: Muse (Independent QA Engineer). To: Local Engineer (execution), Codex (Development Engineer, correction loop), PO (final verdict).
- Date: 2026-12-13. PO decision: "S04는 로컬 엔지니어 핸드오프로 정리해" (local-engineer handoff).
- Product version SSoT: **B0.1**, Stage S04 Core — Reliable Agent Harness, Candidate HF02.
- **Overall Independent QA: BLOCKED. Final QA PASS is NOT declared.** This handoff transfers *execution* only. Muse retains independent verdict authority: returned evidence is reviewed by Muse, who issues the final gate verdicts. No PASS may be declared by the local engineer or Codex on the basis of their own runs.

## 1. Why handoff (block history)

Independent execution at the final candidate was blocked twice by an execution-risk check in the Muse VM environment; no bypass was attempted either time, per work order.

| # | When (KST) | What happened | Result |
|---|---|---|---|
| 1 | 2026-12-13 (FINAL QA) | Independent AGCore execution at `b34bca0` (clone/checkout/venv/tests) stopped by execution-risk check on workspace content. Path stopped, no bypass, no confirmation looping. A GitHub HTTP 429 also hard-stopped further connector requests in that worker; no retry made. | 0 tests run at final candidate; QA-01~04, QA-07 BLOCKED/NOT RUN |
| 2 | 2026-12-13 23:16 | PO explicitly approved: "S04 HF02 체크아웃과 테스트 실행을 명시 승인해, QA 재개해". Resume attempted at pinned AGCore `b34bca0196d765d3f08ea2e79b1891623b827b99`; checkout result again failed the execution-risk check. Stopped immediately: no bypass, no install/build/test/import, no retry loop. | Independent execution still 0 tests; all verdicts unchanged |
| 3 | 2026-12-13 23:27 | PO decision: local-engineer handoff (this document). No further VM clone/execution attempts. | Execution transferred; verdict stays with Muse |

The blocking item is execution access in the Muse environment, **not a confirmed product defect**. Equally, absence of execution is not evidence of correctness: HF01/HF02/S04 behavior at the final candidate is unverified by Muse until evidence returns.

## 2. Pinned candidate (do not follow moving HEADs)

Verify every pin before running anything; record actual SHAs in returned evidence. Any mismatch = stop and report, do not substitute.

- Release: `https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-s04-core-hf02-qa1`
  - Tag `b01-s04-core-hf02-qa1` → `db9a71a50f56092b64b1483650b7eb2d49f54431` (= manifest assembly_sha = Desktop pin).
  - Desktop branch HEAD (`b824a2d…`) is ahead of the tag (post-assembly CI commits). **Pin the tag SHA, never branch HEAD**, in all execution and records.
- AGCore (HyangDan2/AGPilot0005): `b34bca0196d765d3f08ea2e79b1891623b827b99` "Preserve MCP tool schemas and synchronize live catalogues". Parent chain includes HF01 `9022c7f8` "Persist exact scoped tool evidence and restore managed attachments". Early-QA pin `0ba5451` is a direct ancestor; diff early→final = 2 commits (HF01, HF02), tests 154→156 entries, new `test_b01_s04_hf01_evidence.py`, `test_b01_s04_hf02_mcp.py`.
- Component pins (`Research-Hub reports/b01-s04/hf02/component-pins.json`, branch `feat/b01-s04-core`): HF01→HF02 changed only agcore (`9022c7f`→`b34bca0`) and desktop (`5762512`→`db9a71a`). Unchanged: agtools `01f212b`, gateway `31b9de9`, dta `e1e5858`, frontend `038e79b`, desktop_inference_engine `70eb0c3`.
- MCPilot0001: **v0.1.0-alpha** (approved SHA `580b088`), MCP protocol **2025-11-25**. Use the frozen release only; do not modify MCPilot Core/SDK/Transport/Dashboard.
- HF01 candidate is comparison/rollback reference only.
- Engineering references (Research-Hub `feat/b01-s04-core`): `reports/b01-s04/hf02/CLOSURE_REPORT.md`, `VERIFICATION_REPORT.md`, `PROTOCOL_COMPLIANCE_MATRIX.md`, `RELEASE_MANIFEST.json`, `component-pins.json`.
- Muse QA deliverables (Research-Hub `feat/b01-s04-core`, commit `64f539735d7a7ce18420889b8df3389f31e5275a`): `reports/b01-s04/qa/MUSE_FINAL_QA_REPORT.md`, `MUSE_QA_MATRIX.md`, `MUSE_FINDINGS.md`, `PO_UAT_CHECKLIST.md`, and this handoff.

### Package SHA-256 (from RELEASE_MANIFEST.json; sizes not listed; download/checksum comparison NOT RUN)

| Package | SHA-256 |
|---|---|
| win-x64 | `8c436ba2ec625e1b435f94e9c8ce12d6bdd7ddb22408f2a034679b2e525ad125` |
| macos-arm64 | `e7c2c10a2fb22e4dd6f97eed77f4c36d16add992766add53c691f8f9e03733b3` |
| linux-x64 | `bd2cff6f01781b6b0c90f17ae0e82b13a8d6c6f622ef52ffd560fd8ac5e1c384` |
| linux-arm64 | `0ed6bafc4c544837af0a0b2ff344fd08de2791f9e2879821a9293a1f95df2b2a` |
| server tar.gz | `d8dff611cb4725465c7940dd8cd63ca7eb2d308bbc3563a4a6c377725adfa980` |

All differ from HF01 hashes. Note naming trap (P3): MCPilot `multi.tgz`/`SHA256SUMS.txt` vs candidate tarball/`SHA256SUMS` are easily conflated — label every artifact with source repo + tag + hash.

## 3. Current gate verdicts (Muse, 2026-12-13)

| Gate | Verdict | Basis |
|---|---|---|
| S04 Core QA | **BLOCKED** | Independent execution at final candidate not run; prior evidence inherited |
| HF01 Persistent Evidence QA | **BLOCKED** | Tests exist at pin; independent run NOT RUN |
| HF02 F04 QA | **BLOCKED** | Static/evidence review consistent; independent run NOT RUN |
| HF02 F06 QA | **BLOCKED** | Static/evidence review consistent; independent run NOT RUN |
| MCPilot Interoperability QA | **PASS (evidence-conditional)** | Real frozen-server evidence reviewed; independent E2E re-execution NOT RUN; caveats §7 |
| Architecture Compliance | **PASS (static audit)** | Sole runner/registry/runtime/gate; no HF02 violations found |
| Package / Runtime QA | **BLOCKED / NOT RUN** | Engineering claims inherited only; arm64 runtime NOT RUN |
| Real Provider Verification | **BLOCKED** | No approved provider/credential; 0 calls |
| **Overall Independent QA** | **BLOCKED — PASS NOT declared** | |

QA-00 incoming inspection: PASS (inspection). QA-09 findings loop: OPEN.

Inherited evidence (not re-verified at final candidate — do not re-run wholesale, but §5 re-runs at the pin supersede it):
- Prior Muse early QA at AGCore `0ba5451`: S04 tests 12 passed; selected regression 49 passed / 1 known failure (`test_r32_sandbox_confinement`, bwrap loopback environment); catalogue probe and fixture eval reproduced exactly; areas PASS at source level, Sandbox PARTIAL. Inheritance scope: contracts untouched by the HF01/HF02 diff (2 commits, AGCore-only). Persistence of the known failure at `b34bca0` is unverified — your run must confirm or refute it.
- Engineering evidence (Codex claims, **not** promoted to independent PASS): F04/F06 PASS, G01–G18 PASS, platform Windows x64 59/59, Linux x64 58/58, macOS arm64 58/58, Linux server 6/6, Linux arm64 STATIC / runtime NOT VERIFIED. Platform rows are tied to the candidate only indirectly (manifest hashes + CI 49112923573 + workflow narrative; macOS/server local/separate runs with retries disclosed).

## 4. G01–G18 status and gaps to close

Engineering claims all PASS. Muse independent evidence assessment; your execution must close the gaps, not merely re-assert claims.

| G | Item | Muse verdict | Gap your evidence must close |
|---|---|---|---|
| G01 | Input schema preservation | PASS (evidence) | Confirm at pin via F04 tests |
| G02 | Output schema preservation | PASS (evidence) | Confirm at pin via F04 tests |
| G03 | Structured content validation | PASS (unit-fixture only) | Real-server structured content, valid + invalid |
| G04 | Optional output schema compat | PASS (evidence) | Confirm at pin |
| G05 | Tool error (isError) handling | PASS (unit-fixture only) | Real isError response → typed error, no success evidence |
| G06 | Attach module | PASS (evidence) | Reproduce in mandatory scenario |
| G07 | Detach module | PASS (evidence) | Reproduce in mandatory scenario |
| G08 | Schema change | PASS (conditional) | Was detach + synthetic variant, not in-place; attempt in-place update, else state limitation |
| G09 | Connection handling | PASS (evidence) | Confirm stdio + HTTP |
| G10 | Empty catalogue | PASS (unit-fixture only) | Real empty catalogue handling |
| G11 | Allowlist preservation | PASS (evidence) | Confirm across refresh |
| G12 | Atomic refresh | PASS (unit-fixture only) | Concurrent refresh against real server |
| G13 | Discovery failure / stale | **PASS-weak (P2 F-QA2-01)** | Recovery verified only to empty catalogue; demonstrate recovery to **populated** catalogue; stale tools blocked during failure |
| G14 | Legacy / listChanged-unsupported compat | PASS (evidence) | Confirm at pin |
| G15 | Multi-server isolation | Unit PASS; real NOT RUN | Real independent multi-server run |
| G16 | Native/AGTools registry preservation | **NOT RUN** | Execute the 30+13 test + smoke claims; built-in/AGTools registry intact after MCP refresh |
| G17 | Session/run consistency | PASS (evidence) | Confirm active run vs latest catalogue |
| G18 | MCPilot interoperability | PASS (evidence-conditional) | Sandboxed stdio NOT RUN (F-QA2-02); disconnect NOT RUN; notification receipt not captured |

## 5. Exact local execution steps

General rules for every step:
- Work from clean checkouts at the pinned SHAs (§2). Record `git rev-parse HEAD` per repo in evidence. Do not follow branch HEADs.
- Do not modify product code to make tests pass. Defects → finding (§8), correction by Codex, diff-focused re-verification only. No test deletion, no criteria relaxation, no new features/refactoring.
- Record environment per run: OS/arch, Python/Node versions, exact commands, exit codes, full logs (not summaries only).
- Distinguish direct execution / CI evidence / static checks in every result. Static never substitutes for runtime.
- Todo-complete state is never success evidence; delivery gate must reflect evidence.

### Step 0 — Pin & package verification (QA-00 completion)
1. Clone AGPilot0017, AGPilot0005 (AGCore), and component repos per pin manifest; checkout pinned SHAs; verify tag `b01-s04-core-hf02-qa1` resolves to `db9a71a50f56092b64b1483650b7eb2d49f54431`.
2. Download release assets; compute SHA-256 per package; compare against §2 table and `RELEASE_MANIFEST.json`; record asset sizes (manifest lacks them — P3) and compare `SHA256SUMS` against manifest hashes.
3. Confirm HF01→HF02 diff scope: AGCore-only, 2 commits; list changed files.

### Step 1 — QA-01 S04 core regression at `b34bca0`
Run the S04 test suite and selected regression at the pin. Cover: Context Compaction; Progressive Tool Discovery; Plan/Todo/Evidence; Replanning & over-execution prevention; Approval/Resume; User Steering/Cancel; Sandbox/Side-effect Control; Skills/Rules/Hooks/Memory; Skill/Workflow Authoring; Trace/Evaluation/Delivery Gate.
- Specifically report: S04 tests count/result (early QA: 12 passed at `0ba5451`), selected regression (early: 49 passed / 1 known `test_r32_sandbox_confinement` failure) — does the known failure persist at `b34bca0`, and is the failset identical? Any **new** failure is a finding (baseline vs regression distinguished).
- Sandbox confinement (F-QA2-04): run in a supported environment where OS confinement can actually execute (not macOS, not the failing Linux VM config); return executable proof or an explicit environment statement.
- Frontend selected suite (F-QA2-03): report the 49 inherited failures' failset at frontend pin `038e79b`; triage/quarantine proposal to Codex (do not silently skip).

### Step 2 — QA-02 HF01 persistent evidence
Run `test_b01_s04_hf01_evidence.py` at pin, plus scenario checks:
- Large tool result original preservation; Unicode/CRLF byte-exact restore.
- Restore after context compaction; after session restore and process restart.
- Managed attachment exact-byte restore; SHA256 + revision match.
- Access blocked after permission revocation; stale reference and corrupted original blocked.
- Tenant/User/Workspace/Conversation isolation.
- Confirm HF02 MCP structured-content change did not break the evidence contract.
- Review the limitation where unrelated workspace changes over-block evidence restore; report observed behavior.

### Step 3 — QA-03 HF02 F04 output schema preservation
Run `test_b01_s04_hf02_mcp.py` F04 portion at pin, plus:
- MCP original input schema preserved; optional output schema preserved (incl. null preserved).
- Nested/composite JSON Schema constraints (2020-12 default; 2019-09/Draft7 handling).
- Valid structured content accepted; missing required field and type mismatch blocked.
- Tool without output schema remains compatible.
- `isError=true` treated as failure (typed canonical error); original MCP content blocks preserved.
- Schema errors delivered via Canonical Error Contract; error responses never registered as success evidence.
- External schema `$ref` not fetched (unauthorized lookup blocked; fail-closed).
- Confirm no separate registry/validator runtime/dispatcher was introduced (static audit already PASS; flag any runtime contradiction).

### Step 4 — QA-04 HF02 F06 dynamic catalogue synchronization
Run F06 portion at pin, plus:
- Initial discovery; notification receipt (capture it — polling-only confirmation is the known gap); `tools/list` full pagination re-query.
- New tool registered; changed schema/metadata reflected; removed tool deregistered and new execution blocked.
- Empty catalogue handled; incomplete discovery not applied; concurrent refresh atomicity.
- Discovery failure → stale handling + new calls blocked; recovery after reconnect **to populated catalogue** (closes G13/F-QA2-01).
- listChanged-unsupported server compatibility; multi-server isolation with real servers (closes G15 gap).
- Built-in/AGTools registry preservation (closes G16).
- Integration boundaries: Progressive Discovery cache invalidation; lazy-loaded schema revision; removed-tool execution block; changed-tool approval reuse block (fresh approval required); allowlist/approval policy preserved; active run vs latest catalogue consistency.

### Step 5 — QA-05 MCPilot interoperability (independent E2E re-execution)
Use frozen MCPilot0001 v0.1.0-alpha (`580b088`) as a real server; both **stdio** and **Streamable HTTP** product paths. Mock-only evidence does not count.
Mandatory scenario, in order, with captured evidence per step:
Connect → Discover → Execute → Attach Module → Receive Notification → Refresh → Execute New Tool → Update Schema → Refresh → Detach Module → Verify Removed Tool Blocked → Verify Existing Tools → Disconnect.
- Capture notification receipt explicitly; execute Disconnect and verify clean teardown (both were gaps).
- Schema update: attempt in-place update; if only detach+variant is possible, record as limitation (G08 stays conditional).
- **Sandboxed stdio run** (closes F-QA2-02): engineering E2E ran unsandboxed with honest disclosure (`stdio_sandbox_applied: null`, mechanism=None). Run the product-default sandboxed stdio path; confirm the test-only sandbox exception has not leaked into the product path (production opt-in rejected on both env and declaration; default fail-closed).
- Record MCPilot artifact hashes actually used; do not conflate with candidate packages (§2 naming trap).

### Step 6 — QA-06 architecture spot-confirmation (runtime)
Static audit PASS stands. During Steps 1–5, flag any runtime contradiction: duplicate registry/runtime paths, system-generated tool calls, forced argument mutation, hidden fallback, privilege escalation, false success, scope leakage. Namespace guard is `mcp.{server_id}` collision-only; `output_schema` Optional is additive — confirm no wider behavior.

### Step 7 — QA-07 package & runtime per platform
For each platform, install the **tagged** package (checksum verified in Step 0), smoke-run, and record result bound to package hash + candidate SHA:
- Windows x64 Desktop (engineering claim 59/59), Linux x64 Desktop (58/58), macOS arm64 Desktop (58/58), Linux x64 Server (6/6): independently reproduce or explicitly mark NOT RUN with reason. Per-row SHA/hash binding required (P3 gap).
- **Linux arm64 Desktop: runtime execution required.** Engineering status is STATIC VERIFIED only. Static verification must never be reported as runtime PASS. If no arm64 environment is available, record NOT RUN — do not infer.
- Version display must show B0.1 (asset names `HDAI-B0.1-*.zip`); report any 0.2 product-version notation found (B01-S04 is stage notation only).

### Step 8 — QA-08 real provider (only if preconditions met)
See §6. If preconditions are not met, record BLOCKED and continue; provider status must not block other steps. MCP tool execution success and real LLM agent task success are judged separately.

## 6. Provider BLOCKED rules (QA-08)

Real LLM provider verification is **BLOCKED** until ALL of the following are secured and recorded: approved **free** provider; approved model ID; candidate credential; existing call ledger and remaining limit.
- No unapproved external calls. No paid-model switch. No call-limit reset.
- **First HTTP 429: stop the test immediately, no retry.**
- Credentials never in evidence, logs, or reports — record provider/model/limit state only.
- If credential cannot be secured, QA-08 stays BLOCKED; that alone does not fail other gates, but Overall PASS requires PO waiver for any unmet mandatory gate (no self-waiver).

## 7. Findings carried into handoff (all OPEN)

No P0/P1. Muse does not fix product code; corrections are Codex's, re-verification diff-focused on correction SHA. No finding closes by assertion.

Blocking (not a product defect):
- **BLOCKER-QA-EXEC** — independent execution blocked in Muse environment (twice, §1). This handoff is the resolution path; closes only when returned evidence lets Muse judge QA-01~04/QA-07.

P2 (owner: Codex evidence/correction; local engineer produces the evidence):
- **F-QA2-01** G13 evidence weak: discovery-failure recovery verified only to empty catalogue; compliance matrix overstates. Expected: recovery to populated catalogue (Step 4).
- **F-QA2-02** Sandboxed stdio MCPilot interop NOT RUN (Step 5).
- **F-QA2-03** Frontend selected suite 49 inherited failures weaken regression signal; failset triage/quarantine (Step 1).
- **F-QA2-04** Sandbox confinement test cannot pass in macOS or Linux VM environments tried; OS confinement lacks executable proof in a supported environment (Step 1).

P3:
- Disconnect step NOT RUN; notification receipt not captured (Step 5).
- `AGCORE_ENV` unset defaults to development (pre-existing).
- Advisory-mode readOnlyHint trust; `ensure_catalogue` silent failure (pre-existing).
- Manifest lacks asset sizes; `SHA256SUMS` not compared to manifest; platform rows lack per-row SHA/hash binding (Steps 0, 7).
- Desktop branch HEAD ahead of release tag — pin tag SHA everywhere.
- HF02 manifest dropped HF01 fields (e.g. `desktop_python`) without explicit note.
- MCPilot `multi.tgz`/`SHA256SUMS.txt` vs candidate tarball/`SHA256SUMS` naming conflation risk.
- Test-isolation guard friction running as root; 35 stale test modules fail collection (carried).
- Version notation: B0.1 SSoT; keep B01-S04 as stage notation only.

QA-05 caveats behind the conditional PASS: catalogue was an isolated edited copy; schema-change module synthetic variant; official TS SDK 1.32.2 cross-check HTTP-only; stdio/HTTP were two transports of one instance. Your Step 5 evidence should state whether each caveat still applies.

## 8. Evidence return format (for Muse independent verdict)

Return one evidence package (directory or archive) plus a summary index. Muse judges from evidence, not from your PASS/FAIL claims — include raw outputs.

1. `INDEX.md` — candidate tag/SHAs actually used (per repo `git rev-parse HEAD`), package hashes computed vs §2, environment matrix (OS/arch, Python/Node versions), step-by-step completion map (Step 0–8: DONE / NOT RUN + reason), and your finding list.
2. Per-step logs: exact commands, exit codes, full test output (counts: passed/failed/skipped, failset IDs), timestamps. For Step 1, explicit comparison to early-QA baseline (12 S04; 49/1 regression) and new-failure callout.
3. QA-02 evidence: byte-exactness proofs (hashes before/after restore, Unicode/CRLF samples), restart/compaction sequence logs, revocation/stale/corrupt block outputs, isolation checks.
4. QA-03/04 evidence: schema fixtures used, valid/invalid structured-content outputs, isError handling output, catalogue before/after snapshots per refresh event, notification capture, stale/block/recovery sequence (G13 populated recovery), multi-server and registry-preservation outputs (G15/G16).
5. QA-05 evidence: mandatory-scenario transcript per transport (stdio + HTTP), attach/detach/schema-update/disconnect outputs, sandboxed-stdio run configuration and result, MCPilot artifact hashes.
6. QA-07 evidence: per-platform install + smoke logs bound to package SHA-256; arm64 runtime log or explicit NOT RUN statement.
7. QA-08: BLOCKED statement with missing precondition, or provider/model/limit record + call ledger (no credentials); any 429 recorded with stop confirmation.
8. Findings: new defects with ID proposal, severity, exact reproduction, baseline-vs-regression determination; status input for F-QA2-01~04 and P3 items (evidence pointer per item, not assertion).

On receipt, Muse will: verify pins/hashes against §2, review evidence per gate, request Codex corrections for defects (diff-focused re-verification on correction SHA), update `reports/b01-s04/qa/` deliverables, and issue final gate verdicts + PO UAT readiness. PO UAT checklist scenarios remain in `PO_UAT_CHECKLIST.md` (12 must-pass scenarios; do not UAT against Desktop branch HEAD).

## 9. Completed vs NOT RUN

Completed (Muse): QA-00 incoming inspection (pins, hashes recorded, diff scope, evidence-inheritance scope); QA-05 evidence review (conditional PASS); QA-06 static architecture/security audit (PASS); findings P2×4/P3; deliverables + PO UAT checklist published (Research-Hub `64f5397`); two execution attempts stopped honestly with 0 tests run.

NOT RUN (transferred to local engineer): QA-01 S04 regression at pin; QA-02 HF01 evidence execution; QA-03 F04 execution; QA-04 F06 execution; QA-05 independent E2E re-execution (incl. sandboxed stdio, disconnect, notification capture); QA-07 package download/checksum/smoke per platform incl. arm64 runtime; QA-08 provider (BLOCKED, §6); G13 populated recovery, G15 real multi-server, G16 registry preservation execution.

## 10. Must-not-close

- **No Overall QA PASS without execution evidence** reviewed by Muse. Engineering claims, local-engineer claims, and inherited evidence do not self-promote to PASS.
- No gate PASS with P0/P1 open. No waiver of any mandatory gate without explicit PO approval.
- Linux arm64 runtime NOT RUN must never be reported as PASS (static ≠ runtime).
- Provider verification must not proceed outside §6; first 429 stops, no retry.
- **PO UAT: PENDING. Formal Acceptance: PENDING. S05 Adaptive: HOLD. Main merge: HOLD. Production deployment: HOLD.** Each releases only on explicit PO decision, separate from QA verdict.
- Do not modify MCPilot0001 or other reference components; do not merge branches as part of this handoff; do not expand scope (no new features, no unrelated refactoring).
- Pin tag SHA `db9a71a…` in every record; Desktop branch HEAD is not the candidate.

STOP after evidence return. Final verdict and PO UAT readiness are Muse's to issue, Formal Acceptance is the PO's.

## Targeted re-verification request · WO-B01-S04-HF02-CLOSE

**To Muse · QA-B01-S04-CORE-FINAL.** Please judge the frozen HF02 candidate and the remaining findings using the [engineering evidence](../hf02/VERIFICATION_REPORT.md#wo-b01-s04-hf02-close--2026-12-14) and [structured return](../hf02/closure-evidence.json). Returned local-engineer execution includes Pi Linux arm64 58/58, real sandboxed MCPilot on Pi and an Ubuntu ARM64 VM with four captured notifications per transport and explicit teardown, and the populated G13 recovery fixture on test-only commit `32117a1`. Review the Node Wasm startup failure and the explicit inline bounds option separately from the successful sandbox result. Use the tagged Desktop SHA and the frozen AGCore pin for the product disposition.

Please issue finding-by-finding verdicts, P0/P1 count, QA-07 platform scope, the actual/mock/static evidence distinction and PO UAT readiness. Use the prior PASS evidence for unaffected scope and review only the remaining gaps. Frontend's 49 baseline failures are recorded separately as technical debt. Real Provider QA remains BLOCKED with zero calls. Record the independent disposition in [MUSE_FINAL_QA_REPORT.md](MUSE_FINAL_QA_REPORT.md) and the [matrix](MUSE_QA_MATRIX.md); Overall BLOCKED remains the latest Muse verdict until that decision is recorded.
