# Evaluation Baseline / Candidate and Security Verification

2026-12-13 · WO-B01-S04-CORE · [Machine-readable summary](verification-summary.json) · [Pins](component-pins.json)

## Targeted regression

| Check | Frozen | Candidate | Interpretation |
|---|---:|---:|---|
| AGCore selected + S04 tests | 92 passed / 1 failed / 28 skipped | 104 passed / 1 failed / 28 skipped | Same failure ID. The macOS sandbox rejects the symlink-style Homebrew launcher before the child can execute. Supplemental resolved-launcher probe passes file, network and private-write confinement. |
| Frontend selected | 4 passed / 49 failed | 9 passed / 49 failed | Same failset under the same test command/module environment. Existing failures are the deferred polling case and legacy Workflow fixtures referencing removed runtime/UI dependencies. |
| TypeScript and Vite | Inherited | PASS on both profiles | Admin/Beta assets built under `/admin/hd2ai-beta/`. Desktop built with `/`. |
| Product browser fixtures | Inherited | PASS, Server and Desktop profiles | Stubbed transport. Actual App DOM, approval/deny/cancel/reconnect/steering/task display, Skill/Workflow draft/change/activate/restore/import/export, Workflow reference and Agent proposal. |
| Conversation task archive | Capability absent | 5/5 supplemental | Reopened SQLite fixture, restored the correct turn, rejected another workspace, branch, tenant and unbound run. |

The full inherited failset of 114 is retained as historical evidence. This work ran selected change-impact cases and did not rerun the full inherited suite. AGCore selection covered context, R36 product gate, R35/A2 HTTP/SSE/control/autonomy, policy, workspace recovery, library/S04 authoring and sandbox. New test files are `tests/test_b01_s04_{control,context_efficiency,authoring}.py`. [Historical HF01 failset](../../WO-B01-S03-HF01_REPORT.md)

An additional HTTP fixture held a tool in flight, posted steering, and confirmed the next model call received the instruction only after the original tool completed once. Security checks cover identical-call replay after ambiguous external dispatch, gate expiry and mismatched ID, cross-scope steering rejection, protected Rules, import/draft activation boundaries, scoped lazy discovery, stale loaded contracts, stale Workspace access and local revision checks. A real approved provider was never needed for the fixture evidence.

## Fixed scripted evaluation

Same three task scripts, tool outputs, expected statuses, process configuration and loopback ASGI. Usage values are emitted by the fixture. Timing is one observed harness measurement per case.

| Measure | Frozen | Candidate |
|---|---:|---:|
| Agent Task Success | 2/3 | 2/3 |
| Correct grounded fixture read | 1/1 | 1/1 |
| Identical retry after scripted timeout recovered | 0/1 | 0/1 |
| False completions in the failed case | 0 | 0 |
| Fixture input / output tokens | 120 / 30 | 120 / 30 |
| Model dispatches | 6 | 6 |
| Tool proposals / handler dispatches | 3 / 2 | 3 / 2 |
| Extra handler dispatches above the fixture target | 0 | 0 |
| Initial catalogue schema count (separate fixture) | 15 | 2 |
| Initial catalogue schema bytes / estimated tokens | 3,142 / 1,047 | 770 / 256 |

Both pins blocked the identical retry in this fixture configuration and accurately reported an unrecovered failure. The existing R35 scripted recovery regression also passed in the separate selected suite. The catalogue probe is an exposure measurement. Additional discovery turns for extension tools can offset its savings. Output quality, latency distribution, and real provider token/dispatch efficiency remain **NOT VERIFIED**.

## Candidate checks and handoff

See [Release Manifest](release-manifest.json) for the final candidate startup, package checks, SHA256SUMS and platform runtime status. [Muse QA guide](06_MUSE_QA_HANDOFF.md) · [Deferred / Blocked register](05_DEFERRED.md)
