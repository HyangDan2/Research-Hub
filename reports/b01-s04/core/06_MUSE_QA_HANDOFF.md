# Muse QA Handoff and Launch / Rollback Guide

2026-12-13 · WO-B01-S04-CORE · [Release Manifest](release-manifest.json) · [Component Pins](component-pins.json) · [Evidence](04_VERIFICATION.md)

## Candidate and isolation

1. Use the manifest's candidate files and check `shasum -a 256 -c SHA256SUMS` in the artifact directory (on Windows, use `Get-FileHash -Algorithm SHA256`). Keep the candidate and previous releases separately.
2. **Desktop portable**. Extract the matching ZIP to a fresh directory. Use the shipped launcher and README. Launch with a new `--state-dir` and unused UI/DTA/AGTools/AGCore ports; use `--no-open` if testing headlessly. Existing installers, processes and state directories are outside scope. macOS development App bundle also requires matching Python 3.12 on the host.
3. **Server candidate**. Extract the server tarball to a new directory. Keep component working dirs isolated so `app.main` does not resolve the other component's package. Use installed isolated Python runtimes from each component's lockfile. Run the [Server smoke](smoke_server_candidate.py) against this directory after supplying the AGCore/AGTools Python and Gateway Python. The script uses loopback-only ephemeral ports, fresh config and state, and no provider credentials. Static path is `/admin/hd2ai-beta/`. A Linux/SSO candidate session uses approved isolated routing and separately provisioned local credentials. Production Nginx changes are outside scope.
4. To rebuild, check out the exact commits in [pins](component-pins.json). Use Desktop `scripts/assemble_b01.sh` with a new `HDAI_ASSEMBLE_OUT`, then `scripts/pack_b01_portable.py` with the pinned component archives, matching frontend dist/provenance and the verified wheel cache. Server uses [build script](assemble_server_candidate.sh). Do not combine Server Gateway's pin with Desktop's bundled engine reference.
5. To roll back the candidate, stop its own supervisor/services and verify candidate ports are free. Restart the previously selected candidate from its original operating path and state only if needed. Preserve test state for traces. Do not redirect a candidate DB to a prior binary.

## Independent QA scenarios

| ID | Mode | Action and expected evidence |
|---|---|---|
| QA-01 | Server/Desktop offline | Start a run, execute model-selected read then a guarded write. While paused, verify no write, consume `Last-Event-ID`, approve, and verify the same `run_id` and one effect. Repeat with reject, cancel, stale gate, timeout and capability/revision change. |
| QA-02 | Offline, varied timing | Add steering while a tool is running and while approval is pending. Verify an applied event at a safe boundary and no reuse of old approval, arguments or completed calls. Verify an unconfirmed external outcome cannot be replayed. |
| QA-03 | Workspace fixture | Create an evidence-bearing read, force compaction, and resolve its scoped revision receipt. Reject stale or foreign references. Change a managed file and restore its retained revision as a new revision. Verify external/mounted rollback refusal. |
| QA-04 | Offline | Use product UI to create/edit/preview/import/export a Skill and Workflow, activate the saved revision and restore the preceding one. Ask Agent for a proposal, confirm only reviewed drafts are saved, and run the active Workflow through the existing Agent entry. Validate input types, scope, disabled revision and protected Rule refusal. |
| QA-05 | Offline | Confirm task progress and observed tool-call evidence through SSE and REST. Reopen the conversation and verify scoped plan restoration. Request a deliverable without creating it and verify final state follows the Delivery Gate. |
| QA-06 | Platform / directory isolation | Reproduce the Desktop smoke, check Linux/Windows package launch in isolated hosts, test MCP negative file/network/credentials cases and stop-process cleanup. Compare observed outcome to the [sandbox matrix](02_SANDBOX_AND_EFFECTS.md). |
| QA-07 | Offline and separately approved provider | Compare the frozen evaluation fixture and candidate case-by-case. Provider-dependent quality can be tested only with approved free routes, total cap and first-429 stop. Review F04/F06 PENDING provenance before a compliance verdict. |

The [browser fixture](browser_fixture.mjs) exercises both compiled product profiles with simulated network responses. Invoke it with `node browser_fixture.mjs <desktop|server> <dist>`, installed `playwright-core` (or set `S04_PLAYWRIGHT_MODULE` to its path), and Chromium. Set `CHROMIUM_PATH` to use a specific local Chromium build.

Use the [fixed comparison fixture](fixture_eval.py) and [catalogue probe](catalogue_probe.py) under matching Git archives. Copy the fixture as `tests/test_s04_fixture_eval.py` inside each archive, set `S04_EVAL_OUT` to a fresh output file, and run that test via Python 3.12 and pytest from that archive. Run the catalogue probe with that archive on `PYTHONPATH`. No boundary requires independent QA to start a real provider.
