# B0.1 S02 PO UAT Guide (Attachment & Reading)

> **Updated 2026-12-12 for WO-B01-S03 REV.01 §0.1.** S02 Engineering is CLOSED / FROZEN; S02 Formal Closure waits for this PO UAT. S03 development does not change this UAT environment (candidate bundle, portable ZIPs, `.uat-s02/` state, freeze tags). Defects found here are handled as a separate hotfix. Changes in this revision: Server access policy (§5), Model ID / chat route recording (§3, §6), portable Build / Static / Runtime states (§4). Earlier PASS evidence and NOT VERIFIED items are unchanged.

Date: 2026-12-11 (WO-B01-S02-INT01-R1). These are UAT candidates, not a release or production artifact. Engineering did not run the UAT for the PO and did not approve it.

## 1. Components (S02 re-frozen)
| Component | Repo | SHA | Tag |
|---|---|---|---|
| AGCore | AGPilot0005 `feat/b01-s02` | `fcf831e` | `b01-s02-u26-freeze-v2` |
| AGTools | AGPilot0006 `feat/b01-s02` | `320cd1d` | `b01-s02-agtools-freeze-v2` |
| Frontend | AGPilot0011 `feat/b01-s02` | `497facc` | — |
| Desktop | AGPilot0017 `feat/b01-s02` | `b6fd650` | `b01-s02-desktop-freeze` |
| DTA | CDXPilot0007 | `d3838bb` | `b01-network-freeze` |
| Gateway (Server only) | AGPilot0010 `fix/b01-uat-hf03.1` | `70eb0c3` | `b01-network-freeze` |

Full manifest: `evidence/b01-s02/int01-r1/FINAL_COMPONENT_MANIFEST.json`.

## 2. Access
| Item | Value |
|---|---|
| HDAI Desktop candidate (this Mac) | **http://127.0.0.1:18780** |
| DTA console (model registration, chat route, credential) | **http://127.0.0.1:18767** (also the "Model Settings (DTA)" link at the bottom left of the UI) |
| HD2AI Server candidate | **Backend READY, browser UAT BLOCKED** (§5) |
| Gateway admin (Server candidate) | none exposed (isolated UDS `/run/hd2lab-gw-int03/api.sock` on the Pi) |
| Portable ZIPs | `AGPilot0017/dist/portable-s02/` (§4) |

Your own HDAI.app (ports 8767, 8780–8782) and its data are separate and were not changed. The candidate uses ports 18767/18768/18780–18782 and a fresh state directory: `/Users/jaehyukshim/AGWS/HDAI-R36-PRE/.uat-s02/desktop-state`.

## 3. Desktop candidate: start, credential, stop
**It is running now.** To start it again (from `/Users/jaehyukshim/AGWS/HDAI-R36-PRE`):
```bash
cd /Users/jaehyukshim/AGWS/HDAI-R36-PRE && nohup AGPilot0017/dist/candidate-s02/HDAI.app/Contents/Resources/.venv/bin/python Research-Hub/evidence/b01-s02/int01-r1/uat_desktop_stack.py AGPilot0017/dist/candidate-s02/HDAI.app/Contents/Resources .uat-s02/desktop-state >> .uat-s02/desktop-stack.log 2>&1 &
```
The log `.uat-s02/desktop-stack.log` prints `UAT STACK READY` when it is up.

**Credential and model (PO only).** No key was entered or stored by engineering.
1. Open http://127.0.0.1:18767.
2. Add the provider, enter your key and register the chat model, for example NVIDIA `https://integrate.api.nvidia.com/v1`, `nvidia/nemotron-3.5-super-vl-120b-a12b`. The model needs tool calling and a large context window.
3. Assign the **chat route** to that model.
4. **Do not press** Test, Discovery, Testbench or Benchmark. They call the provider.
5. Back in http://127.0.0.1:18780, the status changes from `준비 중` to ready.
6. **Record the Model ID and the DTA chat route** you assigned (for example `nim-nemotron` → `nvidia/nemotron-3.5-super-vl-120b-a12b`). Every Desktop UAT result must carry both (WO-B01-S03 REV.01 §0.1).

The key lives only in DTA memory. After a restart, enter it again.

