# Muse Final QA Report — QA-B01-S04-CORE-FINAL

- QA Engineer: Muse (independent). Development Engineer: Codex. Date: 2026-12-13.
- Product version SSoT: **B0.1**, Stage S04 Core, Candidate HF02.
- **Overall Independent QA: BLOCKED.** Independent execution at the final candidate was blocked by an execution-risk check (see below); no bypass was attempted. Evidence review and static audit completed. **Final QA PASS is NOT declared.** PO UAT / Formal Acceptance: PENDING. S05 / main merge / production: HOLD.

## Candidate pinned (QA-00)

- Release tag `b01-s04-core-hf02-qa1` (HyangDan2/AGPilot0017) → target `db9a71a50f56092b64b1483650b7eb2d49f54431` (= manifest assembly_sha = Desktop pin). Desktop branch HEAD `b824a2d…` is ahead (post-assembly CI commits); QA pins the tag SHA, not branch HEAD.
- AGCore (HyangDan2/AGPilot0005) `b34bca0196d765d3f08ea2e79b1891623b827b99` "Preserve MCP tool schemas and synchronize live catalogues"; parent chain includes HF01 `9022c7f8` "Persist exact scoped tool evidence and restore managed attachments". Early-QA pin `0ba5451` is a direct ancestor; diff = 2 commits (HF01, HF02), tests 154→156 entries, new `test_b01_s04_hf01_evidence.py`, `test_b01_s04_hf02_mcp.py`.
- Component pins (`reports/b01-s04/hf02/component-pins.json`): HF01→HF02 changed only agcore (9022c7f→b34bca0) and desktop (5762512→db9a71a). agtools 01f212b, gateway 31b9de9, dta e1e5858, frontend 038e79b, desktop_inference_engine 70eb0c3 unchanged. MCPilot0001 v0.1.0-alpha (approved SHA 580b088), MCP protocol 2025-11-25.
- Package SHA-256 (RELEASE_MANIFEST.json; sizes not listed; download/checksum comparison NOT RUN): win-x64 `8c436ba2ec625e1b435f94e9c8ce12d6bdd7ddb22408f2a034679b2e525ad125`, macos-arm64 `e7c2c10a2fb22e4dd6f97eed77f4c36d16add992766add53c691f8f9e03733b3`, linux-x64 `bd2cff6f01781b6b0c90f17ae0e82b13a8d6c6f622ef52ffd560fd8ac5e1c384`, linux-arm64 `0ed6bafc4c544837af0a0b2ff344fd08de2791f9e2879821a9293a1f95df2b2a`, server tar.gz `d8dff611cb4725465c7940dd8cd63ca7eb2d308bbc3563a4a6c377725adfa980`. All differ from HF01 hashes.
- HF01→HF02 product scope confined to AGCore: F04 (JSON Schema 2020-12 default + 2019-09/Draft7, structured-content validation, raw mcp_result preserved, output schema null preserved), F06 (stdio framing + HTTP SSE, tools/list all pages, per-server snapshot swap, stale not exposed, no polling), lazy-schema/approval snapshot revalidation. MCPilot/AGTools/Frontend/Gateway/DTA unchanged; real provider calls 0.
- Version notation: B0.1 appears in Desktop asset names `HDAI-B0.1-*.zip`; no 0.2 product-version notation found in hf02 reports (files read; code search incomplete). B01-S04 is work-order/stage notation. No rename occurred.

## Execution block (QA-01/02/03/04 independent runs)

Independent AGCore execution at b34bca0 (clone/checkout/venv/tests) was stopped by an execution-risk check on the workspace content. Per work order, that path was stopped with no bypass or confirmation looping. Result: HF01 evidence tests, HF02 F04/F06 tests, S04 tests, and selected regression at the final candidate are **NOT RUN** (0 run). Resume requires explicit plain-text PO approval to proceed despite the check, or local-engineer execution with evidence return. A GitHub HTTP 429 also hard-stopped further connector requests in that worker; no retry was made.

## Inherited evidence (not re-verified at final candidate)

- Prior Muse early QA at AGCore 0ba5451: S04 tests 12 passed; selected regression 49 passed / 1 known failure (`test_r32_sandbox_confinement`, bwrap loopback environment); catalogue probe and fixture eval reproduced exactly; areas PASS at source level, Sandbox PARTIAL. Inheritance scope: contracts untouched by HF01/HF02 diff (2 commits, AGCore-only). Persistence of the known failure at b34bca0 is unverified.
- Engineering evidence (Codex): F04/F06 PASS claims, G01–G18 PASS claims, platform Win 59/59, Linux 58/58, macOS arm64 58/58, Linux server 6/6, Linux arm64 STATIC / runtime NOT VERIFIED. Platform rows are tied to the candidate only indirectly (manifest hashes + CI 49112923573 + workflow narrative; macOS/server local/separate runs with retries disclosed). Not promoted to independent PASS.

