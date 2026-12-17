# CLOSE-03 WP-A candidate — HD2AI Beta deployment (PO UAT environment)

- PO exception approval (2026-12-17): the pi's HD2AI Beta is the PO UAT environment. Option 1 (Beta-only AGTools). Gate A stays HOLD; QA4 and WP-B are separate approvals.
- Engineering self-audit. Not independent QA.
- Claude made **0** model/provider calls (readiness used health/manifest only). Approved download: 1 file, `rpds_py-2026.9.1-cp311-…aarch64.whl` (sha256 e01b3c87…).

## 1. Deployed versions and service state

| Component | SHA | Runtime | State |
|---|---|---|---|
| Beta AGCore `hd2lab-agcore` :8200 | **ccf2e9107831d2c9e0b76a3813421940df9041e8** | `/var/www/releases/agcore/close03-wpa-ccf2e91` (git archive, 639 files), venv `/opt/hd2lab-close03/agcore-venv` (copy of the r32 venv + jsonschema 4.23), drop-in `95-close03-wpa.conf` + `/etc/hd2lab-agcore/agcore-close03-beta.env` | active, `/api/v1/health` healthy, `gateway_connected: true`; process cwd = new release |
| Beta AGTools `hd2lab-agtools-beta` :8016 (**new**) | **50a0225da9ba2e114ea204ad8e379a30f9d17da9** | `/var/www/releases/agtools/close03-beta-50a0225` (152 files), data `/var/lib/hd2lab-agtools-beta/data`, config `/etc/hd2lab-agtools-beta/` | active. Beta AGCore's authenticated manifest sync to it succeeded (`base_url :8016, last_sync_ok true`) |
| Beta FE | **9e72bec** | release bundle `2026.12.17.1` (sha256 d03a2262…, 17 files) | **Waiting for PO assignment**: passes the release store's own validator in a dry run; copy on the pi at `/var/www/releases/hd2ai-beta/hd2ai-beta-2026.12.17.1-9e72bec.zip`. Assigning a release is the Master console (chairman approval) path, so the catalog was not changed directly. |
| nginx | — | Only the Beta document route `/admin/hd2ai-beta/documents*` moved from 8006 to 8016 (`nginx -t` ok, reload) | |

## 2. Data isolation
- Beta AGTools data is built from a consistent backup (SQLite online backup). Copied: `default_tenant` 44 docs + 1 Beta session attachment.
- The 7 `public_tenant` docs were deleted with AGTools' own verified physical delete (`delete_document` → all `deleted`), then their tombstones were removed. The 15 Public search-log rows were also removed. Public rows left: 0.
- `generated_docx` and `knowledge/inline_*` (owner cannot be determined) were **not copied**.
- Public AGTools `metadata.sqlite3` sha256 is the same before and after (06e70aa8…).
- **Shared `tool_policy.json` protection:** Public AGCore reads the AGTools address from this file. Beta got its own copy (`/var/lib/hd2lab-agcore/close03-beta/tool_policy.json`, `AGCORE_TOOL_POLICY_FILE`). The shared file is unchanged (1a72477b…, still 8006).
- Shared `runtime_config.json`: only the Beta entry (`token_budgets.hd2ai-beta` synced_at and gateway_contract revision 164→171) changed. Startup sync does this on every restart (same as INT03).

## 3. Migration compatibility (ccf2e91 started on a copy of the Beta data, network isolated)
- Only the Beta-only `r2-beta-phase1-state-de6ca84/workspace.db` changed: **additive** (new table `workspace_index_identity`, a `last_scan_summary` column added to `workspace_watch_state`).
- Shared DBs (`trajectory.db`, `conversation_archive.sqlite3`, `conversation_state.db`, `workflow_*`) had the same schema before and after.
- Startup re-indexed the Workspace (vector/embedding cache rows grew). Normal behaviour of the new index identity.

