# WO-B01-INT04 — Windows Desktop Assembly (HDAI Desktop B0.1)

Date: 2026-12-09 · Engineer: Claude · Gate: **Checkpoint 1 HOLD (unchanged)** · S01 Closure / S02: not started.

## 0. Verdict

The Windows x64 UAT candidate package is assembled from the frozen B0.1 S01 component pins.
No component repository was changed.

**Real Windows execution is NOT VERIFIED.** No Windows host was reachable from this session.
pwsh was not installed, there was no VM, and the SSH hosts are the Pi and Linux machines.
macOS and Linux results below are reported as macOS results, not as Windows PASS.
The PO's first Windows run of `setup-runtime.ps1` and `tools\smoke_b01.py` is the Windows verification.

## 1. Deliverables

| Item | Value |
|---|---|
| Desktop repo / branch | HyangDan2/AGPilot0017 `feat/b01-s01-windows` (base `feat/b01-s01` @84203d5) |
| Desktop SHA | `e0808b74077bc93d072de2c603b9a0442b7b4b9a` (ab47c35 WIN-03, d5bc0b2 WIN-02 lock+shim, e0808b7 assembly/launcher/smoke) |
| Draft PR | https://github.com/HyangDan2/AGPilot0017/pull/2 (base `feat/b01-s01`; no main merge) |
| Candidate dir | `AGPilot0017/dist/candidate/windows/HDAI-B0.1-win-x64/` |
| Candidate ZIP | `dist/candidate/windows/HDAI-B0.1-win-x64.zip` (129 MB), sha256 `b148a15e27a1ddd3e4f6f8a12f3652a3123cf7c200d1f67595cff802cf7fbc0b` |
| Existing candidates | `dist/HDAI.app` and `dist/candidate/HDAI.app` (INT02 macOS) untouched |

Component pins (SSoT `scripts/assemble_b01.sh`, parsed rather than copied):

| Component | SHA | tree_sha256 == macOS INT02 candidate |
|---|---|---|
| AGCore AGPilot0005 | a362612d56f0bdb3bf3351e5e1ccaf0800a9221c | yes |
| AGTools AGPilot0006 | a3fa49a599d915537d034466668e16b3a4ea2f0f | yes |
| DTA CDXPilot0007 | d3838bbf884bda04e66be828f042a0d3f20430b6 | yes |
| Engine AGPilot0010 | 5806381939592b0ec5d2ae85fb20d381d8b4dd26 | (wheel, same SHA) |
| Frontend AGPilot0011 | 705e8aa66d4d5052dfac041b6ba0dbb50c19b6a6 | dist tree **bit-identical** (same lock, same 4 VITE flags) |

## 2. WIN-01 Windows Compatibility Audit

### 2.1 Desktop Shell / Supervisor (AGPilot0017) — fixed in this WO

| ID | Finding | Severity | Resolution |
|---|---|---|---|
| W-DS-01 | `status_from_state` probes liveness with `os.kill(pid, 0)`. On Windows this is `TerminateProcess(pid, 0)`, so `hdai status` would kill every service. `hdai start` calls status first. | **Blocker** | psutil liveness with PID + create_time identity. Windows never calls `os.kill` for probing. |
| W-DS-02 | `_terminate_pid` uses `signal.SIGKILL`, which does not exist on Windows (AttributeError). | **Blocker** | OS branch: POSIX keeps SIGTERM then SIGKILL. Windows uses TerminateProcess through psutil. |
| W-DS-03 | The Windows venv `python.exe` is a launcher whose real interpreter is a child process. A single-PID stop leaves orphans. | **Blocker** | Descendants are collected before stopping. The whole tree is stopped and waited for. |
| W-DS-04 | PIDs in services.json can be reused (crash or reboot), so stop could hit a user's process. | High | `processes{pid, create_time}` is recorded. Mismatch means the process is never signalled. Windows refuses bare PIDs. |
| W-DS-05 | State dir falls back to `~/.local/share/hdai` on Windows. | Medium | `%LOCALAPPDATA%\HDAI` |
| W-DS-06 | Children share the launcher console, so closing it or pressing Ctrl+C would kill the services. | Medium | `CREATE_NEW_PROCESS_GROUP \| CREATE_NO_WINDOW` (Windows only) |
| W-DS-07 | cp949 locale encoding on Korean Windows for redirected stdio and locale I/O. | Medium | `PYTHONUTF8=1` for children (Windows only). Static count of default-encoding I/O sites in runtime code: AGCore 0, AGTools 0, DTA 0 (7 in dev scripts only). |
| W-DS-08 | Port pick uses connect() only. Windows excluded port ranges and listeners without SO_REUSEADDR still fail bind, so uvicorn would exit. | Low | Windows also bind-checks. |
| W-DS-09 | A partly-alive previous run is overwritten by a new start, leaving orphans. | Low | CLI start stops verified remnants first. |
| W-DS-10 | Parent keeps log handles open; own children are not reaped in `--foreground`. | Low | Close after spawn; `wait()` in stop_owned. |

macOS behaviour preserved: SIGTERM then SIGKILL, legacy bare-PID services.json still stoppable, same ports and env.
One visible change: `stop` lists only PIDs it actually stopped (not dead or foreign ones).

### 2.2 Dependencies (WIN-02)

- The Desktop lock does not install on Windows: `uvloop==0.23.0` has no Windows distribution.
  All 71 other pins have win_amd64/cp312 (or pure) wheels.
- Windows Requires-Dist marker evaluation: the only extra Windows requirement is `colorama>=0.4` (from pytest).
- `runtime/python-runtime.windows.lock` = Desktop lock − uvloop + colorama==0.4.6. Every other pin is identical.
  This set equals DTA's **measured** Windows lock (`CDXPilot0007@d3838bb requirements-desktop-windows.lock`),
  which independently confirms it. AGCore/AGTools locks were not merged (unchanged policy).
- uvicorn falls back to the asyncio loop without uvloop. No code change is needed.

### 2.3 Frozen components — findings (not modified; PO approval required)

| ID | Component | Finding | Risk | Action |
|---|---|---|---|---|
| **W-AG-01** | AGCore `app/workspace/storage.py:140,204`, `folder.py:298` | Workspace blobs and folder writes use `os.open()` + `os.fdopen(fd,"wb"/"rb")` **without `O_BINARY`**. The MSVC CRT opens such descriptors in text mode: LF becomes CRLF on write, CRLF becomes LF on read, and reads stop at 0x1A. Stored bytes would then differ from the recorded content_hash, and binary files (docx/xlsx/pdf/png) would corrupt. Python `open()` is unaffected. | **High (suspected Windows blocker for AC-06)**, static analysis only | Mitigated in the Desktop runtime by `hdai_wincompat` (.pth, runtime-only): `os.open` gets `O_BINARY` unless `O_TEXT` is requested. Disable with `HDAI_WINCOMPAT_OS_OPEN_BINARY=0`. The smoke records raw CRT behaviour with the shim off (diagnostic) and byte-exactness with it on. Minimal proper fix (3 lines, AGCore): `evidence/b01-int04/W-AG-01_agcore_proposal.diff`, **not applied**. |
| W-AG-02 | AGCore `workspace/rootfs.py _is_inside` | Textual, case-sensitive prefix comparison. On Windows, a path typed with different case (`c:\users` vs `C:\Users`) is rejected as `path_outside_allowed_root`. The UI passes server-provided paths, so normal use is unaffected. | Low (usability) | Backlog |
| W-AG-03 | AGCore workspace symlink checks | `stat.S_ISLNK` does not detect NTFS junctions. The root-escape guard is weaker on Windows. | Low/Medium (security hardening) | Backlog (S02+) |
| W-AG-04 | AGCore `workflow/transport.py`, `isolation.py` | MCP child limits (`preexec_fn` rlimits, own process group, `killpg`) are POSIX-only and correctly guarded. On Windows the MCP children run without those limits. HDAI stop still ends them (tree stop). | Info | Record only |
| W-AG-05 | AGCore storage `_fsync_dir` | Directory fsync is impossible on Windows. The error is caught and ignored. | Info | none |
| W-AT-01 | AGTools `knowledge/store.py` | fcntl has a msvcrt fallback, so it is Windows-aware. | none | none |
| W-DT-01 | DTA | Already Windows-first (`CREATE_NO_WINDOW`, measured Windows lock). Runtime path clean. | none | none |

