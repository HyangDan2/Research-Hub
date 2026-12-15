# D-01 — UAT HF02 Baseline & Root Cause Analysis (Rev.02 — CLOSE-01)

- **Work Order**: `WO-B01-S05-UAT-HF02 — REV.01 FINAL` + `WO-B01-S05-UAT-HF02-CLOSE-01`
- **Previous Candidates**: `b01-s05-native-uat-hf01-qa1` (PO UAT: 11/18 PASS, 7/18 NG), `b01-s05-native-uat-hf02-qa1` (HOLD: prior `HDAI.exe` reused)
- **Final Candidate**: `b01-s05-native-uat-hf02-qa2`
- **Working Branch**: `fix/b01-s05-agentic-uat-hf02`

## 1. Exact Component Pins & Base Lineage

| Repository / Component | HF01 Base SHA | Authority | HF02-QA2 Target SHA |
|---|---|---|---|
| `AGPilot0005` (AGCore) | `e1edf173ec5a2589ca233644f06e5bf1c5f29137` | MODIFY | `2c31ef460f9451be7857f5cef1edd9c98f88b9f1` |
| `AGPilot0011` (Frontend) | `9a87b1b21839e9866de44cad53f85c0971a37307` | MODIFY | `5f4baf5ff20363b1beb62c50b48697bdff139892` |
| `AGPilot0017` (Desktop) | `4383f6c6df28fe31575d1d6dc45473879dc61c1a` | MODIFY | `00cb0825f0644e283e5793dea9723b0920858b83` |
| `AGPilot0006` (AGTools) | `33561cd897ad87b6172cea2a35cbdd754cc6103c` | UNCHANGED PIN | `33561cd897ad87b6172cea2a35cbdd754cc6103c` |
| `CDXPilot0007` (DTA) | `ed8dfdc880b9818fadd744ee0b49c5afca055a3d` | UNCHANGED PIN | `ed8dfdc880b9818fadd744ee0b49c5afca055a3d` |
| `AGPilot0010` (Gateway) | `31b9de901a7ddb31392923a7e2dec0eef1c8f046` | FREEZE | `31b9de901a7ddb31392923a7e2dec0eef1c8f046` |
| `AGPilot0010` (Inference Engine) | `70eb0c3cfa58f9022e55cc5fd7899b159d7d94a7` | NO-TOUCH | `70eb0c3cfa58f9022e55cc5fd7899b159d7d94a7` |
| `MCPilot0001` | `580b088289cb643c2c27407f3e4f58dd3593afc6` | NO-TOUCH | `580b088289cb643c2c27407f3e4f58dd3593afc6` |

## 2. Finding Register, Root Causes & Strict Evidence Tier

Evidence tiers follow `WO-B01-S05-UAT-HF02-CLOSE-01 §3`: `SOURCE FIXED` -> `BINARY BUILT` -> `PACKAGE VERIFIED` -> `RUNTIME TESTED` -> `PO UAT REQUIRED`.

| ID | WP / Fix | Severity | Root Cause | Evidence Status |
|---|---|---|---|---|
| HF02-F01 | WP-0 / FIX-01 | P1 | `capabilities/default.json` lacked `http://localhost:*`; `hdai_pick_folder` returned `Option<String>`; `WorkspaceFolderDialog.tsx` swallowed IPC errors; `hf02-qa1` had reused prior `HDAI.exe`. | `SOURCE FIXED`, `BINARY BUILT` (Run `49514703999`), `PACKAGE VERIFIED` (`HDAI.exe` sha256 `b2e8b4f3...`), `PO UAT REQUIRED` (Windows GUI) |
| HF02-F02 | WP-0 / FIX-02, FIX-03 | P1 | Legacy Base64 JSON IPC & `hf02-qa1` single-shot full-file response with sequential handle IDs and no session/file-swap binding. | `SOURCE FIXED`, `BINARY BUILT` (Rust 9/9 PASS on `windows-latest`), `PACKAGE VERIFIED`, `PO UAT REQUIRED` (Windows GUI) |
| HF02-F03 | WP-0 / FIX-04 | P1 | Synchronous `os.lstat` / `Path.resolve()` on UNC shares could block event loop or queue unbounded probes. | `SOURCE FIXED`, `PACKAGE VERIFIED`, `RUNTIME TESTED` (AGCore pytest 56/56 + macOS 58/58 + Server 6/6), `PO UAT REQUIRED` (Windows UNC) |
| HF02-F04 | WP-1 | P1 | `.agcore/**` raw write protection lacked Managed Authoring Tools and structured guidance. | `SOURCE FIXED`, `PACKAGE VERIFIED`, `RUNTIME TESTED` (AGCore 56/56 + macOS 58/58), `PO UAT REQUIRED` |
| HF02-F05 | WP-2 | P1 | S05 Adaptive defaulted to off; `admin-full` lacked `system.delegate` & versioned 1-time migration. | `SOURCE FIXED`, `PACKAGE VERIFIED`, `RUNTIME TESTED` (AGCore 56/56 + macOS 58/58 + Server 6/6), `PO UAT REQUIRED` |
| HF02-F06 | WP-2 | P1 | `app/runtime/graph.py` leaked token reservation when `raw.usage is None`. | `SOURCE FIXED`, `PACKAGE VERIFIED`, `RUNTIME TESTED` (AGCore 56/56) |
| HF02-F07 | WP-4 | P2 | `.modal-dialog` / `.sw-manager-modal` lacked explicit opaque Light/Dark theme surface. | `SOURCE FIXED`, `PACKAGE VERIFIED` (Frontend Vite Desktop/Server build), `PO UAT REQUIRED` (visual check) |
| HF02-F08 | WP-4 | P2 | **Preservation vs Remediation distinction**: Skill/Workflow input persistence and long-running task recovery showed no new deterministic defect in HF01 frozen code; HF01 Recovery Freeze Gate preserved (except `graph.py` usage-refund fix in HF02-F06). Live Windows reproduction remains pending if observed in PO UAT. | `PRESERVED (HF01 Freeze)` / `PO UAT REQUIRED` |
