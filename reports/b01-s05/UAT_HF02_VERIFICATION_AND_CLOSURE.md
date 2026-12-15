# D-03 — UAT HF02 Verification & Engineering Closure (Rev.03 — CLOSE-02 + FIX-06)

- **Work Order**: `WO-B01-S05-UAT-HF02-CLOSE-02 — REV.01 FINAL` + `FIX-06`
- **Candidate**: `b01-s05-native-uat-hf02-qa3`
- **Assembly SHA**: `b75508d204fe3e5a74e52330b1632c3cfcaac773`
- **Disposition**: **WINDOWS BINARY BUILT / PACKAGE VERIFIED / WINDOWS GUI & LIVE PROVIDER PO UAT REQUIRED**
- **Independent QA**: **PENDING (Muse Diff-Focused Audit)**
- **Main Merge / Production Deployment**: **HOLD (Human PO Decision)**

## 1. Windows Native Build & Binary Provenance (FIX-01)

- **Workflow**: `s04-native-windows.yml` (unmodified, Run `49527088149` on `windows-latest`)
- **Source SHA**: `77fbf82414fded205e73b2f5fb25df0d539fcd8e` (`AGPilot0017 @ fix/b01-s05-agentic-uat-hf02`)
- **Compiled Binary**: `HDAI.exe` (`8,398,848` bytes, SHA-256 `9a9ed274c5b6083ad669e90ac31643f28f7c50d37a13ef5c50375dc68888a693`)
- **CI Tests on Windows**: Rust **9/9 PASS** + Python Bootstrap Contract & UCT (incl. `UCT07` ACL drift guard) **19/19 PASS**
- **Embedded Markers Verified Inside Packaged `HDAI-B0.1-win-x64.zip`**: `allow-hdai-pick-folder`, `allow-hdai-pick-files`, `allow-hdai-read-staged-file-chunk`, `hdai_pick_folder`, `hdai_pick_files`, `hdai_read_staged_file_chunk`, `hdai_release_staged_file`, `http://localhost:*`, `http://127.0.0.1:*`.
- **Honest Boundary**: Engineering host is macOS ARM64 with no live Windows WebView2 GUI; therefore FIX-01 is **`WINDOWS BINARY BUILT` / `PACKAGE VERIFIED` / `IPC RUNTIME NOT VERIFIED` / `PO VERIFICATION REQUIRED`** (NOT declared live-GUI closed until PO runs `HDAI.exe` on Windows).

## 2. Actual Product Acceptance Gate Matrix (G01 ~ G14)

