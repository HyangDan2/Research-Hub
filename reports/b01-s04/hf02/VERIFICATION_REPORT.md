# HF02 Verification and Reproduction

The official release's `multi.tgz` was verified against `SHA256SUMS.txt` with SHA256 `d8e71dd6573f7396f0a87f57ad79085cd8742966a2684a23b429fe33a4db0ec8`. The E2E executed its frozen server bundle with a temporary loopback configuration. The schema-update fixture adds a manifest-pinned data module to an isolated copy of the catalogue. The frozen server bundle and original module artefacts retain their release bytes. The independent official TypeScript SDK client resolved version 1.32.2 from the frozen source checkout's lock. [Reference Release](https://github.com/HyangDan2/MCPilot0001/releases/tag/v0.1.0-alpha)

```sh
PYTHONPATH=<pinned-AGCore> AGCORE_ENV=development \
  AGCORE_MCP_STDIO_ALLOW_UNSANDBOXED=true \
  <python-3.12> verify_reference.py <extracted-multi> \
  --fixture-unsandboxed --sdk <frozen-source-with-npm-ci> \
  --legacy-fixture <pinned-AGCore>/tests/fixtures/mcp_stdio_server.py \
  --out mcpilot-full-e2e.json
```

The loopback interoperability test uses the existing fixture-only stdio opt-in because the local sandbox blocks the Homebrew Node dynamic loader. This setting belongs to the isolated test launcher. Product sandbox settings and egress allowlists remain in force. Compare both protocol versions, full schema, raw blocks, prior/later catalogue snapshots, effect gating, and stale approval rejection using the sanitized evidence. [E2E Evidence](mcpilot-full-e2e.json)

## Candidate smoke

| Candidate runtime | Result |
| --- | --- |
| Desktop Windows x64 | 59/59 PASS |
| Desktop Linux x64 | 58/58 PASS |
| Desktop macOS arm64 | 58/58 PASS |
| Server Linux x64 | 6/6 PASS |
| Desktop Linux ARM64 | STATIC VERIFIED / RUNTIME NOT VERIFIED |

Windows and Linux package outputs are attached to [CI 49112923573](https://github.com/HyangDan2/AGPilot0017/actions/runs/49112923573). The macOS package also ran the complete MCPilot E2E using its bundled Python and AGCore tree. Two local macOS startup attempts under concurrent removable-drive writes timed out at unchanged AGTools startup. The same HF02 package passed after build writes finished. The Server frontend build completed on the release pin, and its two subpath checks were executed separately after a host temporary-file write failure.

Targeted regression passed 30 AGCore and 13 AGTools tests, including HF01 offloading/exact restoration, Attachment original, progressive discovery and Approval/Resume. A first concurrently executed run timed out in two existing fixture polls, which passed on rerun. Sandbox checks passed 31 cases. The remaining macOS sandbox Python-launch case failed identically on exact HF01 baseline `9022c7f`, with `sandbox-exec` refusing the host interpreter. Two historical R3 suites still reference Workflow API symbols that were already absent at HF01. No prior failset or deferred verification is promoted here.

## Real Provider

Desktop and Server remain BLOCKED. No approved free model and candidate credential with a confirmed remaining ledger were available. No provider request was made. Existing 429 stop and no-retry rules apply to a separately authorized trial.

## QA-B01-S04-CORE-FINAL finding follow-up

Engineering evidence for Muse's diff-focused review. The release tag still resolves to Desktop `db9a71a50f56092b64b1483650b7eb2d49f54431` with AGCore `b34bca0196d765d3f08ea2e79b1891623b827b99`. The [architecture snapshot](../core/03_ARCHITECTURE_AND_IMPLEMENTATION.md) remains UNCHANGED. Muse's verdicts are recorded in the [independent QA report](../qa/MUSE_FINAL_QA_REPORT.md).

| Finding | Engineering evidence | Muse disposition |
| --- | --- | --- |
| BLOCKER-QA-EXEC | Local engineering ran `python -m pytest -q tests/test_b01_s04_*.py` on the exact pinned AGCore and obtained 18 passed. The same 18 passed with the G13 assertions added. No external model calls. | Evidence returned. Overall independent QA remains BLOCKED pending Muse review. |
| F-QA2-01 | [Test-only commit](https://github.com/HyangDan2/AGPilot0005/commit/32117a181d5a06dde118714fe63c1170ab2cee4d) adds a failed refresh, refusal to dispatch, and recovery to a populated, different catalogue. The newly listed tool executes through OmniToolRuntime with the published schema and exact result. The prior empty-catalogue check still runs. | Evidence ready for targeted re-verification. |
| F-QA2-02 | The private MCPilot `multi.tgz` matched its own `SHA256SUMS.txt`. Running the frozen server through the production stdio path with the sandbox enabled on macOS failed at launch. Node reached its loader and received `EPERM` while resolving an ancestor of the fixture directory. The local disk could not provision an alternate fixture directory. Sandboxed interoperability remains unverified. | OPEN. A sandboxed run of the frozen MCPilot bundle is still required on a supported host. |
| F-QA2-03 | The three selected Frontend suites ran on Node v22.23.4 against frozen baseline `497facc7d62908efbef04f24e195b2ac4de35575` and HF02 `038e79b73bd4a458755411a411ab72ebc9566e42`. Baseline 4 pass / 49 fail. HF02 9 pass / 49 fail. Exact failed test-name sets and failure types matched. The 48 inherited workflow hook failures could not resolve the removed `workflowClient.ts`. One inherited deferred-polling test failed before final content. All five S04 same-run tests passed. | Triage ready for review. The inherited suites still report their failures. |
| F-QA2-04 | macOS Python child launch failed with `Operation not permitted`. The [Linux x64 engineering job](https://github.com/HyangDan2/AGPilot0005/actions/runs/49122319390) checked out the exact AGCore pin and used real bwrap network, filesystem and process isolation. `tests/test_r32_sandbox_confinement.py` returned 3 passed, including the child-process test for denied reads and network access and successful workdir writes. | Evidence ready for review. Platform scope is Linux x64 / Ubuntu 22.04. |

For F-QA2-03, run `node --test tests/agent-client.test.mjs tests/workflow-fix05.test.mjs tests/workflow-ui.test.mjs` from `hd2ai-beta` at both pins with the same dependencies and shared package resolution. The SHA-256 of the 49 sorted failed names, one UTF-8 title per line with a trailing newline, is `96e11f1babe26a274cbf3475944e19764adaf80d38f7f80542aae48d41fc414c`.

### Frozen release integrity

The release and Research-Hub copies of `component-pins.json` and `RELEASE_MANIFEST.json` were byte-identical. All five SHA-256 values in the HF02 `SHA256SUMS` file matched the manifest and GitHub asset digests. The Server tarball was also streamed from GitHub and hashed directly. The four Desktop ZIP values were compared using GitHub metadata.

| HF02 release asset | Bytes |
| --- | ---: |
| `HDAI-B0.1-win-x64.zip` | 181757595 |
| `HDAI-B0.1-macos-arm64.zip` | 191557837 |
| `HDAI-B0.1-linux-x64.zip` | 225712999 |
| `HDAI-B0.1-linux-arm64.zip` | 214513521 |
| `HD2AI-Server-B01-S04-Core-HF02.tar.gz` | 10389234 |

Use the HF02 release tag for QA and UAT. Desktop development HEAD `b824a2d298ba1ab51c0fcf9dc54a60a62d197a8c` adds two CI-only commits after the release SHA. The [Windows and Linux Desktop package CI](https://github.com/HyangDan2/AGPilot0017/actions/runs/49112923573) checks the release ZIPs against the listed hashes before execution. macOS Desktop and Linux Server runtime counts above are inherited engineering evidence. Linux arm64 runtime remains NOT RUN.

The historical HF01 manifest uses `desktop_assembly_sha`, `desktop_python`, `download_access` and `server_frontend_base_path`. HF02 uses `assembly_sha` and records workflow provenance. Its pinned Desktop checkout holds the CPython 3.12 dependency locks, its release requires private-repository read access, and the Server frontend uses `/admin/hd2ai-beta/`. The HF02 package checks use `SHA256SUMS`. MCPilot uses its separately released `SHA256SUMS.txt` for `multi.tgz`.

Disconnect and directly captured notification receipt are still unverified. The earlier P3 security observations and stale test collection remain open for their respective owners. HF02 is the active QA candidate, and HF01 remains the rollback. Desktop and Server real-provider verification remains BLOCKED, with zero provider calls. PO UAT and formal acceptance remain PENDING. S05, main merge and production deployment remain HOLD.

## WO-B01-S04-HF02-CLOSE · 2026-12-14

Candidate `b01-s04-core-hf02-qa1` / Desktop `db9a71a50f56092b64b1483650b7eb2d49f54431` / AGCore `b34bca0196d765d3f08ea2e79b1891623b827b99`. The [release manifest](RELEASE_MANIFEST.json) remains byte-identical to the tagged release asset. Direct SHA-256 verification downloaded or streamed each of the five immutable packages and matched both manifest and release `SHA256SUMS`. HF01 remains the rollback candidate. [Structured engineering evidence](closure-evidence.json)

| Item | Engineering outcome | Evidence type |
| --- | --- | --- |
| Linux arm64 Desktop | 58/58 on Raspberry Pi 5, Debian 12/aarch64, packaged CPython 3.12.16. The immutable ZIP was hashed on the engineer host and Pi. Both starts and stops, attachment exact restore, and process/port cleanup passed. No external provider calls. | Tagged package, actual hardware and services |
| F-QA2-02 · Linux sandboxed MCPilot | Frozen `multi.tgz` passed the stdio and Streamable HTTP lifecycle on Pi (bwrap 0.8.0) and Ubuntu 22.04/aarch64 VM (bwrap 0.6.1). Each transport received four actual list-change notifications on each host. Both cleared their catalogue on disconnect, HTTP cleared its session, stdio reaped its subprocess, and the loopback listener refused new connections. | Actual MCP server and sandbox, loopback management, staged synthetic schema-change module |
| G13 / F-QA2-01 | On test-only commit `32117a181d5a06dde118714fe63c1170ab2cee4d`, the target pytest case passed again. The prior catalogue remained hidden during failing discovery, dispatch was refused, and a populated replacement exposed a new tool that ran via Omni with its published schema. Source diff outside that test file was empty. | Protocol fixture on production runtime code |
| Desktop and Server real Provider | **BLOCKED**, zero model calls. Earlier NVIDIA and Nano records cover S03 embedding work. No HF02-approved model ID, candidate credential reference and current Ledger with remaining allowance were established. No existing ledger was reset. | Preflight only |

The direct command for MCP used `AGCORE_ENV=production`, packaged AGCore and Python, verified Node 22.23.4 and `verify_reference.py frozen --node-inline-wasm-bounds --out mcp-sandbox-closure.json`. An initial run with default Node flags failed on both hosts when Undici requested Wasm address space. The explicit fixture option uses Node's inline Wasm bounds checks. The existing AGCore sandbox and address-space policy, command allowlist and fail-closed behavior were used for the successful runs. The fixture enables network for the loopback Streamable HTTP transport. The separate Linux x64 confinement test remains the evidence for default network denial. The in-place schema-update case and a fresh official SDK run were outside this targeted run; the existing staged detach/attach variant remains the exercised scenario.

The Pi run reused the existing ControlMaster, executed as the restricted QA UID in private scratch, and used the ZIP's `tools/smoke_b01.py --app <tagged-package>/app --work <scratch>/desktop-smoke-work --out pi-arm64-smoke.json`. The individual check results are included in the engineering evidence. Existing PASS suites on Windows, macOS, Linux x64 Desktop and Linux x64 Server were not repeated. Their original engineering and independent dispositions remain separate. The 49 inherited Frontend failures are tracked in the [technical debt backlog](../03_BACKLOG_MAPPING.md#s04-hf02-기술부채).

[Targeted Muse review request](../qa/HANDOFF_S04_FINAL_QA_MUSE.md#targeted-re-verification-request--wo-b01-s04-hf02-close) covers the engineering evidence. Overall Independent QA and Formal Closure remain BLOCKED pending the independent verdict and real Provider results.