**Safety settings in the candidate.**
- The usage ledger is measure-only (`.uat-s02/desktop-state/ledger.json`, cost ceiling USD 0.00).
- Usage is logged without message bodies to `.uat-s02/desktop-state/usage.jsonl`.
- On the first **HTTP 429** the meter writes `HTTP429` and refuses every further model call. Delete that file only if you decide to continue.
- `web.search` is not offered (profile `uat-no-web`).
- Workspace search uses the Local Hash embedder.

**Stop.**
```bash
touch /Users/jaehyukshim/AGWS/HDAI-R36-PRE/.uat-s02/desktop-state/STOP
```
To start it again, run the start command again. The state and registered models are kept; the key is not.

## 4. Portable ZIPs (PO UAT candidates)
| File | Platform | Size (bytes) | SHA256 | Build | Static validation | Runtime |
|---|---|---|---|---|---|---|
| `HDAI-B0.1-macos-arm64.zip` | macOS 14+ Apple silicon | 190,677,807 | `9082483a8fe33142d4ff626286bfaed5157a3a96c1c73638b3dbe984b989b944` | OK | PASS | **VERIFIED** (smoke 52/52, macOS arm64) |
| `HDAI-B0.1-win-x64.zip` | Windows 10/11 x64 | 180,997,382 | `92469e2cde01ec218b28a346be4c705bda128de8874c3849ed7e65a046286ce8` | OK | PASS | NOT VERIFIED (no Windows host) |
| `HDAI-B0.1-linux-x64.zip` | Linux x86_64 glibc 2.28+ | 224,792,696 | `eee739161904d3ab71ea962a23225df1b67f4dbead92da016adf8d7a6af9df3a` | OK | PASS | NOT VERIFIED |
| `HDAI-B0.1-linux-arm64.zip` | Linux aarch64 glibc 2.28+ | 213,594,248 | `e138f006c3890ea0e95c9b48a219bb6bf153b4af2db8335ee615579076650bee` | OK | PASS | NOT VERIFIED |
| macOS x64 | macOS Intel | — | — | BLOCKED (no x86_64 wheel for onnxruntime 1.32 / pymupdf 2.2; unchanged since PACK01) | — | — |

The three states are kept apart: **Build** (ZIP produced), **Static validation** (hash, CRC, component provenance) and **Runtime** (actually run on that platform). Only macOS arm64 has a runtime result. The others stay NOT VERIFIED until they are run on a real host.

Static validation for every ZIP:
- SHA256 matches `SHA256SUMS`, and the ZIP CRC test passes.
- `app/components/agcore|agtools|dta` equal `git archive` of `fcf831e` / `320cd1d` / `d3838bb`, file by file.
- `release-manifest.json` is `B0.1-S02-INT01-R1` with the same SHAs.
- Built by `scripts/pack_b01_portable.py` (Desktop `b6fd650`) with the prebuilt frontend `497facc`, whose provenance tree hash was verified.

Location: `/Users/jaehyukshim/AGWS/HDAI-R36-PRE/AGPilot0017/dist/portable-s02/`. The S01 ZIPs in `dist/portable/` are unchanged. Copies of `SHA256SUMS` and `pack-summary.json` are in `evidence/b01-s02/int01-r1/portable/`.

How to run (every platform):
1. Unzip.
2. macOS only: remove the quarantine flag (`xattr -dr com.apple.quarantine <folder>`).
3. Start with `HDAI.cmd` on Windows or `./hdai start` on macOS/Linux.

Details are in `README-PORTABLE.md` inside the ZIP. A portable package uses the default ports (8767, 8780–8782). On this Mac, quit your own HDAI.app before trying it.

## 5. HD2AI Server candidate
- **Built.** The isolated Pi candidate units were moved to the S02 components:
  - `hd2lab-gw-int03-cand`: Gateway `70eb0c3`
  - `hd2lab-int05-agtools`: AGTools `320cd1d`, :18006
  - `hd2lab-int05-agcore`: AGCore `fcf831e`, :18200
