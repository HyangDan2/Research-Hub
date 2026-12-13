# PO UAT Checklist — B0.1 S04 Core HF02

Candidate: tag `b01-s04-core-hf02-qa1` (`db9a71a50f56092b64b1483650b7eb2d49f54431`), AGCore `b34bca0…`. Independent QA overall: **BLOCKED** (execution access; see MUSE_FINAL_QA_REPORT.md). PO UAT / Formal Acceptance: PENDING. S05 / main / production: HOLD. Do not UAT against Desktop branch HEAD — use the tag build; verify package SHA-256 against RELEASE_MANIFEST.json before install.

## Must-pass scenarios

1. Install tagged package on target platform; checksum matches manifest; app starts; version shows B0.1.
2. MCPilot0001 v0.1.0-alpha connect (stdio and Streamable HTTP): discovery lists tools; execute a tool; structured content returned intact.
3. Attach module → new tool appears without restart → execute new tool.
4. Detach module → removed tool execution blocked; existing tools still execute.
5. Schema-change module: changed tool requires fresh approval; old approval not reused.
6. Large tool result: full original preserved and restorable after context compaction and after app restart (byte-exact, Unicode/CRLF intact).
7. Managed attachment: exact bytes restored after restart; revoked/stale reference blocked.
8. Approval flow: approve/deny/expire behave; steering mid-run invalidates stale approval; cancel stops safely.
9. Sandbox: side-effecting tool requires approval; annotation-only read claim does not bypass approval.
10. Plan/Todo/Evidence: delivery gate reflects evidence, not todo completion alone.
11. Skill/workflow authoring: draft→validate→activate→restore; protected rule refusal.
12. Disconnect/reconnect: catalogue recovers; stale tools not callable during discovery failure.

## Known limitations to confirm acceptance

- Real LLM provider quality NOT VERIFIED (BLOCKED, no approved credential).
- Linux arm64 runtime NOT RUN (static only).
- Sandboxed stdio interop NOT RUN; G13 recovery evidence weak (P2).
- Independent QA execution at final candidate BLOCKED pending PO execution-access decision or local-engineer evidence.

## Sign-off

- [ ] PO UAT pass/fail per scenario recorded with build SHA + package hash.
- [ ] Formal Acceptance decision by PO (separate from QA verdict).
- [ ] S05 / main merge / production remain HOLD until PO releases each explicitly.

## Update 2026-12-13 23:16 KST

PO approved QA execution resume; independent execution still BLOCKED by execution-risk check (0 tests run). UAT must not treat QA as PASS. Checklist scenarios unchanged.

## Current engineering evidence and pending checks

- Desktop and Server real-provider quality remains BLOCKED. Use the approved model, candidate credential and existing Ledger before running. Stop at the first HTTP 429.
- Linux arm64 Desktop tagged ZIP ran on Raspberry Pi 5 with 58/58 engineering smoke checks. Record the user's own UAT platform separately.
- Real sandboxed MCPilot ran on Linux with the documented Node inline Wasm bounds option. The G13 populated recovery fixture passed. [Verification evidence and launch conditions](../hf02/VERIFICATION_REPORT.md#wo-b01-s04-hf02-close--2026-12-14)
- The local engineer returned targeted evidence. Muse's independent verdict remains BLOCKED pending review.

## Update 2026-12-14 — closure qualification (WO-B01-S04-HF02-FINAL-QA)

Overall QA remains **BLOCKED** (not PASS): G13, regression classification, architecture, release integrity PASS; Linux x64 bwrap PASS scope-limited. Mandatory open: live provider (0 calls), sandboxed MCPilot stdio NOT RUN, ARM64 runtime NOT RUN. P0/P1=0.
PO decision requested: (a) approve provider trial + supported-host sandboxed run, or (b) explicitly defer provider/sandboxed-stdio/ARM64 with recorded acceptance → then QA PASS + UAT recommendation. Formal Acceptance and S05 entry are PO decisions; S05/main/production HOLD until approval.

## Final update 2026-12-14 — QA PASS (PO DEFER)

PO explicitly DEFERRED provider / sandboxed-stdio / ARM64. **Overall Independent QA: PASS — S04 closure qualified, PO UAT recommended** (P0/P1=0). Deferred items are NOT VERIFIED and remain UAT/S05 entry risks: live provider quality, sandboxed stdio interop, ARM64 runtime. Checklist scenarios above unchanged; record deferred-item acceptance at sign-off.
QA PASS ≠ Formal Acceptance. PO decision requested: S04 Formal Acceptance + S05 entry. S05/main/production HOLD until PO releases each explicitly.