## 4. Public unaffected (`pi/snap_before.txt` vs `snap_after.txt`)
- `hd2lab-agcore-public`, `hd2lab-agtools`, `hd2lab-ai-gateway`, `hd2chatbot-public`: same PIDs, restarts 0.
- Public AGCore health 200; Public AGTools responds (401 without a token, as before).
- Public/AGTools/Gateway drop-in hashes, the release catalog and `hd2ai-releases.conf` are all unchanged.
- pi after deployment: 5.5 GiB memory available, 4.2 GB disk free (93% used).

## 5. Rollback (verified paths, not executed)
- Backup: `/var/backups/hd2lab-close03-beta-20261217-113101` (root 700, 46 MB). Contents: online backups of the AGCore state DBs (integrity ok), AGTools data, `/etc/hd2lab-agcore`, AGCore/AGTools drop-ins, the original FE, the original nginx snippet, SHA256SUMS.
- AGCore: `rm 95-close03-wpa.conf /etc/hd2lab-agcore/agcore-close03-beta.env` → daemon-reload → restart. This returns to 94 (a362612). To roll back data too, restore `r2-beta-phase1-state-de6ca84/workspace.db` from the backup with the service stopped.
- AGTools: `systemctl disable --now hd2lab-agtools-beta` + restore the nginx snippet from the backup copy + `nginx -t && reload`.
- FE: in the Master console, set beta back to the previous release (`2026.12.07.2`).

## 6. PO UAT checklist (https://hd2lab.duckdns.org/admin/hd2ai-beta/)
0. In Master console (`/admin/hd2ai-master/`) → import `hd2ai-beta-2026.12.17.1-9e72bec.zip` → assign it to beta → confirm the `X-HD2AI-Release` header / version shown.
1. Log in as a Human Author. Run a Skill and a Workflow once each and confirm the result and the history (F03/A-03).
2. Ask about a registered XLSX → `office.xlsx.analyze` runs and gives the correct totals (F02).
3. Ask about a file excluded by the folder quota → no run failure, and the answer does not say the file doesn't exist (R06).
4. Upload a document, then check visibility from another account (or after logging out) → no cross-account exposure (R05/ownership).
5. Switch Workspaces quickly (catalogue/progress display) → no other account's or other Workspace's list leaks; UNKNOWN is not shown as "완료" (R03/R05).
6. Watch time to first response and long-answer streaming (A-04 sense check).
7. Confirm existing Beta conversations and documents still show (migration).
→ Send any failures with the item number, time and a screenshot. Gate A and QA4 are judged separately based on these results.

## 7. FE deployment (correction, 2026-12-17)
- The Master console's "선택 버전 배포" (deploy selected version) failed its check and rolled back automatically ("배포한 화면을 확인하지 못했습니다"). Cause: the live nginx config does not include `hd2ai-releases.conf`. `/admin/hd2ai-beta/` is served from the static alias `/var/www/HD2Lab/hd2ai-beta` (`hd2lab-ag-server.conf`), so the `X-HD2AI-Release` header never appears and **any version fails the check**. This is a pre-existing gap between the console and nginx, not a bundle defect: replaying the release store on a temporary copy, the assignment, the digest header and the profile config were all correct.
- Action: deployed the same way as INT03.
  - Built 9e72bec with the default base (`/admin/hd2ai-beta/`), 16 files.
  - Put it in `/var/www/releases/hd2ai-beta/close03-wpa-9e72bec`.
  - Swapped the `/var/www/HD2Lab/hd2ai-beta` symlink atomically (705e8aa → close03-wpa-9e72bec).
  - File hashes are in the backup at `fe-9e72bec.sha256`.
- FE rollback: `ln -sfn /var/www/releases/hd2ai-beta/b01-s01-hf01-705e8aa /var/www/HD2Lab/hd2ai-beta.new && mv -T … /var/www/HD2Lab/hd2ai-beta` (the previous target is recorded in the backup at `fe-symlink.before`).
- The release-store import of `2026.12.17.1` (at the PO's request) is not served and does no harm. Delete it in the console if not needed.
