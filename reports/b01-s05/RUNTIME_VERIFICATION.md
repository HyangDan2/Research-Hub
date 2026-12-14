# WO-B01-S05-ENG-CLOSE-01 · Runtime Verification Report (WP-02)

- Candidate: **`b01-s05-adaptive-rev01-qa2`** (`AGPilot0017@1e6e1999e7f4d07f32ea5bc4d024d3b350674e67`, `AGPilot0005@744f18aded569061a12fb8fb986eefe3799dad89`)
- Verification Host: macOS ARM64 (`Darwin 27.2.0 RELEASE_ARM64_T8152 arm64`)
- External Provider Calls: **0**

---

## 1. Platform Verification Matrix

| Platform | Archive & Pin Integrity | Runtime Smoke Status | Result / Evidence | Blocking / Notes |
| --- | --- | --- | --- | --- |
| **macOS ARM64** | **PASS** (ZIP CRC + SHA-256) | **PASS** | **58/58 PASS** on packaged `HDAI-B0.1-macos-arm64.zip` (`qa2`). Evidence SHA-256: `f5995dee79cd8794a3f8b2c8ea10b9184f557b629f519aa1f2df6c7bd4bd28d8`. | Executed live with packaged CPython 3.12.16 (`smoke_b01.py`); 0 non-loopback connections; user state dir untouched. |
| **Linux Server (Local)** | **PASS** (tar.gz + SHA-256) | **PASS** | **6/6 PASS** on packaged `HD2AI-Server-B01-S05-ADAPTIVE-REV01.tar.gz` (`qa2`). Evidence SHA-256: `6eb545eabb4cf19a77593106a717d2613b68d8cf24eb881e504efaf197c9fff7`. | Executed live (`gateway_health`, `agtools_dashboard`, `agcore_health`, fail-closed unauthorized manifest & run refusal, clean shutdown; `provider_requests: 0`). |
| **Windows x64** | **PASS** (ZIP CRC + SHA-256) | **BLOCKED** | Not executed on Windows host. | No local Windows x64 VM/host; existing `s04-hf01-smoke.yml` / `s04-hf02-smoke.yml` workflows in `AGPilot0017` trigger only on `feat/b01-s04-core` (no `workflow_dispatch`); active GitHub token scopes (`gist, read:org, repo`) lack `workflow` scope to push `.github/workflows/s05-smoke.yml`. |
| **Linux x64** | **PASS** (ZIP CRC + SHA-256) | **BLOCKED** | Not executed on Linux x64 host. | No local Linux x64 container/VM runtime (`docker`/`podman`/`lima`/`colima`/`qemu` not installed); same GitHub Actions `workflow` scope restriction as Windows x64. |
| **Linux ARM64** | **PASS** (ZIP CRC + SHA-256) | **BLOCKED** | Not executed on Linux ARM64 host. | No local Linux ARM64 host/container runtime or accessible Pi 5 / Debian 12 aarch64 runner in this workspace. |

---

## 2. QA2 Package Digests (`b01-s05-adaptive-rev01-qa2`)

| Asset | Bytes | SHA-256 | CRC / Tar Check |
| --- | ---: | --- | --- |
| `HDAI-B0.1-macos-arm64.zip` | 189,733,526 | `77a87fa1341e8ea683b7410de590d8dac1c9ebcedbe1d565c978fbbb70e61db0` | PASS |
| `HDAI-B0.1-win-x64.zip` | 179,935,064 | `cd1b5e3436c6cb32eb4f0a65bddc1e8ab1a49ed9e9a3284e4cf31ed42dc18c5c` | PASS |
| `HDAI-B0.1-linux-x64.zip` | 223,889,829 | `8855c65509514ef5c19540282b139d2ba6d2595c08815f2bbc45c393fe28e75b` | PASS |
| `HDAI-B0.1-linux-arm64.zip` | 212,689,247 | `38b1292462fb13cf71c34df9b9de364befdcea3f8eb88313d7ff8875ccdd3e87` | PASS |
| `HD2AI-Server-B01-S05-ADAPTIVE-REV01.tar.gz` | 10,409,528 | `0ff820ad9e9ca739cbb2004bff593eff9e48b1e872accf98db57838c38747ea6` | PASS |
| `component-pins.json` | 2,566 | `fc1fac77c1ff6de20747c42996eb3cc0baf493312f4531b26bb1a43c79fcd289` | PASS |

---

## 3. Unblock Procedure for Blocked Platforms (CI / QA)

To run Windows x64, Linux x64, and Linux ARM64 smoke on `b01-s05-adaptive-rev01-qa2`:
1. Using a maintainer token with `workflow` scope, add a `workflow_dispatch`-enabled S05 smoke workflow on `feat/b01-s05-adaptive` (matrix: `windows-2022` / `ubuntu-24.04` / `ubuntu-24.04-arm`) referencing `b01-s05-adaptive-rev01-qa2`, **or**
2. Download the verified ZIPs from `b01-s05-adaptive-rev01-qa2` on target hosts and run `<package>/<runtime_python> scripts/smoke_b01.py --app <package>/app --out desktop-smoke.json`.