## QA-05 MCPilot interoperability (evidence review; runtime re-execution NOT RUN)

- Real server: PASS (conditional). Frozen v0.1.0-alpha multi.tgz (SHA-256 recorded), real Node process, stdio + Streamable HTTP, MCP 2025-11-25, real control-API attach/detach, official TS SDK 1.32.2 cross-check. Caveats: catalogue is an isolated edited copy, schema-change module is a synthetic variant, SDK check HTTP-only, stdio/HTTP are two transports of one instance.
- Sandbox exception leakage: PASS. E2E ran unsandboxed with honest disclosure (`stdio_sandbox_applied: null`, mechanism=None, not disguised); product path rejects opt-in in production on both env and declaration, default fail-closed. Sandboxed stdio interop itself NOT RUN.
- Mandatory scenario: Connect→Discover→Execute→Attach→Execute New→Detach→Removed Blocked→Existing OK PASS (evidence); Notification→Refresh indirect (polling-confirmed, notification receipt not captured); Update Schema via detach + synthetic variant attach (old contract/approval rejection demonstrated); Disconnect NOT RUN.
- G01–G18: see MUSE_QA_MATRIX.md. Summary: G01/G02/G04/G06/G07/G09/G11/G14/G17/G18 PASS (evidence), G08 conditional PASS, G03/G05/G10/G12 PASS on unit-fixture evidence only, G13 PASS-weak (P2), G15 unit PASS / real multi-server NOT RUN, G16 NOT RUN.

## QA-06 Architecture & security (static audit at b34bca0): PASS

Sole AgentRunner→LangGraphR1→OmniToolRuntime→UnifiedToolRegistry/Spec confirmed; legacy ToolDispatcher is a fail-closed delegation shim, not a duplicate path; ActionValidator sole ValidatedAction issuer; single Delivery Gate; canonical error codes consistent. No duplicate registry/validator/dispatcher, no system-generated tool calls, no forced argument mutation (HF02 removes workspace_id binding from MCP), no hardcoded NL judgment, no hidden fallback (schema validation fail-closed, remote $ref not fetched), no privilege escalation (annotations only tighten; strict untrusted), no false success (isError/schema mismatch = typed error), no scope leakage found in HF02 diff. Namespace change is an `mcp.{server_id}` collision guard only, within approved scope; output_schema Optional is additive. Pre-existing P3 residuals in MUSE_FINDINGS.md.

## QA-07 Package & runtime: BLOCKED / NOT RUN

No independent package download, checksum comparison, or smoke re-run (execution block + release-asset read not performed). Engineering platform claims inherited as claims only. Linux arm64 runtime NOT RUN — never PASS. Direct/CI/static evidence kept distinct; static never substituted for runtime.

## QA-08 Real provider: BLOCKED

No approved free provider + model ID + credential + ledger/limit secured; zero external calls made. MCP tool execution and LLM task success judged separately; the latter is NOT VERIFIED. Other QA was not blocked by this.

## Final gate verdicts

| Gate | Verdict |
|---|---|
| S04 Core QA | BLOCKED (independent execution at final candidate not run; prior evidence inherited) |
| HF01 Persistent Evidence QA | BLOCKED (tests exist at pin; independent run NOT RUN) |
| HF02 F04 QA | BLOCKED (static/evidence review consistent; independent run NOT RUN) |
| HF02 F06 QA | BLOCKED (static/evidence review consistent; independent run NOT RUN) |
| MCPilot Interoperability QA | PASS (evidence-conditional; see caveats; independent E2E re-execution NOT RUN) |
| Architecture Compliance | PASS (static audit) |
| Package / Runtime QA | BLOCKED / NOT RUN (arm64 runtime NOT RUN) |
| Real Provider Verification | BLOCKED |
| **Overall Independent QA** | **BLOCKED — PASS NOT declared** |

No P0/P1 findings. P2×4, P3×several (MUSE_FINDINGS.md); correction loop with Codex is open for P2 items, but the blocking item is execution access, a PO decision: explicit approval to execute despite the check, or local-engineer execution. No waiver applied. PO UAT checklist in PO_UAT_CHECKLIST.md. STOP after this report per work order.