| Gate | Scenario | Evidence Level | Result |
|---|---|---|---|
| **G01** | Native Folder 연결 (`hdai_pick_folder` ACL) | `WINDOWS BINARY BUILT` + `PACKAGE VERIFIED` (`allow-hdai-pick-folder` in EXE) | `PO VERIFICATION REQUIRED` (Windows GUI) |
| **G02** | Native File Attachment (1 MiB chunked, zero Base64) | `WINDOWS BINARY BUILT` (Rust 9/9 PASS) + `PACKAGE VERIFIED` | `PO VERIFICATION REQUIRED` (Windows GUI) |
| **G03** | Workspace Write + Approval Card | `SOURCE / UNIT TEST` (AGCore 60/60) + `PACKAGE VERIFIED` (Frontend Build) | `PASS (Fixture)` / `PO UAT REQUIRED (Live)` |
| **G04** | Non-workspace Session Attachment Read | `ACTUAL PACKAGE TEST` (macOS 58/58) + `SOURCE / UNIT TEST` | `PASS (Fixture/macOS)` / `PO UAT REQUIRED (Windows)` |
| **G05** | Tool Parity (Provider-bound Catalogue Diff) | `SOURCE / UNIT TEST` (`test_close02_workspace_capability_parity...`) | `PASS` |
| **G06** | Constraint Failure Diagnostics & FIX-06 Recovery | `SOURCE / UNIT TEST` (AGCore 60/60: malformed JSON -> `RECOVER_TOOL_ARGS` -> approval -> save; identical repeat -> `retry_loop_prevented`) | `PASS (Fixture)` / `PO UAT REQUIRED (Live)` |
| **G07** | `Hello! -> Yay!` Draft Authoring (Approval + Read-back) | `SOURCE / UNIT TEST` (`test_close02_hello_yay_skill_authoring_e2e...`) | `PASS (Fixture)` / `LIVE PROVIDER NOT VERIFIED` |
| **G08** | Skill Separate Activation (Content-Hash Bound) | `SOURCE / UNIT TEST` (stale hash blocked, exact hash activates) | `PASS (Fixture)` / `PO UAT REQUIRED (Live)` |
| **G09** | Skill Reuse After Restart | `SOURCE / UNIT TEST` (fresh `ProjectCustomizations` reload PASS) | `PASS (Fixture)` / `LIVE PROVIDER NOT VERIFIED` |
| **G10** | Approval Refresh / Reconnect Restore | `SOURCE / UNIT TEST` (`GET /runs/{id}.pending_approval`) + Frontend Build | `PASS (API/Build)` / `PO UAT REQUIRED (GUI)` |
| **G11** | Approval Reject / Expire | `SOURCE / UNIT TEST` (0 files written, thread continues) | `PASS (Fixture)` |
| **G12** | Multiple Write Approval | `SOURCE / UNIT TEST` (`test_b01_s04_control.py` 3-write batch) | `PASS (Fixture)` |
| **G13** | Memory / Workflow Managed Save | `SOURCE / UNIT TEST` (AGCore 60/60, `approval_required=True`, `context_inputs`) | `PASS (Fixture)` |
| **G14** | HF01 Preservation | `ACTUAL RUNTIME TESTED` (macOS 58/58, Server 6/6, AGCore 60/60) | `PASS` |

## 3. Package Manifest & Raw Evidence

| Package | SHA-256 | Bytes | Status |
|---|---|---|---|
| `HDAI-B0.1-win-x64.zip` | `a38753e8964d06f071332ba77cc34ca5a63074d7ce02a99b45a14e122633a18e` | 181,787,263 | `WINDOWS BINARY BUILT` / `PACKAGE VERIFIED` / `PO VERIFICATION REQUIRED` |
| `HDAI-B0.1-macos-arm64.zip` | `3c1a191119132212a612a4f3f710897c597179e7aabb4513005cd0057426c25f` | 188,999,071 | `PACKAGE VERIFIED` / `ACTUAL RUNTIME TESTED` (58/58 PASS, `11ce5d56...`) |
| `HDAI-B0.1-linux-x64.zip` | `2ded0e8e3cbffa33c08288967ce0db0f49e12cf3646a3af1b326a419ffe05767` | 223,155,909 | `PACKAGE VERIFIED` / `BLOCKED` |
| `HDAI-B0.1-linux-arm64.zip` | `0d9e714b0b35c17b64ee3c70a6ed9ae338d6690e4bd4048f6863aa28e4c4f74f` | 211,954,761 | `PACKAGE VERIFIED` / `BLOCKED` |
| `HD2AI-Server-B01-S05-NATIVE-UAT-HF02.tar.gz` | `40d5a8e6eabd8b022d701000d1134d09b6d0cfb910c0a8e7a68550e89c68238f` | 10,459,412 | `PACKAGE VERIFIED` / `ACTUAL RUNTIME TESTED` (6/6 PASS, `6eb545ea...`) |

- **AGCore JUnit XML**: `cdacf9b019bbdc90402d777235e8bab0f23acb8ffe5b987170c7fd0d8e041730` (**60/60 PASS**, 0 failures)
- **SSoT/Release/Archive `component-pins.json`**: `8dcb46a4c2deaa525fa57d7d83b3b7ad8ff0a099aa11c81155cc742a4907e02b` (byte-identical)
- **External Provider Calls**: `0` (`LIVE PROVIDER VERIFIED: NOT VERIFIED`)