- **Status.** Health OK. `GET /api/v1/agent/status` → `ready: true`, route `hd2ai-beta` through the candidate Gateway. The model is the one already assigned in the candidate Gateway copy (rev 163), using the existing server credential file. No new key was entered.
- **Untouched.** Production Beta, Public, the shared Gateway, AGTools and nginx did not change (state and PID identical before and after).
- **BLOCKED for browser UAT.** The candidate is not behind nginx; it is localhost-only, `IPAddressDeny=any`.
- **Access policy (WO-B01-S03 REV.01 §0.1, replaces the earlier nginx proposal).**
  - No location is added to the production nginx. Production routes, the SSO redirect URI and the cookie path stay as they are.
  - Access is by SSH local port forwarding first. If that is not enough, an isolated UI/proxy port dedicated to the candidate may be used.
  - The frontend keeps its root base path (`/`).
  - The authentication and permission contract is not bypassed. A forwarded port that reaches AGCore without the SSO trusted-proxy identity is not an accepted UAT path.
  - Browser UAT stays **BLOCKED until a real access path is verified** under these rules. No path has been verified yet.
- **Rollback** of the candidate units:
```bash
ssh raspberrypi 'sudo python3 /var/lib/hd2lab-int05-beta/unit-backup-int01-r1/swap.py --rollback'
```

## 6. PO UAT checklist (user flows)
Desktop candidate (http://127.0.0.1:18780):
Record with the results: date, Model ID, DTA chat route, and for portable runs the ZIP SHA256 and host OS. UAT is performed by the PO; engineering does not run it on the PO's behalf.

- [ ] **U-01 Start.** After the key and chat route are set, the status shows ready and a plain question gets an answer.
- [ ] **U-02 Workspace.** Connect or create a workspace folder. Create, rename, move and delete a file and a folder. The tree updates.
- [ ] **U-03 Workspace reading.** Ask about the content of a workspace file (TXT/MD, DOCX, XLSX with several sheets, CSV, PDF). The answer cites the right file and place.
- [ ] **U-04 Attachment.** Attach a PDF to a chat and ask about a specific page. The answer quotes that page.
- [ ] **U-05 Several attachments.** Attach two files and ask a question that needs both.
- [ ] **U-06 Workspace + attachment together.** One question uses a workspace file and an attachment; both are cited.
- [ ] **U-07 Detach / delete.** Detach an attachment, then delete it. The next question no longer uses it, and the answer says so instead of guessing.
- [ ] **U-08 Changed file.** Edit a workspace file outside the app after it was read, then ask again. The new content is used, or a clear "changed" notice appears.
- [ ] **U-09 Wrong reference.** Ask about a sheet, page or file that does not exist. The answer says it is missing, without inventing content. One wrong step followed by a corrected read is fine.
- [ ] **U-10 Scanned PDF.** Attach a scanned (image-only) PDF. The answer says there is no text layer. Known issue R-09: the task may show as failed even with that honest answer.
- [ ] **U-11 Original UAT PDF defect.** Attach the PDF from the original defect report. This is the one check engineering could not run.
- [ ] **U-12 Restart.** Stop and start the candidate. Workspaces and sessions are still there. Re-enter the key.
- [ ] **U-13 Portable (optional).** On a Windows or Linux PC, unzip the package and repeat U-01 to U-03.

## 7. Known issues
| Id | Item |
|---|---|
| R-09 | A scanned-PDF question can end with task status `failed` although the answer is honest. AS-IS by PO decision |
| R-10 | The model may first try an outline `section_id` as a `chunk_id`, then recover by itself |
| R-11 / S8 | Image-only pages and vision are not supported in S02 (NOT VERIFIED) |
| UAT PDF | The original UAT PDF defect is NOT VERIFIED until the PDF is supplied (U-11) |
| Windows | Windows budget-lock runtime and the Windows/Linux portable runtimes: NOT VERIFIED on real hosts |
| R-05 | Targeted test PASS; not reproduced with a real LLM |
| Server | Browser UAT of the Server candidate is BLOCKED until an access path under §5 (SSH forwarding or an isolated port, no production nginx change) is verified |
| Embedding | Workspace search uses the Local Hash embedder (lexical, not semantic). Semantic retrieval is S03 |

## 8. Ending UAT
- Stop the Desktop candidate (§3).
- The state directory `.uat-s02/` can be deleted after UAT. It is not used by your own HDAI.app.
- The Pi candidate units stay until you say otherwise. Rollback is in §5.
