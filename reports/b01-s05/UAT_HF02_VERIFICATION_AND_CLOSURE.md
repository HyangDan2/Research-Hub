# D-03 — UAT HF02 Verification & Engineering Closure

- **Work Order**: `WO-B01-S05-UAT-HF02 — REV.01 FINAL`
- **Candidate**: `b01-s05-native-uat-hf02-qa1`
- **Assembly SHA**: `a0a46b49f6b0fe05dab31376bb48712305461a82`
- **Engineering Disposition**: **ENGINEERING VERIFIED / PERFORMANCE NOT VERIFIED**
- **Independent QA**: **PENDING (Muse Diff-Focused Audit)**
- **Main Merge / Production Deployment**: **HOLD (PO Decision)**

## 1. Engineering Verification Results

| Verification Suite | Scope / Pin | Result | Raw Evidence SHA-256 |
|---|---|---|---|
| AGCore Targeted + Regression (`pytest`) | `AGPilot0005` @ `35410d99630aec2eb4f76d4c6383e0b3228c45db` (`test_b01_s05*.py`, `test_b01_s04_native_hf01.py`, `test_b01_s04_authoring.py`, `test_b01_s04_control.py`, `test_b01_s04_hf02_mcp.py`) | **53/53 PASS** (0 failures, 3.45s) | `2f6824c504a4bf8132c714b8f338fe6ed1076dd495eecfc8ae6f5f5e0aec41b1` (`hf02_agcore_junit.xml`) |
| Frontend Desktop & Server Build (`vite build`) | `AGPilot0011` @ `53b12db29ab5ec421311c4154cddf67db6b76df6` (`VITE_BASE_PATH=/` and `/admin/hd2ai-beta/`) | **PASS** (2,426 modules, verified `/admin/hd2ai-beta/assets/`) | Build verified in assembly |
| Packaged macOS ARM64 Smoke (`smoke_b01.py`) | `HDAI-B0.1-macos-arm64.zip` | **58/58 PASS** (`provider_requests = 0`) | `4e3beccfb77922d7e198cae0a2accf70a6a0f95f96140aba92e8952ad602331e` (`hf02_macos_smoke.json`) |
| Packaged Server Local Smoke (`smoke_server_candidate.py`) | `HD2AI-Server-B01-S05-NATIVE-UAT-HF02.tar.gz` | **6/6 PASS** (`provider_requests = 0`) | `6eb545eabb4cf19a77593106a717d2613b68d8cf24eb881e504efaf197c9fff7` (`hf02_server_smoke.json`) |
| Static Package Integrity & Pin Byte-Identity | All 5 archives vs SSoT `component-pins.json` | **5/5 PASS** (zero CRC errors; `pins_sha256 = f90a6c7d90f8607a7203acc5bfe9c410e8ea97858d4c41ad679dc7a196babbeb`) | `f90a6c7d90f8607a7203acc5bfe9c410e8ea97858d4c41ad679dc7a196babbeb` |
| External Provider Calls | All Engineering suites | **0 calls** (`PERFORMANCE NOT VERIFIED`) | Confirmed in smoke JSONs |

## 2. Finding Disposition Summary

| ID | Description | Disposition |
|---|---|---|
| HF02-F01 | Native folder IPC capability & error surfacing | **CLOSED (Engineering)** — Frontend & AGCore live in ZIP; Rust `main.rs` / `capabilities/default.json` committed at `a0a46b49` (Windows runner rebuild needed for new `HDAI.exe`) |
| HF02-F02 | Opaque handle + binary `hdai_read_staged_file` (no Base64 IPC) | **CLOSED (Engineering)** — Rust & Frontend wired with backward compatibility for prior `HDAI.exe` |
| HF02-F03 | Windows/UNC path classification & 5s bounded stat probe | **CLOSED (Engineering)** — Direct pytest PASS (`test_b01_s05_uat_hf02.py`) |
| HF02-F04 | Managed Authoring Tools (`project.memory_save`, `project.skill_draft_save`, `project.workflow_draft_save`) + `.agcore` raw block preserved | **CLOSED (Engineering)** — Direct pytest PASS including negative security tests |
| HF02-F05 | S05 Adaptive default activation (Desktop & Server) + 1-time idempotent Tool Policy Migration (`v2`) | **CLOSED (Engineering)** — Direct pytest PASS (`admin-full`, custom profile & manual disable preserved) |
| HF02-F06 | Token reservation refund when provider omits `raw.usage` | **CLOSED (Engineering)** — Direct pytest PASS (`test_b01_s04_control.py` + `test_b01_s05*.py`) |
| HF02-F07 | `.sw-manager-modal` / `.modal-dialog` opaque Light/Dark surface | **CLOSED (Engineering)** — CSS & Vite Desktop/Server build PASS |
| HF02-F08 | Long-running task recovery / HF01 PASS preservation | **PRESERVED** — HF01 Recovery Freeze Gate respected; 53/53 AGCore + 58/58 macOS + 6/6 Server PASS |