Not found in runtime code: `fork`, `pwd`/`grp`/`termios`, unguarded `resource`/`fcntl`, hard POSIX paths in effect.
`/var/lib/hd2lab-agcore` defaults are overridden by `AGCORE_STATE_DIR`. Repos contain 0 symlinks.
The longest path under the package root is about 128 characters, so a short root such as `C:\HDAI` is recommended (MAX_PATH 260).

### 2.4 Windows-only behavioural differences (documented, accepted)

- Stop on Windows is TerminateProcess of the verified HDAI tree. Windows has no graceful signal to another console's process.
  AGCore lifespan shutdown hooks do not run. SQLite stores and fsynced atomic writes are crash-safe.
- The runtime is not portable between PCs (venv bound to its base CPython). It is created on the target PC from the offline wheelhouse.

## 3. WIN-02/04/07 Assembly, Launcher, Package

Assembly (any host):

```bash
python3.12 scripts/assemble_b01_windows.py            # macOS / Linux / Windows
```
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\assemble_b01.ps1 -SetupRuntime   # Windows PC (git, node, npm, Py3.12 x64)
```

- git archive with `core.autocrlf=false core.eol=lf`, so the export is byte-identical on Windows.
- npm ci + vite build (same 4 VITE flags).
- `pip download --only-binary=:all: --platform win_amd64 --python-version 3.12 --abi cp312 --no-deps`,
  plus `pip wheel --no-deps` of the pinned engine and DTA archives. 74 wheels, `wheelhouse/SHA256SUMS`.
- No editable install and no shared venv. `.cmd`/`.ps1` are enforced ASCII and written with CRLF.
  Windows PowerShell 5.1 reads BOM-less scripts in the ANSI code page, so ASCII avoids parse errors.

Package layout `HDAI-B0.1-win-x64/`:
`HDAI.cmd` (start|status|stop|open|models|logs over the existing `hdai.cli` contract), `HDAI-Start/Stop/Status/Models/Logs.cmd`,
`setup-runtime.ps1`, `README-WINDOWS.md`, `app/` (hdai, components, frontend, release-manifest, assembly-provenance.json),
`wheelhouse/`, `runtime-lock/`, `compat/` (W-AG-01 shim), `tools/` (smoke_b01.py, hdai_logs.py).

`setup-runtime.ps1` does the following:
- Finds CPython 3.12 x64 (py launcher, PATH, or `-Python`).
- Verifies every wheel hash and refuses extra wheels.
- Creates a fresh `runtime\` venv and installs with `--no-index --no-deps --only-binary=:all:`.
- Runs `pip check`, the editable guard and key-module imports.
- Installs the shim and checks it is ACTIVE, then writes `runtime-provenance.json`.
- Refuses to replace the runtime while HDAI is running. Modifies nothing outside the package folder and needs no network.

## 4. WIN-05/06 Smoke and verification

`scripts/smoke_b01.py` (shipped as `tools/smoke_b01.py`) extends HF02 QA-09.
- Runs the real `hdai.cli` start/status/stop on ports 18767/18780-18782 with a temporary state dir whose path contains Korean and spaces.
- Covers health ×4, frontend + desktop profile, DTA console page, Workspace CRUD, identity/revision, rename and overwrite.
- Checks storage byte-exactness with LF/CRLF/CR/0x1A/NUL plus all 256 byte values, on both the managed blob and the folder paths.
- Covers session binding, restart persistence (ports re-bound), refused source-delete, disconnect with originals preserved, process-tree exit, port release, orphan scan, no non-loopback connections, and an unchanged user state dir.

| Run | Host | Result | Evidence |
|---|---|---|---|
| New supervisor over the pinned INT02 macOS candidate components + bundle venv | macOS arm64 | **50/50 PASS** | `evidence/b01-int04/smoke_macos_new_supervisor_int02_candidate.json` |
| Windows package `app/` tree (components+frontend+hdai) with macOS bundle runtime | macOS arm64 | **50/50 PASS** | `smoke_macos_windows_package_app_tree.json` |
| Supervisor lifecycle + shim logic tests (POSIX and forced-Windows logic) | macOS | **10/10 PASS** | `unit_tests_supervisor_shim.txt` |
| Offline install dry-run of the wheelhouse for win_amd64/cp312 | macOS (target emulation) | 74/74 resolve | `windows_offline_dryrun.json` |
| Windows marker completeness | static | 0 missing | `windows_marker_check.py` |
| Windows real runtime: setup-runtime.ps1, start/stop, smoke | Windows x64 | **NOT VERIFIED** | PO PC |

- Real model inference, provider calls, model checks and capability probes: **0**.
  The DTA registry was empty, and no non-loopback connection came from any service process.
- The user's running HDAI instance (ports 8767/8780-8782, PIDs 56447/56449/56452/56463) was untouched before and after every run.
- AGCore full regression was not re-run: no AGCore change; the WO forbids repeated full regression.

## 5. Acceptance Criteria

| AC | Status |
|---|---|
| AC-01 Windows x64 Assembly | Package assembled (cross-host) **PASS**. Windows-host `assemble_b01.ps1` and runtime creation: **NOT VERIFIED** |
| AC-02 SHA Freeze | **PASS** (component tree hashes and frontend dist identical to the INT02 candidate) |
| AC-03 4 services start | macOS PASS · Windows **NOT VERIFIED** |
| AC-04 Frontend | macOS PASS · Windows **NOT VERIFIED** |
| AC-05 DTA console | macOS PASS · Windows **NOT VERIFIED** |
| AC-06 Windows Local Workspace | macOS PASS · Windows **NOT VERIFIED**. Depends on W-AG-01 shim; the smoke proves or refutes it on the PO PC |
| AC-07 Restart persistence | macOS PASS · Windows **NOT VERIFIED** |
| AC-08 Clean shutdown / orphan 0 | macOS PASS · Windows **NOT VERIFIED** |
| AC-09 macOS behaviour preserved | **PASS** (50/50 + unit tests; POSIX signal path unchanged) |
| AC-10 User data unchanged | **PASS** |
| AC-11 Provider calls 0 | **PASS** |
| AC-12 Assembly provenance | **PASS** (`app/assembly-provenance.json`; `runtime-provenance.json` written on the target PC) |
| AC-13 PO procedure | **PASS** (`README-WINDOWS.md`, §6) |
| AC-14 Commit / Push | **PASS** (AGPilot0017 e0808b7 pushed, draft PR #2; Research-Hub this commit) |

## 6. PO procedure on the Windows PC

Prerequisite: CPython 3.12 x64 from python.org. Node and git are not needed.
Copy `HDAI-B0.1-win-x64.zip` and `.zip.sha256` to the PC.

```powershell
Get-FileHash .\HDAI-B0.1-win-x64.zip -Algorithm SHA256        # expect b148a15e27a1ddd3e4f6f8a12f3652a3123cf7c200d1f67595cff802cf7fbc0b
Expand-Archive .\HDAI-B0.1-win-x64.zip -DestinationPath C:\HDAI
Get-ChildItem -Recurse C:\HDAI\HDAI-B0.1-win-x64 | Unblock-File
powershell -NoProfile -ExecutionPolicy Bypass -File C:\HDAI\HDAI-B0.1-win-x64\setup-runtime.ps1
C:\HDAI\HDAI-B0.1-win-x64\runtime\Scripts\python.exe C:\HDAI\HDAI-B0.1-win-x64\tools\smoke_b01.py
```

Send back the `hdai_smoke_result_*.json` path printed at the end, and `C:\HDAI\HDAI-B0.1-win-x64\runtime-provenance.json`.
Then run UAT with `HDAI-Start.cmd`, set the model in `HDAI-Models.cmd`, and finish with `HDAI-Stop.cmd`.
Logs are opened with `HDAI-Logs.cmd`.

## 7. Open items / Blockers

1. **Windows real execution NOT VERIFIED.** This is a blocker only for claiming Windows PASS; the PO run closes it.
2. **W-AG-01**: AGCore `O_BINARY` fix (proposal diff, 3 lines). It needs PO approval to change frozen AGCore. Until then the shim is the mitigation.
3. W-AG-02, W-AG-03: backlog.
4. Optional: installing PowerShell 7 (Homebrew cask) on the Mac would allow a parse-check of `.ps1`. It was not done (no software install without approval).

STOP. Windows candidate ready. PO UAT next. Checkpoint 1 HOLD; S01 Closure and S02 are the PO's decision.

## 8. Distribution (2026-12-09)

The existing build was reused with no rebuild. ZIP sha256 re-verified before upload.
GitHub pre-release `b01-int04-win-x64-rc1` on AGPilot0017 @ `e0808b7` (private repository, prerelease):
- https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-int04-win-x64-rc1
- `HDAI-B0.1-win-x64.zip`: GitHub asset digest sha256 `b148a15e27a1ddd3e4f6f8a12f3652a3123cf7c200d1f67595cff802cf7fbc0b` (matches the build)
- `HDAI-B0.1-win-x64.zip.sha256`

## 9. WO-B01-INT04-CLEANUP (2026-12-09) — Distribution changed to Local Assembly

PO decision: Windows UAT assembles on the target PC. §8 is superseded.

Removed from HyangDan2/AGPilot0017:
- Assets `HDAI-B0.1-win-x64.zip` and `HDAI-B0.1-win-x64.zip.sha256`. After deletion the asset count was 0, and the download URL returns 404.
- Pre-release `b01-int04-win-x64-rc1`, which was created only for this temporary distribution. `gh release view` now returns "release not found", and the repository has no releases left.

Kept:
- Tag `b01-int04-win-x64-rc1` and branch `feat/b01-s01-windows`. Before the docs commit, both pointed at e0808b7.
- All scripts, launchers, `setup-runtime.ps1`, locks, `README-WINDOWS.md`, provenance and QA evidence.
- The local build output `dist/candidate/windows/` on the assembly Mac (untracked).

Docs:
- AGPilot0017 `a7e8977` (README only; no source change) documents the local assembly procedure.

No rebuild, no QA run, no main merge, no S02.

Local Assembly on the Windows PC needs the following:
- CPython 3.12 x64, git, Node.js + npm.
- The sibling repositories at their pinned commits, with AGPilot0017 on `feat/b01-s01-windows`.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\assemble_b01.ps1 -SetupRuntime -NoZip
dist\candidate\windows\HDAI-B0.1-win-x64\runtime\Scripts\python.exe dist\candidate\windows\HDAI-B0.1-win-x64\tools\smoke_b01.py
```

