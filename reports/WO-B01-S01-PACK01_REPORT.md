# WO-B01-S01-PACK01 — HDAI Desktop B0.1 Self-contained Portable Packages

- Date: 2026-12-10
- Scope (PO final execution order):
  1. HF02-R1 final contract correction (closure).
  2. Network freeze metadata correction.
  3. PACK01: self-contained portable ZIPs only.
  4. Final delivery.
- Constraints held:
  - No feature work, no new bypass logic, no real provider call.
  - No main merge, no S02.
  - Network sources (Gateway, DTA) not modified.
- **Checkpoint 1 HOLD.**

## 1. HF02-R1 Final Contract Correction — closure

The implementation is AGCore `403bb8b`, from the HDAI B0.2 session; see `reports/WO-B01-INT04-HF02-R1_FINAL_REPORT.md`. It is re-verified here.

| Item | Requirement | Evidence | Result |
|---|---|---|---|
| FIX-01 | Ready only when DTA `/ready` has a valid `routes.chat.ready=true` **and** `/limits` is a valid contract (positive integer `context_tokens`, `max_output_tokens`) | `app/gateway/client.py` `get_route_status()` Desktop branch; the `adapter_limits` fallback is removed | PASS |
| FIX-01 | `/ready` 404, abnormal response or schema mismatch → Not Ready (`model_readiness_unavailable`) | `test_invalid_ready_with_valid_limits_is_not_ready` (9 variants) | PASS |
| FIX-01 | Mock doubles follow the real DTA `d3838bb` `/ready` contract | `test_desktop_adapter_separation.py` (`/ready` added, 503 while a route is unassigned) | PASS |
| FIX-01 | Mock mode is never shown as a ready provider | `test_mock_mode_is_never_reported_as_a_ready_provider` (`reason: mock_mode`) | PASS |
| FIX-02 | `/ready` OK + `/limits` OK → Ready | `test_adapter_status_ready_ignores_unassigned_embedding`, `test_agent_status_desktop_ready` | PASS |
| FIX-02 | `/ready` invalid + `/limits` OK → Not Ready; `/ready` OK + `/limits` invalid → Not Ready | 9 + 4 parametrized cases | PASS |
| FIX-02 | Missing credential → Not Ready | `test_missing_credential_is_not_ready_even_if_limits_answers`, `test_adapter_status_follows_adapter_verdict[credential_not_configured]` | PASS |
| FIX-02 | Server request compatibility with the **frozen Gateway `70eb0c3`** | `/internal/{route}/chat/completions` still calls `prepare()` without reading the request `model`. `packages/hd2_inference_engine` is unchanged between `39a55b5` and `70eb0c3`. `/internal/{route}/status` schema is unchanged. `tests/test_gateway.py` at `70eb0c3`, which includes chat bodies without `model` and a forged `model`, passes **46/46**. | PASS |
| FIX-02 | Changed-scope tests only | AGCore 33/33 (`test_hf02_r1_contract_normalization.py` + `test_desktop_adapter_separation.py`) | PASS |
| FIX-03 | Final AGCore SHA | **`403bb8b5c6b38028a606dc38f5b3c52bf859966a`** (`feat/b01-s01`, pushed) | Confirmed |
| FIX-03 | Assembly pin and manifest | `scripts/assemble_b01.sh` `AGCORE_SHA` = `release-manifest.json` = `403bb8b` (Desktop `66dcb3e`) | PASS |
| FIX-03 | DTA pin `d3838bb` kept | `DTA_SHA` and manifest | PASS |
| FIX-03 | Assembled SHA = provenance | In each of the 4 ZIPs, `app/components/agcore` is file-for-file equal to `git archive 403bb8b`, and the provenance records `403bb8b` (§4) | PASS |

Product-level re-check on the final macOS arm64 package (§5): **mock E2E 21/21**.
- No model: `model_not_assigned`, send blocked.
- Chat assigned while embedding and reranking stay unassigned: Ready, a run is created and the reply renders.
- The provider received the DTA-assigned `mock-model`, not the route id.
- Model disabled: Not Ready again.

Gateway, DTA, AGTools and Frontend: unchanged.

## 2. Network freeze metadata correction (Desktop `51e3058`)

| Item | Before | After |
|---|---|---|
| DTA | `d3838bb` | `d3838bb` (kept) |
| Gateway (server, not bundled) | not recorded in the Desktop manifest | `network_freeze.gateway` = AGPilot0010 `70eb0c3` (`fix/b01-uat-hf03.1`) |
| `ENGINE_SHA` (`packages/hd2_inference_engine`) | `5806381` (`feat/b01-net01`) | `70eb0c3`. The package tree is byte-identical at both SHAs (git tree `3245bcb`), so this is a metadata change only. |
| `release-manifest.json` `release` | `B0.1-INT02` | `B0.1-S01-PACK01` |