## Resume attempt 2026-12-13 23:16 KST (PO explicit approval)

PO explicitly approved: "S04 HF02 체크아웃과 테스트 실행을 명시 승인해, QA 재개해". Resume attempted at pinned AGCore b34bca0196d765d3f08ea2e79b1891623b827b99. The checkout result again failed the execution-risk check; per work order that path was stopped immediately with no bypass, no install/build/test/import, and no retry loop. Independent execution remains 0 tests run at final candidate. All gate verdicts unchanged: S04/HF01/F04/F06 BLOCKED, MCPilot Interop PASS evidence-conditional (independent E2E NOT RUN), Architecture PASS static, Package BLOCKED/NOT RUN (checksum verification NOT RUN, arm64 NOT RUN), Provider BLOCKED (0 calls), Overall BLOCKED — PASS NOT declared. Resolution now requires an official execution path in this environment or local-engineer execution with evidence return for Muse independent judgment. STOP.

## 2026-12-14 engineering evidence return · independent decision pending

This addendum is by Codex. The Muse verdict above remains the latest independent decision. The [targeted review request](HANDOFF_S04_FINAL_QA_MUSE.md#targeted-re-verification-request--wo-b01-s04-hf02-close) returns [direct package and MCP evidence plus the G13 fixture result](../hf02/VERIFICATION_REPORT.md#wo-b01-s04-hf02-close--2026-12-14). QA-08 remains BLOCKED. Muse retains independent disposition of all returned evidence.

## Closure qualification — WO-B01-S04-HF02-FINAL-QA (2026-12-14)

Codex closure evidence (Research-Hub `bf30785`, VERIFICATION_REPORT finding follow-up) independently reviewed; no product-code checkout/run in Muse VM (execution-risk history), evidence review only. Candidate unchanged: tag `b01-s04-core-hf02-qa1` → Desktop `db9a71a`, AGCore `b34bca0`. Dev HEADs distinguished (Desktop `b824a2d` CI-only; AGCore test-only `32117a1`).

### Targeted QA verdicts

| QA | Verdict | Basis |
|---|---|---|
| QA-01 G13 recovery | PASS (evidence) | Test-only commit `32117a1` (direct child of `b34bca0`, verified via connector; single test hunk, no product code): failed refresh → dispatch refusal → recovery to populated different catalogue → new tool executes via OmniToolRuntime, published schema, exact result; empty-catalogue check retained. F-QA2-01 CLOSED. Verified tree ≠ release tree (test not in package); product code identical, no reassembly needed. |
| QA-02 MCP interop & sandbox | PARTIAL | Linux x64 bwrap confinement PASS scope-limited (Actions 49122319390, exact pin claimed, r32 3 passed; Ubuntu 22.04 only). Sandboxed MCPilot stdio NOT RUN (macOS launch EPERM, honestly OPEN; interop PASS remains unsandboxed-conditional). Linux ARM64 runtime NOT RUN. Mock/real separated (real frozen server). |
| QA-03 Live provider | BLOCKED | Desktop/Server 0 provider calls; no approved NVIDIA/LAN/free model + credential + ledger evidence. LLM task success NOT VERIFIED. |
| QA-04 Regression classification | PASS (classification) | AGCore targeted `tests/test_b01_s04_*.py` 18 passed at exact pin (same with G13 assertions). Frontend baseline `497facc` 4/49 vs HF02 `038e79b` 9/49, identical 49 failset (SHA-256 `96e11f1b…`), 5 S04 tests pass → 49 are inherited tech debt, not S04 regression. F-QA2-03 triage CLOSED (debt remains). |
| QA-05 Architecture integrity | PASS (inherited, unchanged) | Architecture snapshot unchanged; only test/harness commits after candidate; sole AgentRunner/LangGraph/UnifiedToolRegistry/OmniToolRuntime/Delivery Gate/F04/F06 contracts unchanged. No full re-audit per WO. |
| QA-06 Release integrity | PASS (evidence-conditional) | Tag/manifest/pins consistent; release vs Research-Hub pins/manifest byte-identical; 5 asset SHA-256 match SHA256SUMS + GitHub digests (server streamed+hashed; ZIPs metadata digest, Muse independent checksum NOT RUN); sizes now recorded. HF01 rollback preserved. Evidence-only updates. New candidate assembly NOT required (test-only delta; reassembly would invalidate hashes/smoke). |

### Finding closure matrix

- BLOCKER-QA-EXEC: PARTIALLY RESOLVED — local engineering execution evidence returned (18 AGCore tests at exact pin); Muse independent execution still 0. Remaining mandatory items below keep overall BLOCKED.
- F-QA2-01 G13 weak evidence: **PASS / CLOSED**.
- F-QA2-02 Sandboxed stdio NOT RUN: **OPEN / NOT RUN** (mandatory if sandboxed interop is claimed; DEFERRED only by explicit PO exclusion).
- F-QA2-03 Frontend 49 failures: **CLOSED as classification**; 49 inherited failures remain technical debt.
- F-QA2-04 Confinement proof: **CLOSED for Linux x64**; macOS/Windows/ARM64 confinement OPEN.
- P3 items: OPEN (disconnect/notification capture NOT RUN, manifest size field absent — sizes in report table, etc.). P0/P1 = 0.

### Release evidence audit / remaining risk

Verified target = release product code; added tests/harness live outside package. Residual: live provider unverified (mandatory for formal acceptance per closure doc), sandboxed stdio unverified, ARM64 runtime NOT RUN, Muse independent execution/checksum NOT RUN, frontend debt 49, P3 residuals.

### S04 closure qualification & S05 readiness

**Final Independent QA Verdict: BLOCKED** — mandatory verification incomplete (QA-03 live provider; QA-02 sandboxed stdio), PO decision required. Not FAIL: no product defect confirmed, P0/P1=0, architecture/release integrity maintained, unverified items explicitly separated. S04 is closure-ready except those mandatory items; S05 handoff is fit only after PO decides: (a) approve provider trial (approved NVIDIA/LAN/free model + credential + ledger; 429 stop) and supported-host sandboxed stdio run, then diff re-verify; or (b) explicitly DEFER provider/sandboxed-stdio/ARM64 with recorded acceptance, enabling PASS + PO UAT recommendation. Muse does not self-waive. **PO decision requested: S04 Formal Acceptance path and S05 entry.** QA verdict ≠ Formal Acceptance. S05 implementation, main merge, production remain HOLD until PO approval.

## Final closure — PO DEFER decision (2026-12-14)

PO decision 2026-12-14 07:46 KST: "provider/sandboxed-stdio/ARM64 DEFER 수용해, QA PASS로 종결해" — provider, sandboxed-stdio, and ARM64 are explicitly DEFERRED by PO acceptance.

### Final Independent QA Verdict: PASS

**S04 closure qualified; PO UAT recommended.** This supersedes the BLOCKED verdict above, solely on the basis of the PO DEFER decision for the three mandatory-open items. No unverified item is promoted to PASS:

| Item | Final status |
|---|---|
| QA-01 G13 recovery | PASS (evidence) |
| QA-02 MCP interop & sandbox | PASS for verified scope (bwrap Linux x64; unsandboxed interop evidence-conditional); sandboxed MCPilot stdio **DEFERRED by PO** (NOT RUN, not verified); Linux ARM64 runtime **DEFERRED by PO** (NOT RUN, not verified) |
| QA-03 Live provider | **DEFERRED by PO** (0 calls; LLM task success NOT VERIFIED) |
| QA-04 Regression classification | PASS (49 frontend failures = inherited tech debt) |
| QA-05 Architecture integrity | PASS (inherited, unchanged) |
| QA-06 Release integrity | PASS (evidence-conditional; no reassembly needed) |
| **Overall** | **PASS** (P0/P1=0; mandatory findings closed or PO-deferred) |

### DEFERRED items — impact and rationale

- **Live provider (DEFERRED, not verified):** Desktop/Server real-provider execution and LLM task success remain unverified. Impact: provider-specific behavior, credential/limit handling, and end-to-end AgentRunner quality carry residual risk into S05/UAT. Rationale: no approved NVIDIA/LAN/free model + credential + ledger was secured; PO accepted deferral rather than blocking S04 closure. Re-verify when an approved provider is available (429 stop rule applies).
- **Sandboxed MCPilot stdio (DEFERRED, not verified):** Interop PASS remains unsandboxed-conditional; bwrap confinement is proven on Linux x64 only. Impact: sandboxed product-path interop (macOS launch EPERM observed) is unproven. Rationale: supported-host run unavailable; PO accepted deferral. Re-verify on a supported host before claiming sandboxed interop.
- **Linux ARM64 runtime (DEFERRED, not verified):** Static verification only; runtime NOT RUN. Impact: ARM64-specific runtime defects would surface only in deployment/UAT. Rationale: no ARM64 runtime environment; PO accepted deferral. Re-verify when environment is available.

### Remaining risk & technical debt

Note: Codex engineering evidence returned after the BLOCKED verdict claims Linux ARM64 Pi 5 smoke 58/58 and real sandboxed MCPilot on Linux (see addendum above / PO_UAT_CHECKLIST.md). That evidence was not independently dispositioned in this closure; PO DEFER stands and both items remain NOT VERIFIED by Muse until diff re-verification.

Frontend 49 inherited failures (debt, not S04 regression); P3 residuals (disconnect/notification capture NOT RUN, manifest size field, etc.); Muse independent execution/checksum at final candidate NOT RUN (evidence-based verdict); deferred items above.

### S05 readiness

S04 handoff to S05 is fit with deferred items carried as explicit S05/UAT entry risks. **QA PASS ≠ Formal Acceptance.** PO decision requested: **S04 Formal Acceptance and S05 entry.** No S05 implementation, main merge, or production deployment before PO approval; HOLD maintained.

## PO Formal Acceptance & S05 entry authorization (2026-12-14)

PO decision 2026-12-14 08:12 KST: "S04 Formal Acceptance 승인해, S05 진입해" — **S04 Formal Acceptance APPROVED** and **S05 entry AUTHORIZED**.

- Basis: Final Independent QA Verdict PASS (commit `a900100`), P0/P1=0, PO UAT recommended.
- DEFER items remain **unverified, not PASS**: live provider (0 calls, LLM task success NOT VERIFIED), sandboxed MCPilot stdio (NOT RUN), Linux ARM64 runtime (NOT RUN). They carry into S05/UAT as explicit entry risks and require diff re-verification before any claim.
- S05 implementation does not start under this record; it awaits a separate S05 work order.
- Main merge and production deployment remain **HOLD** unless PO separately orders.

## DEFER re-judgment — PO-accepted disposition (2026-12-14)

PO decision 2026-12-14: "재판정 수용해, QA 문서 업데이트해" — PO accepted the S05-entry DEFER disposition draft. QA PASS and Formal Acceptance are unchanged; this section only reclassifies two deferred items for S05 planning. Muse independently re-checked the structured evidence `reports/b01-s04/hf02/closure-evidence.json` against `VERIFICATION_REPORT.md` §WO-B01-S04-HF02-CLOSE before recording: candidate pins (tag `b01-s04-core-hf02-qa1`, Desktop `db9a71a`, AGCore `b34bca0`), package hashes, ARM64 check list, MCP lifecycle fields, and provider status all match the report text. Muse independent execution remains 0; verdicts below are **evidence-conditional**.

- **Linux ARM64 runtime: DEFERRED → PASS (evidence-conditional).** Tagged linux-arm64 ZIP (SHA-256 `0ed6bafc…`, matching manifest) ran on Raspberry Pi 5, Debian 12/aarch64, packaged CPython 3.12.16: 58/58 checks PASS in structured evidence, including both starts/stops, attachment exact restore, and process/port cleanup. Scope: smoke suite only, no provider calls; other platforms' dispositions unchanged.
- **Sandboxed MCPilot stdio: DEFERRED → PASS for Linux scope (evidence-conditional).** Frozen `multi.tgz` passed stdio + Streamable HTTP lifecycle under bwrap on Pi 5 (0.8.0) and Ubuntu 22.04/aarch64 VM (0.6.1), identical result hash on both hosts; 4 list-change notifications per transport per host; catalogue/session cleared on disconnect; subprocess reaped; listener closed. Conditions attached to this PASS: Node ran with explicit `--node-inline-wasm-bounds` fixture option (default flags failed on Undici Wasm address space; product sandbox, address-space policy, allowlist, fail-closed behavior unchanged); fixture enabled network for loopback HTTP (default network-denial evidence remains the separate Linux x64 confinement test); in-place schema-update and fresh official SDK run were outside this targeted run (staged detach/attach exercised); **macOS sandboxed launch EPERM remains OPEN (P3, platform-scoped)**.
- **Live provider: DEFERRED, unchanged.** Still 0 calls; no approved model ID / credential / ledger (`real_provider: BLOCKED, model_calls: 0` in structured evidence). LLM task success NOT VERIFIED. 429-stop rule stands. This is now the only S05 entry risk of the original three DEFER items.

Standing residuals unchanged: frontend 49 inherited failures (tech debt), P3 items incl. macOS sandboxed launch OPEN, Muse independent execution/checksum NOT RUN. S05 entry risks shrink from three DEFER items to one (live provider).