Windows execution is still **NOT VERIFIED**. `assemble_b01.ps1` has never run on Windows, so the PO's run is its first execution.
Windows assembly also needs network access (npm ci, pip download/wheel).

## 10. WO-B01-INT04-HF01 (2026-12-09) — Windows Frontend Rendering Hotfix

**PO UAT result**:
- Local Assembly and runtime start succeeded on Windows.
- `127.0.0.1:8780` showed a blank page with only the *Model Settings (DTA)* pill.
- Console error 1: `Failed to load module script … MIME type of "text/plain"`.
- Console error 2: `theme-toggle.js:1 Uncaught SyntaxError: Unexpected token '<'`.

**Fix commit**: `AGPilot0017 feat/b01-s01-windows 1f1a47e08904a74c9d3552f00b138fa9cd5a50f7`, pushed (PR #2).

### 10.1 Root cause

1. **MIME type (blank page)**:
   - `hdai/shell.py` served files with a bare `FileResponse`, which takes its Content-Type from `mimetypes.guess_type`.
   - On Windows, `mimetypes` is seeded from the registry (`HKCR\.js` → `Content Type`). That value is often `text/plain`, for example after an editor or tool installation.
   - Chrome enforces strict MIME checking for `<script type="module">`, so it refused the entry `/assets/index-CqfZmfAa.js`, and React never mounted (`#root` stayed empty).
   - The DTA pill still appeared because the shell injects it as plain HTML.
   - On macOS the registry is not involved, so this never showed up.
2. **theme-toggle.js returning HTML**:
   - The pinned Frontend `index.html` (AGPilot0011 `705e8aa`) references `/theme-toggle.css` and `/theme-toggle.js` at the domain root.
   - In the hosted product, Server-HQ nginx serves them (`Server-HQ/shared/theme-toggle.*`).
   - The assembly never contained them, and that is correct, because they are not Frontend assets.
   - The SPA fallback answered every missing path with `index.html`, so the browser parsed HTML as JS and threw `Unexpected token '<'`.
   - As a result `window.hd2labTheme` was absent, and the header theme button (`hd2labTheme?.toggle()`) silently did nothing on Desktop. This also applies to the macOS candidate; earlier HTTP-only smokes could not see it.

### 10.2 Change (Desktop Shell / Assembly scope only; component SHAs unchanged)

| File | Change |
|---|---|
| `hdai/shell.py` | Adds `STATIC_MEDIA_TYPES`: `.js`/`.mjs` → `application/javascript`, `.css` → `text/css`, `.wasm` → `application/wasm`, `.json` → `application/json`. Other suffixes keep the default. Serves `hdai/static/theme-toggle.{js,css}` at `/`. A missing file under `assets/` or `brand/`, or any missing path whose last segment has a suffix, now returns **404**. Extensionless navigation paths still fall back to `index.html` as before. |
| `hdai/static/theme-toggle.{js,css}` + `PROVENANCE.md` | Byte-identical to `Server-HQ@bf2d9e6 shared/` **and** to production `hd2lab.duckdns.org/theme-toggle.*` (sha256 `74e8f1e8…` and `2df581aa…`). |
| `.gitattributes` | Sets `-text` on those two files so a Windows checkout with autocrlf keeps the bytes unchanged. |
| `scripts/browser_smoke_b01.py` | New Playwright browser smoke (FIX-03). The assembler copies it into the package `tools/`. |
| `tests/test_shell_static.py` | 19 cases with a simulated Windows registry. |
| `scripts/assemble_b01_windows.py`, `README.md`, `packaging/windows/README-WINDOWS.md` | Add the tools copy and docs. |

Shell diff: `evidence/b01-int04/hf01/shell_py.diff`. Theme behaviour is kept and now actually works on Desktop. No error handling was removed.

### 10.3 QA (change scope only; macOS host, Windows simulated; no LLM or provider call)

| Check | Result |
|---|---|
| Unit tests `tests/` (supervisor, shim, shell static) | **29/29 PASS** |
| `test_shell_static.py` against the pre-fix shell | 13 of 19 FAIL, which reproduces the bug |
| Browser smoke, **pre-fix** shell with the Windows registry simulated (`winsim_sitecustomize.py` sets `.js/.css` → `text/plain`) | 12/22. Reproduces both PO console errors: an empty `#root` with only the DTA pill visible |
| Browser smoke, **post-fix**, Windows registry simulated | **22/22 PASS** |
| Browser smoke, **post-fix**, native macOS (macOS compatibility) | **22/22 PASS** |

What the browser smoke checks:
- Root mount, chat input visible, Workspace UI visible, DTA button visible.
- JS/CSS status 200 with the correct Content-Type, the module entry loaded as JS, and theme-toggle.js/.css loaded.
- MIME errors = 0 and uncaught exceptions = 0.
- `hd2labTheme.toggle()` flips the theme and restores it.
- No API POST, and no non-loopback request.
- A missing asset returns 404, and an SPA route returns `index.html`.

Each run uses an isolated temporary state dir (Korean path with spaces) and ports 1879x, and stops cleanly. The user's HDAI on 8767/8780-8782 was not touched.

Evidence: `evidence/b01-int04/hf01/` (3 smoke JSONs with screenshots, `unit_tests_hf01.txt`).

Observation, outside the HF01 scope and unchanged:
- After the fix, the console keeps three AGCore API responses through the unchanged `/api` proxy: `GET /api/v1/agent/runs/status` 404, and `GET /api/v1/canvas/{capabilities,types}` 503.
- The UI renders and they are not static-asset errors.
- Canvas availability on Desktop is a PO/AGCore question, since AGCore is frozen.

**Windows real-host result: NOT VERIFIED** until the PO runs §10.4.

### 10.4 PO: apply the hotfix to the existing Windows candidate (no reassembly, no runtime reinstall)

```powershell
cd A:\HD2Lab\AGPilot0017
$C = "A:\HD2Lab\AGPilot0017\dist\candidate\windows\HDAI-B0.1-win-x64"

# 1) Stop HDAI (user state in %LOCALAPPDATA%\HDAI and workspace files are kept)
& "$C\HDAI.cmd" stop

# 2) Get the hotfix commit
git fetch origin feat/b01-s01-windows
git merge --ff-only origin/feat/b01-s01-windows
git rev-parse HEAD      # expect 1f1a47e08904a74c9d3552f00b138fa9cd5a50f7

# 3) Copy only the changed files into the candidate
Copy-Item hdai\shell.py "$C\app\hdai\shell.py" -Force
New-Item -ItemType Directory -Force "$C\app\hdai\static" | Out-Null
Copy-Item hdai\static\theme-toggle.js, hdai\static\theme-toggle.css, hdai\static\PROVENANCE.md "$C\app\hdai\static\" -Force
Copy-Item scripts\browser_smoke_b01.py "$C\tools\browser_smoke_b01.py" -Force
Remove-Item "$C\app\hdai\__pycache__" -Recurse -Force -ErrorAction SilentlyContinue

# 4) Verify (all four lines must print True)
(Get-FileHash "$C\app\hdai\static\theme-toggle.js").Hash -eq "74E8F1E8539D2EDF45A5DB15A9E59DFBB70DDB208B8D3846C5F1E71233D2A310"
(Get-FileHash "$C\app\hdai\static\theme-toggle.css").Hash -eq "2DF581AAF25CAD30AFBCCFA2BF1D6A87A15F8C416FB4FD3BE5E872BBD1254577"
(Get-FileHash "$C\app\hdai\shell.py").Hash -eq (Get-FileHash hdai\shell.py).Hash
Select-String -Path "$C\app\hdai\shell.py" -Pattern "STATIC_MEDIA_TYPES" -Quiet

# 5) Record the hotfix next to the original assembly provenance (whose hdai_tree_sha256 stays pre-HF01)
@{ hotfix = "WO-B01-INT04-HF01"; source_commit = (git rev-parse HEAD); applied = (Get-Date -Format o);
   files = @("app\hdai\shell.py", "app\hdai\static\theme-toggle.js", "app\hdai\static\theme-toggle.css", "tools\browser_smoke_b01.py" |
             ForEach-Object { @{ path = $_; sha256 = (Get-FileHash (Join-Path $C $_)).Hash } }) } |
  ConvertTo-Json -Depth 4 | Set-Content -Encoding UTF8 "$C\app\hotfix-HF01.json"

# 6) Unit tests with the existing runtime (nothing installed into it)
& "$C\runtime\Scripts\python.exe" -m pytest -q -p no:cacheprovider tests\test_shell_static.py

# 7) Start HDAI
& "$C\HDAI.cmd" start
```

**Chrome cache**:
- Chrome may still hold the old `index-*.js` with `text/plain`.
- The file and its ETag are unchanged, so a normal reload can be answered with 304 and keep the stale header.
- Press **Ctrl+Shift+R** on the `127.0.0.1:8780` tab, or open it once in a new incognito window.

```powershell
# 8) Browser rendering smoke in myenv312 (uses the installed Chrome; no browser download, no LLM call)
conda activate myenv312          # or: <path>\myenv312\Scripts\Activate.ps1 if it is a venv
python -m pip install playwright
python "$C\tools\browser_smoke_b01.py" --url http://127.0.0.1:8780 --channel chrome
```

Return the `hdai_browser_smoke_*.json` and `.png` that the last line names (under `%TEMP%`), plus the pytest summary line. Those files are the Windows real-host evidence for HF01.

Constraints held:
- No component SHA change, no runtime reinstall, no full rebuild, no full regression, no provider call.
- No pre-release or asset recreated, no main merge, no S02.

**Checkpoint 1 HOLD** maintained.

## 11. WO-B01-INT04-HF01 FIX-04 (2026-12-09) — Windows Launcher Working-Directory Isolation

**PO UAT**:
- DTA failed at startup. `dta.log` shows `cli.py: error: the following arguments are required: --gateway-root`.
- The traceback shows the **AGPilot0017 repo's** `hdai/cli.py` running, not the candidate's.

**Commit**: `AGPilot0017 feat/b01-s01-windows e3143ebc` (on top of HF01 `1f1a47e`), pushed.

### 11.1 Root cause (reproduced on macOS)
1. `HDAI.cmd` ran `python -m hdai.cli` in the **caller's** directory. Under `-m`, Python puts the current directory at `sys.path[0]`, ahead of `PYTHONPATH`.
2. §10.4 told the PO to `cd A:\HD2Lab\AGPilot0017` and then call `HDAI.cmd`. From there, the repo's `hdai/` shadowed the candidate's `app\hdai`.
3. The repo-loaded `resolve_components()` found no `components\` under the repo and **fell back to the sibling working trees**.
4. `A:\HD2Lab\CDXPilot0007` was checked out at a commit whose CLI still requires `--gateway-root`, not the pinned `d3838bb`, so DTA exited.

The same happens on macOS: from the repo cwd, DTA resolves to `…/CDXPilot0007` at `bbc97e8`. With `-P` it resolves to `…/app/components/dta`.

The §10.4 procedure itself caused this run. The earlier INT04 and HF01 smoke runs used a scratchpad working directory and were not affected.

### 11.2 Change
- **`HDAI.cmd`**:
  - `pushd` into the candidate's `app\`.
  - Runs `"%HDAI_PY%" -P -m hdai.cli …`; `-P` keeps the cwd off `sys.path`.
  - Sets `PYTHONPATH` to this candidate's `app` only, clears `PYTHONHOME`, and sets `HDAI_APP_DIR` and `HDAI_STRICT_COMPONENTS=1`.
  - The logs helper also runs with `-P`.
  - The runtime is not reinstalled; only the launcher text changes.
- **`supervisor.resolve_components`**: a strict mode applies when `HDAI_STRICT_COMPONENTS=1` is set, or when `assembly-provenance.json` exists. Only the assemblers write that file; it is never tracked in the repo.
  - In strict mode it uses bundled components only. A missing component raises `ComponentResolutionError`; there is **no sibling-repo fallback**.
  - The dev repo layout behaves as before.
- **`cli start`**: when `HDAI_APP_DIR` is set, start is refused (exit 3, JSON `problems`) unless all of these are inside the candidate: the hdai package, the interpreter (`sys.prefix` under `HDAI_HOME`), and every component.
- **Start output and `services.json`** now include `components` (app_root, hdai_package, python, agcore, agtools, dta, frontend), which shows what actually runs.
- **`smoke_b01.py` / `browser_smoke_b01.py`**:
  - Both run the CLI with `-P` and `cwd=app`. The previous README ran `smoke_b01` from the repo root, which had the same flaw.
  - `smoke_b01` adds a check that "hdai package and all components loaded from --app".
- **macOS launcher template** (`assemble_b01.sh`): the same `cd`/`-P`/strict changes. They take effect at the next assembly; no rebuild now.

Diff: `evidence/b01-int04/hf01/fix04.diff`.

### 11.3 QA (macOS host; Windows `.cmd` itself NOT VERIFIED; no provider call)

| Check | Result |
|---|---|
| Unit `tests/` (adds `test_launcher_isolation.py`: 11 cases with a decoy `hdai/` in the cwd and decoy sibling repos) | **39/39 PASS** |
| e2e: start the real candidate stack with the launcher's env and `-P` from **3 external directories**: the repo root (PO scenario), a decoy dir with `hdai/` plus fake sibling repos, and `$HOME` | **21/21 PASS** |
| Product smoke `tools/smoke_b01.py` run **from the repo root** | **52/52 PASS** |
| Browser smoke `tools/browser_smoke_b01.py --app` run **from the repo root** | **22/22 PASS** |

The e2e covers, for each directory:
- The resolved components are inside the candidate.
- All 4 service processes have their cwd inside the candidate.
- `/health` is ok for shell, agcore, dta and agtools.
- `dta.log` contains no `--gateway-root` error.
- Stop releases all 4 processes.

It also includes two negative checks:
- **Control**: the old command line without `-P` runs the decoy package, which proves the mechanism.
- **Guard**: when the repo hdai shadows the candidate, start exits 3 and nothing starts.

Evidence: `evidence/b01-int04/hf01/fix04_*`.

Isolated ports 1879x/1880x and temporary state were used throughout. The user's HDAI (8767/8780-8782) was untouched.

A test-script bug (`check()` returned None) left one isolated test stack on 18800-18807 running. Its processes were identified by their cwd inside the candidate and terminated, and the e2e was rerun clean.

### 11.4 PO: apply HF01 + FIX-04 to the existing candidate (supersedes §10.4; no reassembly, no runtime reinstall)

```powershell
cd A:\HD2Lab\AGPilot0017
$C = "A:\HD2Lab\AGPilot0017\dist\candidate\windows\HDAI-B0.1-win-x64"

# 1) Stop whatever is left of the failed start (user state and workspace files are kept)
& "$C\HDAI.cmd" stop

# 2) Get the hotfix commits
git fetch origin feat/b01-s01-windows
git merge --ff-only origin/feat/b01-s01-windows
git rev-parse HEAD      # expect e3143ebc... (or later)

# 3) Copy only the changed files (HDAI.cmd is rewritten with CRLF line endings)
Copy-Item hdai\cli.py, hdai\supervisor.py, hdai\shell.py "$C\app\hdai\" -Force
New-Item -ItemType Directory -Force "$C\app\hdai\static" | Out-Null
Copy-Item hdai\static\theme-toggle.js, hdai\static\theme-toggle.css, hdai\static\PROVENANCE.md "$C\app\hdai\static\" -Force
Copy-Item scripts\smoke_b01.py, scripts\browser_smoke_b01.py "$C\tools\" -Force
Get-Content packaging\windows\HDAI.cmd | Set-Content -Encoding Ascii "$C\HDAI.cmd"
Remove-Item "$C\app\hdai\__pycache__" -Recurse -Force -ErrorAction SilentlyContinue

# 4) Verify (all True)
foreach ($f in "cli.py", "supervisor.py", "shell.py") { (Get-FileHash "$C\app\hdai\$f").Hash -eq (Get-FileHash "hdai\$f").Hash }
(Get-FileHash "$C\app\hdai\static\theme-toggle.js").Hash -eq "74E8F1E8539D2EDF45A5DB15A9E59DFBB70DDB208B8D3846C5F1E71233D2A310"
Select-String -Path "$C\HDAI.cmd" -Pattern '-P -m hdai.cli' -SimpleMatch -Quiet

# 5) Record the hotfix
@{ hotfix = "WO-B01-INT04-HF01 + FIX-04"; source_commit = (git rev-parse HEAD); applied = (Get-Date -Format o);
   files = @("HDAI.cmd", "app\hdai\cli.py", "app\hdai\supervisor.py", "app\hdai\shell.py", "app\hdai\static\theme-toggle.js",
             "app\hdai\static\theme-toggle.css", "tools\smoke_b01.py", "tools\browser_smoke_b01.py" |
             ForEach-Object { @{ path = $_; sha256 = (Get-FileHash (Join-Path $C $_)).Hash } }) } |
  ConvertTo-Json -Depth 4 | Set-Content -Encoding UTF8 "$C\app\hotfix-HF01.json"

# 6) Unit tests with the existing runtime (nothing installed)
& "$C\runtime\Scripts\python.exe" -m pytest -q -p no:cacheprovider tests\test_launcher_isolation.py tests\test_shell_static.py
```

**FIX-04 check**: start from the repo root (the failing scenario), then stop and start again from an unrelated directory. Both runs must show the same candidate.

```powershell
# a) from the repo root (previous failure)
cd A:\HD2Lab\AGPilot0017
& "$C\HDAI.cmd" start
$s = Get-Content "$env:LOCALAPPDATA\HDAI\services.json" -Raw | ConvertFrom-Json
$s.components                                   # every path must be under $C
$s.components.PSObject.Properties | Where-Object Name -ne "python" | ForEach-Object { $_.Value.StartsWith("$C\app") }   # all True
$s.components.python.StartsWith("$C\runtime")   # True
$s.processes.PSObject.Properties | ForEach-Object { (Get-CimInstance Win32_Process -Filter "ProcessId=$($_.Value.pid)").ExecutablePath }   # all $C\runtime\Scripts\python.exe
Select-String "$env:LOCALAPPDATA\HDAI\logs\dta.log" -Pattern "gateway-root" -Quiet   # False
& "$C\HDAI.cmd" stop

# b) from an unrelated directory -> identical components
cd C:\
& "$C\HDAI.cmd" start
(Get-Content "$env:LOCALAPPDATA\HDAI\services.json" -Raw | ConvertFrom-Json).components
```

Then press Ctrl+Shift+R in Chrome on `127.0.0.1:8780` and run the browser smoke (§10.4 step 8):

```powershell
python "$C\tools\browser_smoke_b01.py" --url http://127.0.0.1:8780 --channel chrome
```

Return these:
- The pytest summary line.
- The `$s.components` output from runs a) and b).
- `hdai_browser_smoke_*.json` and `.png`.

**Windows real-host result: NOT VERIFIED** until then.

Constraints held:
- No component SHA change, no rebuild, no runtime reinstall, no provider call.
- No pre-release or asset recreated, no main merge, no S02.

**Checkpoint 1 HOLD** maintained.

## 12. WO-B01-INT04-HF02 (2026-12-10) — Desktop Readiness Integration

**PO UAT**:
- Frontend renders on Windows.
- DTA is healthy and ready; the NVIDIA chat route is ready; two real chat completions returned HTTP 200.
- The HDAI UI stays at "준비 중" and cannot send.

**Commit**: `AGPilot0017 feat/b01-s01-windows 951e3c3`, pushed. It touches the Desktop Shell only; no component SHA changed.

### 12.1 Investigation

1. **DTA readiness API**:
   - `GET /ready` returns `routes.{chat,embedding,reranking}` and answers 200 or 503.
   - Its aggregate `ready` means *any* route is ready. `routes.chat.ready` is the chat verdict: assigned, enabled, and boundary/credential OK.
   - The DTA side was correct for the PO.
2. **AGCore provider readiness**:
   - `/api/v1/health` reports `gateway_connected` (not mock).
   - `get_route_status()` has a Desktop branch that uses `/health` plus `/internal/provider-adapter/limits`.
   - AGCore exposes it only through `/api/v1/demo/*`, which also requires the Server Gateway socket (`/run/hd2lab-ai-gateway/api.sock`). That is not usable on Desktop.
3. **Desktop Shell proxy and profile** — **root cause**:
   - `/profile.js` set `endpoints.gateway.chatApi = "/api/v1/agent/runs"`.
   - The Frontend probes `${chatApi}/status`, which became `GET /api/v1/agent/runs/status`.
   - AGCore has no such route and returns **404** (also seen in the HF01 console list).
4. **Shared Frontend readiness path** (`hd2ai-beta/src/App.tsx`, frozen `705e8aa`):
   - `checkServer()` sets `serverReady = data.ready === true` only on a 2xx JSON response from `${chatApi}/status`.
   - It runs at load and from the header 🔄 button ("연결 상태 확인").
   - `serverReady=false` disables the send button and shows "준비 중". `createReadinessGate` applies only to the public profile.
5. **Server-Gateway-only logic on Desktop**:
   - The `/status` contract is the Server AI Gateway's: the Server profile's `chatApi` points to the Gateway, which serves `/status`.
   - The Desktop profile reused that contract without a provider for it.
   - AGCore's `/demo/*` route checks are Server-socket bound. Nothing else from the Gateway is used.

**Additional finding in the shell**:
- The injected *Model Settings (DTA)* pill was `position:fixed; right:16px; bottom:14px`.
- It covered the composer's **send button** at 1366/1280/1024/800/390 px widths, and the click went to the pill. Only 1920 px was clear.
- The code comment already said "bottom-left".

### 12.2 Change (Desktop Shell)

- **`GET /api/v1/desktop/status`** is shell-owned and computed live on every call (`Cache-Control: no-store`):
  - `ready` = AGCore `/api/v1/health` is `healthy` with `gateway_connected=true` **and** the DTA `/ready` `routes.chat.ready`.
  - Unassigned embedding and reranking routes do not affect it.
  - It returns the Frontend contract `{ready, model_label, reasoning_available, reasoning_effort}` plus `reason` (e.g. `chat_route_model_not_assigned`, `chat_route_model_disabled`, `chat_route_credential_not_configured`, `dta_unreachable`, `agcore_unreachable`, `agcore_gateway_not_connected`) and `checks`.
  - It calls no provider or chat endpoint.
- **Profile**:
  - `gateway.chatApi = "/api/v1/desktop"`, so `${chatApi}/status` reaches the endpoint above.
  - Chat itself still runs through AGCore (`orchestrator.runs=/api/v1/agent/runs`), so AGCore stays the sole runtime.
  - `/api/v1/desktop/*` is shell-owned: the legacy `${chatApi}/contract/{id}` gets 404, as before.
  - All other `/api/v1/*` paths are proxied unchanged.
- **DTA pill** moved to `left:14px; bottom:64px`, above the sidebar footer. Nothing interactive is covered at 800–1920 px. At a 390 px phone width it overlaps the composer's top-left edge; the send button stays clickable.
- **`browser_smoke_b01.py`** adds three checks: the send button is not covered, `/api/v1/desktop/status` answers, and the UI label matches the readiness result.
- **Server HD2AI**: unaffected. The Server profile, Server-HQ, the Gateway and the frontend build are unchanged.
- Readiness is not forced and nothing is hardcoded: the verdict always comes from the live AGCore and DTA responses.

Diff: `evidence/b01-int04/hf02/hf02_shell.diff`.

### 12.3 QA (mocked; macOS host; Windows NOT VERIFIED; no real provider call)

| Check | Result |
|---|---|
| Unit `tests/` (adds `test_desktop_readiness.py`, 13 cases with mocked AGCore/DTA) | **52/52 PASS** |
| Browser smoke on the candidate (isolated) | **25/25 PASS** |
| e2e on the real stack with a **loopback mock OpenAI-compatible provider** registered in an isolated DTA (`readiness_e2e.py`) | see below |

The 13 unit cases cover:
- Chat ready while embedding and rerank are unassigned.
- Only a non-chat route ready, which must not count.
- Chat not assigned, disabled, missing a credential, or with external transfer not authorized.
- DTA down; AGCore down or on a mock gateway.
- A live model change.
- That no provider call is made.
- That the namespace is shell-owned and the proxy is kept.
- The pill position.

e2e flow:
1. No model configured: `ready=false` (`chat_route_model_not_assigned`), UI "준비 중", send disabled.
2. Assign the chat route in DTA: DTA `/ready` reports chat ready while embedding and reranking stay unassigned, and the desktop status turns `ready=true`.
3. Press 🔄: the UI shows "에이전트 게이트웨이 연결됨" and send is enabled.
4. Send.
5. Disable the model: `ready=false`, and after 🔄 the UI is "준비 중" again.

| e2e variant | Result |
|---|---|
| Candidate with HF02 only | 17/19. Readiness and UI are all correct. **Send fails: `gateway request failed: 404 model_not_found`**, and the provider is never reached. |
| Throwaway copy plus a one-line DTA patch (12.4 option A, *not committed*) | **19/19**. The run flows AGCore → DTA → mock provider and the reply renders (`e2e_with_dta_sentinel_probe_chat_sent.png`). |

Evidence: `evidence/b01-int04/hf02/`.

### 12.4 Open item — blocking, PO decision needed (component contract; frozen SHAs)

- Pinned **AGCore `a362612`** (`app/gateway/client.py:153`) always sends `"model": self.route`, which is `"provider-adapter"`.
- Pinned **DTA `d3838bb`** (`provider_adapter/routing.py:25`) only treats `{'', 'configured-in-adapter', 'default'}` as "use the assigned route". Any other value is looked up as a model id, so `find_model("provider-adapter")` fails with **404 `model_not_found`**.
- With HF02, the UI correctly reports ready, but **every Desktop chat run fails at this point** until the contract is aligned.
- This cannot be fixed in the Desktop Shell without rewriting AGCore↔DTA traffic, which is the restored-gateway pattern this WO forbids.

| Option | Change | Server impact | Proposal |
|---|---|---|---|
| **A (recommended)** | CDXPilot0007: add `'provider-adapter'` to `ASSIGNED_SENTINELS`, plus one test | None (DTA is Desktop-only) | `PROPOSAL_dta_provider_adapter_sentinel.diff`. Verified 19/19 on a copy. |
| B | AGPilot0005: send `"configured-in-adapter"` when `route == "provider-adapter"` | Server keeps `model=<route>`, but AGCore is shared | `PROPOSAL_agcore_desktop_model_sentinel.diff` |

Either option needs a new pinned SHA in `assemble_b01.sh`. Option A can then be applied to the existing candidate by copying `components\dta\provider_adapter\routing.py`; no rebuild is needed.

**Model registration for UAT**:
- AGCore sends tool definitions on every run, so the DTA chat model must declare `tool_calling`. Without it, DTA returns `unsupported_capability`.
- The model needs a realistic `context_window`; 8K was rejected with `gateway_context_exceeded` for AGCore's prompt.
- Check the NVIDIA model entry in the DTA console against both.

### 12.5 PO: apply HF02 to the existing candidate (after §11.4; no reassembly, no runtime reinstall)

```powershell
cd A:\HD2Lab\AGPilot0017
$C = "A:\HD2Lab\AGPilot0017\dist\candidate\windows\HDAI-B0.1-win-x64"
& "$C\HDAI.cmd" stop
git fetch origin feat/b01-s01-windows
git merge --ff-only origin/feat/b01-s01-windows
git rev-parse HEAD     # 951e3c3... (or later)
Copy-Item hdai\shell.py "$C\app\hdai\shell.py" -Force
Copy-Item scripts\browser_smoke_b01.py "$C\tools\browser_smoke_b01.py" -Force
Remove-Item "$C\app\hdai\__pycache__" -Recurse -Force -ErrorAction SilentlyContinue
(Get-FileHash "$C\app\hdai\shell.py").Hash -eq (Get-FileHash hdai\shell.py).Hash      # True
& "$C\runtime\Scripts\python.exe" -m pytest -q -p no:cacheprovider tests\test_desktop_readiness.py tests\test_shell_static.py
& "$C\HDAI.cmd" start
Invoke-RestMethod http://127.0.0.1:8780/api/v1/desktop/status | ConvertTo-Json -Depth 5
```

Expected results:
- With the NVIDIA chat route ready: `ready: True`, `model_label` = the NVIDIA model name, `reason: null`.
- In Chrome, Ctrl+Shift+R shows "에이전트 게이트웨이 연결됨" in the header, the send button is enabled, and the Model Settings pill sits bottom-left.
- **Sending will still end with `model_not_found` until §12.4 is decided.** That is the known component contract issue, not an HF02 regression.
- `python "$C\tools\browser_smoke_b01.py" --url http://127.0.0.1:8780 --channel chrome` should give 25/25.

Constraints held:
- No component SHA change, no forced readiness, no hardcoding, no legacy gateway, no real provider call.
- No rebuild, no main merge, no S02.

**Checkpoint 1 HOLD** maintained.

---

## 13. WO-B01-INT04-HF02-R1 (2026-12-10) — Component Contract Normalization (Mid-Review Gate)

PO decision on HF02: the shell-owned readiness (`951e3c3`) and option A (a DTA sentinel) are **not approved**.
This section is the code-level contract audit and minimal change proposal requested before any implementation.
**No code was changed, nothing was committed in a component repository, and no SHA was unfrozen.**

Pinned sources audited: Frontend `705e8aa` (AGPilot0011), AGCore `a362612` (AGPilot0005), DTA `d3838bb` (CDXPilot0007), AGTools `a3fa49a` (AGPilot0006), Server Gateway `39a55b5` (AGPilot0010, production).

### 13.1 Verdict
- **The wrong contract is implemented by AGCore.** It puts the route id into the model identifier field (`"model": self.route`).
  - The Server Gateway ignores that field, which hid the defect.
  - DTA treats the field as an explicit model id, so the defect only shows on Desktop.
- **AGCore exposes no agent-execution readiness API** that the Frontend can read on Desktop.
  - The only consumer of `get_route_status()` is `/api/v1/demo/*`.
  - That route is gated on the Server Gateway socket.

### 13.2 Contract comparison

| Segment | Item | Caller (file:line, actual payload) | Receiver (file:line) | Result |
|---|---|---|---|---|
| FE → AGCore | Agent run | `hd2ai-shared/agentClient.ts:222-230` POST `{orchestrator.runs}` `{agent_id:'general-agent', message, context_refs, stream:true, session_id, …, options:{reasoning_effort}}`. **No model or route field.** | AGCore `app/api/agent.py:24,122` `POST /api/v1/agent/runs` | Match (single entry point) |
| FE → ? | Readiness | `hd2ai-beta/src/App.tsx:1870-1896` GET `${gateway.chatApi}/status`, expects `{ready, model_label, reasoning_available, reasoning_effort}`. `!serverReady` blocks send (`:1356`, `:2894`). | Server: Gateway `gateway.py:864` `/internal/{route}/status`. **AGCore: none.** `/api/v1/agent/runs/status` resolves to `runs/{run_id}` (`agent.py:243`) → 404. | **Mismatch.** Gateway-only contract with no Desktop provider. |
| FE → ? | Contract recovery | `hd2ai-beta/src/provider.ts:184,210` `${chatApi}/contract/{id}`; a non-OK response yields null | Gateway-only `gateway.py:824,830`. AGCore runs create no contract (`provider.ts:64`). | Inert on Desktop (a 404 is harmless) |
| AGCore → DTA | Chat endpoint | `app/gateway/client.py:148` `{base}/internal/{route}/chat/completions`, where route = `AGCORE_GATEWAY_ROUTE` = `provider-adapter` | DTA `provider_adapter/api.py:393` | Match (route = URL path) |
| AGCore → DTA | **Model identifier** | `client.py:152-153` `{"model": self.route}` → `"provider-adapter"` | DTA `routing.py:25,94-111`. Absent or `''`, `'configured-in-adapter'` or `'default'` → assigned model. Anything else → `find_model()` → **404 model_not_found**. | **Mismatch. AGCore defect.** |
| AGCore → Gateway (Server) | Model identifier | same `{"model": route}` | `packages/hd2_inference_engine/.../engine.py:332-345` `prepare()`: model taken from route policy; request `model` is only key-whitelisted and **never used** | Works by accident |
| AGCore → DTA | Model readiness | `client.py:~410-487` `get_route_status()`: `/internal/provider-adapter/status` (absent in DTA → 404), then `/health` + `/limits`. `ready = limits 200`. `reasoning_available` is not passed on. | DTA `api.py:311` `/ready` (`routes.chat`: assigned, enabled, credential, external authorization); `api.py:325` `/limits` (assigned and enabled only, plus `reasoning_available`) | Partial. Ignores DTA `/ready`, so a missing credential is not reflected. |
| AGCore → FE | Readiness exposure | `app/api/demo.py:57,106` only, behind a Gateway-socket check (`demo.py:39,48,93`) and caller auth | — | **No Desktop-usable API** |
| AGCore → DTA | Embedding profile | `app/workspace/embedding.py:329` `/internal/{route}/embedding-profile` (Gateway-only) | DTA: none (only `/embeddings` at `api.py:525`) | Mismatch; does not block chat (Workspace RAG; out of scope) |
| AGCore → AGTools | Manifest and auth | `app/tools/dynamic_discovery.py:64` `X-Service-Token`, `GET /api/v1/tools/manifest`; invoke path taken from the manifest (`:248-272`) | AGTools `app/core/auth.py:20-50` (Bearer or `X-Service-Token`), `app/api/v1/tool_manifest.py:86` | Match. Mock e2e showed manifest 200. Tool invoke not exercised end-to-end. |
| Shell (`951e3c3`) | Readiness judgement | `desktop_chat_readiness()`, `/api/v1/desktop/status`, hardcoded `reasoning_effort:'off'` | — | **Boundary violation; to be removed** |

### 13.3 Minimal change proposal (implement only after PO approval)

| # | Repo / file | Current contract | Revised contract | Server HD2AI impact |
|---|---|---|---|---|
| C1 | **AGPilot0005** `app/gateway/client.py:152-153` | chat body `"model": self.route` | **Omit `model` from the chat body.** The route travels only in the URL path. This complies with DTA's existing contract that an absent model means the assigned model (`routing.py:101,110`). No sentinel, no hardcoded model, no branch. | **None.** Gateway `prepare()` does not read the request model, and `model` is not a required key (`engine.py:345` is only a whitelist). |
| C2 | **AGPilot0005** `app/api/agent.py`, plus the Desktop branch in `client.py` `get_route_status()` | no execution-readiness API | New read-only `GET /api/v1/agent/status`. It reuses `gateway_for_service(service).get_route_status()` and returns the Frontend's existing `/status` schema. The Desktop branch passes through DTA `/ready` `routes.chat` (ready plus reason) and `/limits` (`reasoning_available`, token limits). **DTA owns model readiness; AGCore owns agent readiness.** | Additive only. The Server Frontend keeps using Gateway `/status`. |
| C3 | **AGPilot0017** `hdai/shell.py` | `951e3c3` shell judgement, `chatApi=/api/v1/desktop` | **Remove** `desktop_chat_readiness`, `/api/v1/desktop/*` and the `reasoning_effort` hardcode. The profile only sets `gateway.chatApi="/api/v1/agent"`, so `${chatApi}/status` reaches `/api/v1/agent/status` through the plain proxy. **Keep the DTA pill move.** Rework `tests/test_desktop_readiness.py` and the HF02 checks in `browser_smoke_b01.py`. | None (Desktop only) |
| C4 | AGPilot0017 `scripts/assemble_b01.sh` | `AGCORE_SHA=a362612` | Pin the new AGCore SHA. For the existing candidate, copying `components/agcore/app/gateway/client.py` and `app/api/agent.py` is enough (no rebuild). | None |

Notes:
- **DTA (CDXPilot0007) and the Frontend (AGPilot0011) are not changed.**
- Contract recovery: `${chatApi}/contract/{id}` becomes `/api/v1/agent/contract/{id}`, which returns 404 → null. This is the same behaviour as today, with zero bypass endpoints.
- Agent Run entry point stays single (`POST /api/v1/agent/runs`). There is no duplicate runtime.
- Known limit: the Frontend is frozen, so the UI picks up a model change at page load or via the 🔄 button. `/agent/status` itself is evaluated live on every call.

### 13.4 Verification plan (after approval)
- Two AGCore unit tests with httpx `MockTransport`:
  - the chat body carries no `model`;
  - `/agent/status` against a mock DTA (ready, unassigned, disabled, unreachable) and a mock Gateway.
- Shell unit tests reworked.
- One run of the HF02 mock e2e (`evidence/b01-int04/hf02/readiness_e2e.py`).
  - In HF02, letting DTA resolve the assigned model already gave 19/19. The only failure cause was `model_not_found`.
- HF01 PASS evidence reused. No full regression and no real provider call.

### 13.5 PO decisions requested
1. Unfreeze AGCore (AGPilot0005) for C1 and C2.
2. Approve the AGPilot0017 shell cleanup (C3) and the pin update (C4).
3. Recommended: keep the DTA `/embedding-profile` gap out of this WO. It is a Workspace RAG issue, not a chat-acceptance issue.

**Checkpoint 1 HOLD** maintained. Stopped at the Mid-Review Gate.

---

## 14. WO-B01-INT04-HF02-R1 (2026-12-10) — Implementation (PO GO on §13 C1–C4)

Scope and freeze:
- Unfrozen for this WO only: AGCore (C1/C2) and the Desktop shell (C3/C4).
- Still frozen and unchanged: Gateway (AGPilot0010), DTA (CDXPilot0007), AGTools (AGPilot0006) and Frontend (AGPilot0011).
- Deferred to S03: the Embedding Profile contract.

### 14.1 Confirmed SHAs

| Component | Branch | Before | After | Change |
|---|---|---|---|---|
| AGCore AGPilot0005 | `feat/b01-s01` | `a362612` | **`6eed7e533a36efaa60ed2dcac3b4ea672cb27388`** | C1, C2 (+ tests) |
| Desktop AGPilot0017 | `feat/b01-s01-windows` | `951e3c3` | **`0e63dbd271f44f3c2dce712a2b42bfdc5629fcac`** | C3, C4 |
| Gateway / DTA / AGTools / Frontend | — | `39a55b5` / `d3838bb` / `a3fa49a` / `705e8aa` | unchanged | FREEZE |

Diffs:
- `evidence/b01-int04/hf02-r1/agcore_c1_c2.diff`
- `shell_c3_c4_vs_951e3c3.diff`
- `shell_vs_pre_hf02_e3143eb.diff`. Compared with the pre-HF02 shell, the only changes are the pill position, the profile `chatApi`, and a test-only transport injection parameter.

### 14.2 What changed

**C1, AGCore `app/gateway/client.py` (`execute`).**
- The chat body no longer has a `model` field. The route travels only in the URL path (`/internal/{route}/chat/completions`).
- DTA applies the chat model assigned to the route (its existing contract: an absent model means the assigned model). The Server Gateway applies its route policy, as before; it never read the request `model`.
- No sentinel, no model name, no new setting.

**C2, AGCore `GET /api/v1/agent/status` (`app/api/agent.py`).**
- Read-only. It uses the existing `require_authenticated_caller` check and the caller's service route via `gateway_for_service()` (service scope unchanged).
- It reuses `get_route_status()`. It adds no adapter and no execution path.
- The response has three separate checks:
  - `checks.health`: the AGCore process answered, plus `gateway_connected`.
  - `checks.model`: the model runtime's own verdict and `reason`, with a `source` field.
  - `checks.agent`: AGCore's verdict (route configured and model ready).
- The top level keeps the existing `/status` schema the Frontend reads: `ready`, `reason`, `model_label`, `reasoning_available`, `reasoning_effort`, token limits, version and revision.
- `get_route_status()` Desktop branch:
  - It now takes the adapter's own `/ready` `routes.chat` verdict, so a missing credential, an unauthorised external transfer, a disabled model or an unassigned model each show as not ready with a reason.
  - `/limits` still supplies `reasoning_available`, token limits and the label. An adapter without `/ready` falls back to the old `/limits` check.
  - When the label from DTA is rejected by the existing `safe_model_label` policy (for example a name with spaces), the upstream model id is used instead.
- Server branch: unchanged (`/internal/{route}/status`).

**C3, shell `hdai/shell.py`.**
- Removed: `desktop_chat_readiness()`, `/api/v1/desktop/status`, the `/api/v1/desktop/*` namespace and the `reasoning_effort:"off"` hardcode.
- Profile: `gateway.chatApi = "/api/v1/agent"`. The Frontend's `${chatApi}/status` reaches AGCore through the plain proxy.
- Kept: the DTA pill stays bottom-left (`left:14px; bottom:64px`).
- The shell now has the same 7 routes as before HF02: health, auth/session, models, profile.js, the `/api/v1/*` proxy, index, and static files.

**C4, pins.**
- `AGCORE_SHA=6eed7e5` in `scripts/assemble_b01.sh`. This is the single pin source; `assemble_b01_windows.py` and `assemble_b01.ps1` parse it, so macOS and Windows change together.
- `release-manifest.json` is updated to match.
- `tests/test_desktop_readiness.py` (HF02) is replaced by `tests/test_shell_contract_r1.py`.
- The HF02 checks in `browser_smoke_b01.py` now target `/api/v1/agent/status`.

### 14.3 QA (macOS host; Windows NOT VERIFIED; no real provider call; no full regression or rebuild)

| Check | Result |
|---|---|
| **Mock E2E**: HF02's 19 checks reproduced, plus 2 R1 checks. Real stack, isolated state, ports 1881x, a loopback mock OpenAI-compatible provider registered in DTA, Playwright UI | **21/21** (`hf02_r1_readiness_e2e.json`, `hf02_r1_chat_ready_sent.png`) |
| No chat model → AGCore status `ready=false`, `reason=model_not_assigned` (DTA verdict); UI shows "준비 중" and send is disabled | PASS |
| Chat assigned while embedding and reranking stay unassigned → `ready=true`; label "에이전트 게이트웨이 연결됨"; send enabled; run created (`POST /api/v1/agent/runs`, the single entry); reply rendered | PASS |
| Provider received `model: "mock-model"` (DTA-assigned upstream id), never the route id. `model_not_found` occurrences in logs: 0 | PASS |
| Model disabled in DTA → `ready=false`; UI "준비 중" and send blocked after refresh. Uncaught JS errors: 0 | PASS |
| `/api/v1/desktop/status` → 404 from AGCore (the shell endpoint is gone) | PASS |
| AGCore unit tests: R1 tests 15 plus gateway, desktop and wire contract tests | 36/36 |
| AGCore `test_demo_api.py` | 4 failures, **identical at baseline `a362612`** (pre-existing, not R1) |
| Shell unit tests (`AGPilot0017` `0e63dbd`) | 44/44 |
| **Server HD2AI compatibility**: Gateway `39a55b5` `tests/test_gateway.py`. It already posts chat bodies without `model` (expects 200) and with a forged `model` (ignored) | 46/46 |
| Bypass endpoints / duplicate runtimes | 0 / 0. The shell has no API of its own; AGCore adds one read-only route. |
| User's running HDAI (`dist/HDAI.app`, PIDs 56447/56449/56452/56463) | Untouched |

Evidence: `evidence/b01-int04/hf02-r1/`, including `unit_tests_r1.txt` and `readiness_e2e_r1.py`.

### 14.4 PO: apply R1 to the existing candidates (minimal patch: 3 files; no reassembly, no runtime reinstall)

`assembly-provenance.json` keeps its assembly-time record (`agcore a362612`). R1 is recorded here as a hotfix, the same way as HF01 and HF02. A fresh assembly picks up `6eed7e5` from the pin.

**Windows** (after §11.4; §12.5 is superseded):

```powershell
cd A:\HD2Lab\AGPilot0017
$C = "A:\HD2Lab\AGPilot0017\dist\candidate\windows\HDAI-B0.1-win-x64"
& "$C\HDAI.cmd" stop
git fetch origin feat/b01-s01-windows
git merge --ff-only origin/feat/b01-s01-windows
git rev-parse HEAD     # 0e63dbd...
git -C A:\HD2Lab\AGPilot0005 fetch origin feat/b01-s01
git -C A:\HD2Lab\AGPilot0005 archive -o "$env:TEMP\hf02r1-agcore.tar" 6eed7e533a36efaa60ed2dcac3b4ea672cb27388 app/api/agent.py app/gateway/client.py
tar -xf "$env:TEMP\hf02r1-agcore.tar" -C "$C\app\components\agcore"
Copy-Item hdai\shell.py "$C\app\hdai\shell.py" -Force
Copy-Item scripts\browser_smoke_b01.py "$C\tools\browser_smoke_b01.py" -Force
Get-ChildItem "$C\app\hdai", "$C\app\components\agcore\app\api", "$C\app\components\agcore\app\gateway" -Filter __pycache__ -Directory | Remove-Item -Recurse -Force
(Get-FileHash "$C\app\hdai\shell.py").Hash -eq (Get-FileHash hdai\shell.py).Hash                          # True
(Select-String -Path "$C\app\components\agcore\app\gateway\client.py" -Pattern "HF02-R1 C1").Count       # 1
(Select-String -Path "$C\app\components\agcore\app\api\agent.py" -Pattern '@router.get\("/status"\)').Count  # 1
& "$C\runtime\Scripts\python.exe" -m pytest -q -p no:cacheprovider tests\test_shell_contract_r1.py tests\test_shell_static.py
& "$C\HDAI.cmd" start
Invoke-RestMethod http://127.0.0.1:8780/api/v1/agent/status | ConvertTo-Json -Depth 5
```

**macOS** (`dist/HDAI.app`; stop it first):

```bash
cd ~/AGWS/HDAI-R36-PRE/AGPilot0017
RES="$PWD/dist/HDAI.app/Contents/Resources"
(cd "$RES" && PYTHONPATH="$RES" "$RES/.venv/bin/python" -m hdai.cli stop)
git fetch origin feat/b01-s01-windows && git merge --ff-only origin/feat/b01-s01-windows   # 0e63dbd
git -C ../AGPilot0005 fetch origin feat/b01-s01
git -C ../AGPilot0005 archive 6eed7e533a36efaa60ed2dcac3b4ea672cb27388 app/api/agent.py app/gateway/client.py | tar -x -C "$RES/components/agcore"
cp hdai/shell.py "$RES/hdai/shell.py"
find "$RES/hdai" "$RES/components/agcore/app/api" "$RES/components/agcore/app/gateway" -name __pycache__ -type d -prune -exec rm -rf {} +
shasum -a 256 "$RES/components/agcore/app/api/agent.py" "$RES/components/agcore/app/gateway/client.py" "$RES/hdai/shell.py"
# 6016892726e70745616f2ead6ef891b6dd4e194b83a68751c8eee807b4c76d55  agent.py
# 6274e8c8d6802b714ff492a3a923b18212d61e8ce01927a004cc65f625ba33ce  client.py
# d5151b4815ceeeff5fe8df962901c3412118531804e0cf5b381d6be53a3f66fa  shell.py
open dist/HDAI.app
curl -s http://127.0.0.1:8780/api/v1/agent/status | python3 -m json.tool
```

Expected results:
- With the chat route ready in DTA: `ready: true`, `reason: null`, `checks.model.source: "adapter_ready"`.
- `model_label` is the DTA model name, or its upstream model id when the name contains spaces.
- After a hard reload, the header shows "에이전트 게이트웨이 연결됨", send is enabled, and **a message gets a reply** (the `model_not_found` from §12 is gone). The Model Settings pill is at the bottom-left.
- After unassigning or disabling the chat model, or removing its credential, press 🔄 (or reload): the header shows "준비 중" and send is blocked. `reason` gives the DTA cause.
- `python "$C\tools\browser_smoke_b01.py" --url http://127.0.0.1:8780 --channel chrome` should give 25/25.

Constraints held:
- No real provider call, no full regression, no rebuild.
- No Gateway, DTA, AGTools or Frontend change.
- No main merge, no S02.

**Checkpoint 1 HOLD** maintained.
