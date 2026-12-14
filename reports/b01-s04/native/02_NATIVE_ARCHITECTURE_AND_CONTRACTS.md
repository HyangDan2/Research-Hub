# WO-B01-S04-NATIVE-01 — Native Architecture, Bootstrap, HostAdapter & Security Contracts

## 1. Native Desktop Architecture (One Engine, Multiple Hosts)

```text
HDAI.exe / HDAI (Tauri v2 Native Host — AGPilot0017/src-tauri)
  ├─ WebView2 Main Window ───────────► http://127.0.0.1:<ui_port>/ (HDAI Desktop Shell)
  ├─ WebView2 Model Settings Window ─► http://127.0.0.1:<dta_port>/ (DTA Console, no browser)
  ├─ Native IPC (127.0.0.1:* only) ──► rfd dialogs (folder/file/save) via Sole HostAdapter
  └─ Windows Job Object + stdin pipe ─► runtime/python -P -m hdai.cli start --foreground --no-open --watch-stdin --ready-jsonl
        ├─ DTA (CDXPilot0007 + AGPilot0010 Engine)
        ├─ AGTools (AGPilot0006)
        ├─ AGCore (AGPilot0005 — sole Agent Runtime & Readiness Owner)
        └─ Shell (AGPilot0017/hdai/shell.py — static Frontend + plain /api/v1/* proxy)
```

No Agent Runtime, Planner, Tool Registry, or Model Readiness logic exists in the Tauri Host.

---

## 2. Runtime Bootstrap Contract (`RUNTIME_BOOTSTRAP_CONTRACT.md` · Schema v1.0)

Machine-readable source of truth: `AGPilot0017/bootstrap-contract.json` + validator `AGPilot0017/hdai/bootstrap_contract.py`.

| Contract Element | Specification |
|---|---|
| Contract Version | `1.0` (major version mismatch fails closed at both CLI `check-contract` and Tauri Host ready parser) |
| Required Components | `agcore`, `agtools`, `dta`, `frontend`, `inference_engine` (strict 40-char SHA pins) |
| Native Bootstrap Invocation | `python -P -m hdai.cli --state-dir <dir> start --foreground --no-open --watch-stdin --ready-jsonl` |
| Ready Signal | Single-line JSON `{"event":"hdai_ready","contract_version":"1.0","urls":{"ui":...,"dta":...},...}` |
| Network Binding | `127.0.0.1` loopback only, dynamic ports, `NO_PROXY=127.0.0.1,localhost,::1` on loopback IPC |
| Health vs Readiness | Health: `/health`, `/api/v1/health`, `/api/v1/tools/manifest`. Readiness: **AGCore `GET /api/v1/agent/status` only** (DTA `/ready` + `/limits`, `host_owns_model_readiness: false`). |
| Graceful Shutdown (G12) | Parent closes stdin pipe -> `hdai.cli --watch-stdin` invokes `sup.stop_owned()` -> clean exit within 8 s |
| Forced Termination (G13) | Windows Job Object (`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`) terminates all managed children on host crash/kill |

---

## 3. Frontend HostAdapter Contract (`FRONTEND_HOST_ADAPTER_CONTRACT.md` · GR-03)

Single boundary module: `AGPilot0011/hd2ai-beta/src/host/hostAdapter.ts`.

- **Implementations**: `WebHostAdapter` (default on HD2AI Web / browsers) and `TauriHostAdapter` (activated only when `window.__TAURI__.core.invoke` is present).
- **Capabilities**: `pickFiles`, `pickFolder`, `saveFile`, `openModelSettings`, `getRuntimeInfo`.
- **Automated Boundary Guard**: `AGPilot0011/hd2ai-beta/tests/host-adapter.test.mjs` scans all `src/**/*.{ts,tsx,js,mjs}` and **fails CI** if any file outside `src/host/hostAdapter.ts` references `__TAURI__`, `@tauri-apps`, or `isTauri`.

---

## 4. Native Workspace Security Contract (WP-04 · GR-06)

- `hdai_pick_folder` returns an absolute path string **only**. Workspace registration, path normalization, traversal/symlink checks, and tenant/user/session scope enforcement remain exclusively in AGCore's Workspace API.
- `hdai_pick_files` enforces a 50 MiB per-file ceiling and feeds standard `File` objects into the existing AGCore/AGTools session attachment pipeline.
- `src-tauri/capabilities/default.json` restricts Tauri IPC to `http://127.0.0.1:*` and local boot assets only.
- Native IPC provides **zero** file-write tool for the Agent and **zero** bypass of Approval, Sandbox, or EvidenceTracker.
- User data in existing `--state-dir` / `app_data_dir` is preserved unchanged; no destructive migration is performed.