## 3. Actual Package Verification & Platform Status

| Package | SHA-256 | Bytes | Static / Pins | Local Runtime |
|---|---|---|---|---|
| `HDAI-B0.1-win-x64.zip` | `70a986f4d2a44de3410fd346481c0e0c188bb939d67b2acca6c3f306b573dcb4` | 181,736,044 | **PASS** | **BLOCKED (PO_WINDOWS_UAT_REQUIRED)** |
| `HDAI-B0.1-macos-arm64.zip` | `683ed5ba53398bc29384f570da6a135a6a7d4f78e2b6aa8ba6c4b9995fa173a9` | 188,990,405 | **PASS** | **58/58 PASS** |
| `HDAI-B0.1-linux-x64.zip` | `2d20703de53ab61ecfe86eaf988e91d64361defa532a200e681957aa7c0d762f` | 223,147,243 | **PASS** | **BLOCKED (No Linux x64 host)** |
| `HDAI-B0.1-linux-arm64.zip` | `6fcbe92484d7047820a630711f95a15045d880ebd4583659180b909dd22712f1` | 211,946,095 | **PASS** | **BLOCKED (No Linux ARM64 host)** |
| `HD2AI-Server-B01-S05-NATIVE-UAT-HF02.tar.gz` | `12deae6d08e9def86e396499d6ce45fe569b07abe4bfc1e38a67af8c2b89748c` | 10,451,796 | **PASS** | **6/6 PASS** |

## 4. Deferred & Environmental Constraints (BUILT vs TESTED)

1. **Windows `HDAI.exe` Rust Rebuild**: Engineering host is macOS ARM64 (`Darwin arm64`) with no Windows cross-compiler and `gh` token lacks `workflow` scope. All Python (`AGCore`, `supervisor.py`), Frontend (`styles.css`, `WorkspaceFolderDialog.tsx`, `hostAdapter.ts`), Policy Migration, Managed Authoring, and Adaptive Activation fixes are **live immediately** in `HDAI-B0.1-win-x64.zip`. The Rust Tauri IPC delta (`hdai_read_staged_file` binary transport + `localhost` capability in `a0a46b49`) is committed on `fix/b01-s05-agentic-uat-hf02` and activates once compiled on a Windows runner; `TauriHostAdapter` remains backward-compatible with the bundled `HDAI.exe` (`crc=0x6f4fa5a6`) in the interim.
2. **Real Provider Performance & Live Intelligence**: `external_provider_calls = 0`. Live delegation quality, workflow reuse gain, learning benefit, and 15% cost reduction target remain **NOT VERIFIED** until PO-authenticated UAT.
3. **Linux x64 / Linux ARM64 Runtime**: Static integrity & pin byte-identity **PASS**; runtime smoke **BLOCKED** (no Linux runner available under Lean resource rules).

## 5. Final Engineering Closure Statement

Antigravity has completed `WO-B01-S05-UAT-HF02 — REV.01 FINAL` engineering implementation, targeted regression verification, and single-candidate assembly (`b01-s05-native-uat-hf02-qa1`). All prior S04/S05 releases are preserved untouched. Handing off to **Muse** for diff-focused Independent QA and to **Human PO** for on-premise Windows UAT.
