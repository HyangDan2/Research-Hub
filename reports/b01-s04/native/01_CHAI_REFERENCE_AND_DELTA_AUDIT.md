# WO-B01-S04-NATIVE-01 — CHAI Reference & Delta Audit (WP-00)

- **Reference Repository**: `HyangDan2/QBPilot0001` (`beta` @ `3c588f1f252bb3f30719c105514718efd497e5fb`)
- **Phase 0 Corporate Device Feasibility**: **PO ACCEPTED** (inherited from CHAI physical-device validation; final HDAI air-gapped UAT remains mandatory in G24)
- **Primary Target**: `HyangDan2/AGPilot0017` (`feat/b01-s04-native`), Composition Root for HDAI Native Desktop

## CHAI vs HDAI Delta Classification

| Area | CHAI Reference (`QBPilot0001`) | HDAI Native (`AGPilot0017`) | Disposition |
|---|---|---|---|
| Tauri v2 shell (`tauri = "2"`, `withGlobalTauri: true`, `rfd = "0.15"`) | `apps/desktop/src-tauri/` | `src-tauri/` | **REUSE** |
| IPC origin allowlist (`capabilities/default.json` -> `http://127.0.0.1:*` only) | `capabilities/default.json` | `src-tauri/capabilities/default.json` | **REUSE** |
| Native file / folder / save dialogs (`rfd`, zero Frontend npm deps) | `chai_pick_folder`, `chai_pick_attachment`, `chai_save_attachment` | `hdai_pick_folder`, `hdai_pick_files`, `hdai_save_file`, `hdai_open_data_dir` | **ADAPT** |
| Graceful shutdown via stdin EOF + `CREATE_NO_WINDOW` | `stdin` drop -> `watch_parent_pipe` | `stdin` drop -> `hdai.cli --watch-stdin` -> `sup.stop_owned()` | **ADAPT** |
| Backend packaging (PyInstaller single binary vs bundled CPython 3.12 + 4 pinned components) | PyInstaller `chai-host.exe` | Existing bundled CPython 3.12 + `AGCore`/`AGTools`/`DTA`/`Engine` (preserves GR-01 & GR-05) | **ADAPT** |
| Forced-kill orphan prevention on Windows | `child.kill()` only | Windows Job Object (`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`) via `windows-sys` | **FIX / NEW** |
| Native Model Settings window (no external browser) | Not present (CHAI has in-app settings) | Secondary Tauri `WebviewWindow` (`hdai_open_model_settings` -> DTA loopback URL) | **NEW** |
| Sole Frontend HostAdapter + static boundary guard | Distributed checks | `AGPilot0011/hd2ai-beta/src/host/hostAdapter.ts` + `tests/host-adapter.test.mjs` | **NEW** |
| Machine-readable Runtime Bootstrap Contract & Upstream Compatibility Gate | Implicit | `bootstrap-contract.json`, `hdai/bootstrap_contract.py`, `tests/test_upstream_compatibility.py` | **NEW** |
| CHAI Agent Engine / Framework / Runtime | `QBPilot0001` host engine | Strictly excluded (GR-01: HDAI keeps AGCore/AGTools/DTA/Engine) | **EXCLUDED** |
| Offline Fixed-Version WebView2 bundle / MSI / NSIS installers | NSIS + MSI (`downloadBootstrapper`) | Portable `HDAI.exe` + system WebView2; Fixed-Version WebView2 offline drop documented for air-gapped PCs without WebView2 | **DEFER** |