No network source was modified. Note: `reports/B01-PACK01_BASELINE.md` lists `ENGINE_SHA` `5806381`. That was the state before this correction. The tree is identical, and the file is left as written.

## 3. Deliverables

Location: `AGPilot0017/dist/portable/`, on the build Mac. The ZIPs are not uploaded anywhere: no GitHub pre-release, per the standing constraint.

| Package | Target | Size | SHA-256 | Status |
|---|---|---:|---|---|
| `HDAI-B0.1-macos-arm64.zip` | macOS 14+ (Apple silicon) | 190,462,538 B | `8b12c4e55a28612721e679b84bc3fde53c13b251b0a3b5a9f067ca2053f3ad58` | **VERIFIED** (macOS 15.7.9 arm64) |
| `HDAI-B0.1-win-x64.zip` | Windows 10/11 x64 | 180,781,973 B | `5db033611e7d6342fdde87a91c3093392c7770429b041222df3999b94971d71c` | Built, static checks PASS — **runtime NOT VERIFIED** |
| `HDAI-B0.1-linux-x64.zip` | Linux x86_64, glibc 2.28+ | 224,577,503 B | `29ec3a46f106700cd07771f96fe7f65fa78f78ef0845c4056da14e2a7ef70bde` | Built, static checks PASS — **runtime NOT VERIFIED** |
| `HDAI-B0.1-linux-arm64.zip` | Linux aarch64, glibc 2.28+ | 213,379,013 B | `931144628e49041288ccdca14e5847bd5251f8e620f5757b86d73de26b8377c0` | Built, static checks PASS — **runtime NOT VERIFIED** |
| macOS x64 | macOS Intel | — | — | **BLOCKED, not built** (§6) |

The same values are in `dist/portable/SHA256SUMS` and `evidence/b01-pack01/SHA256SUMS`. Per-package provenance is in `evidence/b01-pack01/provenance/`.

### Package layout (every platform)
- `runtime/`: CPython **3.12.16**, python-build-standalone release `20261208` (`install_only_stripped`).
  - The tarball sha256 is checked against the release's published digest.
  - All 72 pins of the platform lock are preinstalled from that platform's binary wheels (`--only-binary=:all: --no-deps`). The engine and DTA are pure-Python wheels built from their pinned sources.
  - No editable installs.
  - Bytecode is precompiled with `checked-hash`, so it stays valid after unzip on any PC.
- `app/`:
  - `hdai` (Desktop `27c79d2`).
  - `components/agcore|agtools|dta`, exported from the pinned SHAs.
  - `components/frontend`: the prebuilt frontend, reused. It was built from `705e8aa` with the same VITE flags, and its dist tree hash `c82100…` is verified against the INT04 provenance.
  - `release-manifest.json` and `assembly-provenance.json`.
- Launchers:
  - Windows: `HDAI.cmd` and `HDAI-Start/Stop/Status/Models/Logs.cmd`, now using `runtime\python.exe`.
  - macOS / Linux: `./hdai` (start, status, stop, open, models, logs), plus `HDAI-Start/Stop/Status.command` on macOS.
  - All keep the HF01 FIX-04 isolation (`-P`, run inside `app/`, `PYTHONPATH` = `app` only, `HDAI_STRICT_COMPONENTS=1`) and add `PYTHONNOUSERSITE=1`.
- `tools/`: `smoke_b01.py`, `browser_smoke_b01.py`, `hdai_logs.py`.
- `README-PORTABLE.md`: end-user guide (extraction, quarantine removal, run, smoke).
- **Prerequisites on the target: none.** No Python, Node or Git; nothing is downloaded or installed at run time.
  - The Windows runtime ships `vcruntime140.dll` and `vcruntime140_1.dll`.
  - The W-AG-01 compat shim is installed in the Windows runtime's site-packages.
- Retired: the INT04 Local Assembly route (`setup-runtime.ps1`, `assemble_b01_windows.py`, `assemble_b01.ps1`). The build is now `scripts/pack_b01_portable.py`, run on one host for all targets.

## 4. Manifest and SHA consistency (all 4 ZIPs, independent check)

Final ZIPs were built from committed sources: Desktop `27c79d2`, 0 uncommitted assembly inputs. `pack_b01_portable.py` refuses to build if `release-manifest.json` differs from the pins.

| Check | win-x64 | macos-arm64 | linux-x64 | linux-arm64 |
|---|---|---|---|---|
| ZIP sha256 = `SHA256SUMS`; CRC test | PASS | PASS | PASS | PASS |
| `components/agcore` = `git archive 403bb8b` (file by file) | PASS | PASS | PASS | PASS |
| `components/agtools` = `git archive a3fa49a` | PASS | PASS | PASS | PASS |
| `components/dta` = `git archive d3838bb` | PASS | PASS | PASS | PASS |
| Manifest component SHAs = provenance; network freeze DTA `d3838bb`, Gateway `70eb0c3` | PASS | PASS | PASS | PASS |
| All 72 lock pins installed at the pinned version (build-time check) | PASS | PASS | PASS | PASS |
| Native binaries match the target architecture (`file`) | PE32+ x86-64 | Mach-O arm64 / universal2 | ELF x86-64 | ELF aarch64 |
| Platform specifics | `.cmd` files CRLF and ASCII, no symlinks | launcher and python executable, 10 symlinks kept | executable bits; 1049 symlinks; terminfo 2871 entries | same as linux-x64 |

Notes:
- The only foreign-architecture files are pip's stock `distlib` launcher templates (`t64.exe`, `w64-arm.exe`, …), shipped as-is in the official runtime and never executed.
- The Linux runtimes contain `share/terminfo` names that differ only in case. These cannot be extracted on a case-insensitive build host, so they are copied from the verified tarball directly into the ZIP, with modes and links preserved. This is recorded in provenance as `members_zipped_from_tarball`.

Evidence: `evidence/b01-pack01/zip_static_checks.txt`.

## 5. Runtime verification — macOS arm64 (final ZIP)

The ZIP was extracted with `unzip` into a path containing Korean and spaces (`…/final 검증/`). Every run used `env -i` and a PATH **without python, git or node**.

| Check | Result |
|---|---|
| Product smoke `tools/smoke_b01.py` (bundled runtime): start, components, persistence, restart, stop, port release, orphan processes, user state untouched | **52/52** |
| HF02-R1 mock E2E (loopback mock OpenAI-compatible provider registered in DTA, Playwright UI) | **21/21** |
| Browser rendering smoke (`--url` against a stack started by `./hdai`) | **24/24** (see note below) |
| `./hdai` started from `/`: start, status, stop; all services and ports released | PASS |
| `services.json` component paths are all inside the package; interpreter = `…/runtime/bin/python3` | PASS |
| Imports in isolated mode (`-I`): fastapi, uvloop, langgraph, pymupdf 2.2, onnxruntime 1.32.0, numpy, lxml, Pillow, the engine, DTA | PASS |
| Real provider calls | 0 |

Browser smoke note: HF02 reported 25 because it ran in `--app` mode, which adds its own isolated start and stop checks (2). `--url` mode adds a loopback check (1) instead. The 22 checks the two modes share all pass.

Evidence: `smoke_macos_arm64_final.json`, `hf02_r1_readiness_e2e.json`, `hf02_r1_chat_ready_sent.png`, `browser_smoke_macos_arm64.json` and `.png`.

## 6. NOT VERIFIED and BLOCKED

| Platform | State | Reason / what remains |
|---|---|---|
| Windows x64 | **NOT VERIFIED** (runtime) | No Windows host. Static checks PASS. To verify: extract, run `runtime\python.exe tools\smoke_b01.py`, then `HDAI-Start.cmd` (`README-PORTABLE.md` §1–3). |
| Linux x64 / arm64 | **NOT VERIFIED** (runtime) | No Linux host or container runtime on the build Mac. Static checks PASS. To verify: `unzip` (keeps modes and symlinks), `./runtime/bin/python3 tools/smoke_b01.py`, then `./hdai`. |
| macOS x64 | **BLOCKED** (not built) | The validated lock cannot be reproduced. The pinned `onnxruntime==1.32.0` publishes no macOS x86_64 wheel (last x64: 1.23.2), nor does `pymupdf==2.2` (last x64: 1.28.2). `pymupdf4llm` and `pymupdf_layout` 2.2 require `pymupdf==2.2` exactly, and pymupdf 2.2 requires onnxruntime. Every other pin (70) has a macOS x64 wheel. **PO decision needed:** keep it unsupported, or approve a separate macOS x64 lock (older pymupdf and onnxruntime, which needs requalification). Running the arm64 package on Intel Macs is not possible. |

Platform minimums imposed by the pinned wheels:
- macOS 14 or later: `onnxruntime 1.32.0` ships `macosx_14_0_arm64` only.
- glibc 2.28 or later: `manylinux_2_28` for onnxruntime, pymupdf and numpy.

## 7. SHAs

| Repo | Branch | SHA |
|---|---|---|
| AGPilot0017 (Desktop) | `feat/b01-s01-windows` | **`27c79d2`** (packaging), `51e3058` (network freeze metadata), `66dcb3e` (AGCore pin `403bb8b`) |
| AGPilot0005 (AGCore) | `feat/b01-s01` | **`403bb8b`** (final) |
| AGPilot0006 (AGTools) | `feat/r36-pre` | `a3fa49a` (unchanged) |
| CDXPilot0007 (DTA) | `feat/b01-net01` | `d3838bb` (unchanged, frozen) |
| AGPilot0010 (Gateway, server) | `fix/b01-uat-hf03.1` | `70eb0c3` (unchanged, frozen; Desktop bundles only its identical engine package) |
| AGPilot0011 (Frontend) | `feat/b01-s01` | `705e8aa` (unchanged) |

**STOP. Checkpoint 1 HOLD.** No main merge and no S02.
