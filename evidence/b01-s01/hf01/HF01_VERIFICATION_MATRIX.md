# WO-B01-S01-HF01 — Workspace UI & Binding Alignment Verification Evidence

- **Date:** 2026-12-08
- **Target Products:** HDAI Standalone Desktop (`AGPilot0017` `1a5263f`) · HD2AI Pi Beta (`AGPilot0011` `705e8aa`)
- **Frozen Baselines (0 lines modified):** `AGPilot0005` (`71b737a`), `AGPilot0006` (`a3fa49a`), `AGPilot0010` (`3b94659`), `CDXPilot0007` (`bbc97e8`)
- **Verified UI Screenshot:** `evidence/b01-s01/hf01/hdai_desktop_hf01_verified.png`

## 1. Root Cause & Architectural Alignment Summary

| Area | Before (Legacy Bug) | After (`705e8aa` / `1a5263f`) |
| :--- | :--- | :--- |
| Profile Branching | `runtimeProfile?.id === 'beta'` hardcoded in `App.tsx`, `runtimeProfile.ts`, `provider.ts`, `workspaceHost.ts` → evaluated `false` on both Pi Beta (static serve, no `profile.js`) and HDAI Desktop (`id: 'desktop'`) | Removed all `id === 'beta'` / `id === 'desktop'` business-logic branches; derived `workspaceSessionsEnabled = workspaceEnabled && orchestratorEnabled && !isPublicChat` |
| State Authority | Dual state (`legacyWorkspace` + `localStorage['hd2ai_workspace_active_v1']`) | Deleted `legacyWorkspace` & legacy reads/writes; single source of truth derived strictly from `activeSession?.workspaceId` + Backend `workspaceList`; safe idempotent startup removal of `hd2ai_workspace_active_v1` only |
| Sidebar UX | Legacy bottom-left global Workspace button; no workspace CRUD menu | Removed bottom-left button; `WORKSPACES` header (`+ 추가`) + per-workspace `⋯` menu (`이름 변경`, `워크스페이스 닫기` / `다시 열기`, `연결 해제`) + `+` New Session + `일반 대화` section |
| Explorer & Composer | Redundant `WorkspaceChip` shown even when unbound; previous files could flash on switch; `listWorkspaces`/`listFiles` errors silently masked as empty | `WorkspaceChip` shown ONLY for active open workspace session; drawer/details reset on workspace switch; explicit error UI for list/file failures |
| Notification UX | Success/info toasts persisted indefinitely above composer | Non-error notices auto-dismiss after `3500ms`; error/retry notices remain until dismissed; cleared on session switch |
| HDAI Desktop Shell | Missing `/auth/session` endpoint & `VITE_ENABLE_*` flags in `assemble_b01.sh` | Added loopback `/auth/session` with per-process CSRF in `hdai/shell.py` and `VITE_ENABLE_WORKSPACE=true VITE_ENABLE_CANVAS=true VITE_ENABLE_SESSION_ATTACHMENTS=true` in `assemble_b01.sh` |

## 2. Static & Regression Verification

- **Grep Audit (`AGPilot0011/hd2ai-beta/src/`):** `0` occurrences of `legacyWorkspace`, `runtimeProfile?.id === 'beta'`, `profile?.id === 'beta'`, `runtimeProfile?.id === 'desktop'`, `WORKSPACE_ACTIVE_KEY`. Only `LEGACY_WORKSPACE_CLEANUP_KEY = 'hd2ai_workspace_active_v1'` (`removeItem` on startup).
- **TypeScript & Vite Build:** `npx tsc -b` **0 errors**; Beta build (`VITE_BASE_PATH=/admin/hd2ai-beta/`) **PASS** (`index-D7h9W3Bi.js`, `index-D0MVnT8-.css`); Desktop build (`VITE_BASE_PATH=/`) **PASS** (`index-CqfZmfAa.js`, `index-D0MVnT8-.css`).
- **Stage 01 AGCore Regression (`AGPilot0005` `71b737a`):** `tests/test_b01_s01_u11..u15` **21/21 PASSED** (`0.95s`).
- **Pi Beta Deployment:** `/var/www/HD2Lab/hd2ai-beta` → `/var/www/releases/hd2ai-beta/b01-s01-hf01-705e8aa`; `hd2lab-agcore`, `hd2lab-agcore-public`, `hd2lab-agtools`, `nginx` **4/4 `active`**; Production `/HD2AI/` **HTTP 200 OK** (untouched).

## 3. HF-01 ~ HF-17 Verification Matrix

| ID | Check | Status | Evidence / Notes |
| :--- | :--- | :--- | :--- |
| **HF-01** | Left sidebar `WORKSPACES` + `일반 대화` hierarchy (Monochrome UI) | **PASS** (HDAI Local UI) | Verified in browser on `http://127.0.0.1:8780/` (`hdai_desktop_hf01_verified.png`) |
| **HF-02** | Legacy bottom-left global Workspace button removed | **PASS** (HDAI Local UI) | Footer contains only `설정`, `초기화`; legacy button count = 0 |
| **HF-03** | Create Workspace (`+ 추가` → `새 워크스페이스`) from sidebar | **PASS** (HDAI Local UI) | Created `Alpha-WS` and `Beta-WS`; appeared under `WORKSPACES` with bound sessions |
| **HF-04** | Sidebar `⋯` CRUD menu (`이름 변경`, `닫기`/`다시 열기`, `연결 해제`) | **PASS** (HDAI Local UI) | Menu verified open with all 3 actions |
| **HF-05** | Close → `닫힘` badge → Reopen → Disconnect lifecycle | **PASS** (HDAI Local UI) | `Alpha-WS` closed/reopened; `Beta-WS` disconnected after confirmation and removed from `WORKSPACES` |
| **HF-06** | Multi-workspace session binding & switching isolation | **PASS** (HDAI Local UI) | Switching between `Alpha-WS` and `Beta-WS` switched both WorkspaceChip and Explorer cleanly |
| **HF-07** | General session (`일반 대화 +`) has NULL workspace binding | **PASS** (HDAI Local UI) | WorkspaceChip hidden (count = 0), Explorer closed, placeholder reset |
| **HF-08** | Workspace Explorer CRUD toolbar & status bar | **PASS** (HDAI Local UI) | `업로드`, `새 폴더`, `새 마크다운` and `파일 0 · READY 0 · PENDING 0 · FAILED 0` verified |
| **HF-09** | No duplicate workspace status above composer | **PASS** (HDAI Local UI) | `0` bars on general session; single compact `WorkspaceChip` on open workspace session |
| **HF-10** | Refresh / reload persistence of server workspaces | **PASS** (Backend U1.5 + UI) | Backed by AGCore SQLite v3; UI fetches `listWorkspaces()` on mount |
| **HF-11** | Non-error toast auto-dismiss (`3500ms`), error notice persistent | **PASS** (HDAI Local UI) | `워크스페이스 'Alpha-WS'을(를) 닫았습니다.` auto-dismissed within 4.5s; error notice remained visible |
| **HF-12** | Canvas launcher & panel preserved | **PASS** (HDAI Local UI) | Canvas launcher intact in topbar; unaffected by workspace operations |
| **HF-13** | External folder disconnect preserves host files | **PASS** (AGCore U1.1) | Enforced in frozen AGCore `71b737a` (`SOURCE_DELETE_NOT_PERMITTED`) & UI passes `deleteSourceFiles: false` |
| **HF-14** | Safe legacy `hd2ai_workspace_active_v1` cleanup on startup | **CODE VERIFIED / SANDBOX-BLOCKED** | Implemented in `App.tsx` startup `useEffect` (`localStorage.removeItem`); browser sandbox disabled `page.evaluate`/`localStorage` injection → PO UAT 확인 대상 |
| **HF-15** | Explicit error state on workspace unavailable / list failure | **PASS** (HDAI Local UI) | Orphaned session after `Beta-WS` disconnect displayed explicit error notice (`이 세션의 워크스페이스에 연결할 수 없습니다.`) |
| **HF-16** | Workspace connect/switch does NOT auto-open Canvas | **PASS** (HDAI Local UI) | Verified Canvas stayed closed (`Canvas 닫기` count = 0) across create/switch |
| **HF-17** | Pi Beta authenticated browser UI parity (`https://hd2lab.duckdns.org/admin/hd2ai-beta/`) | **DEPLOYED / PO UAT** | Deployed `b01-s01-hf01-705e8aa` (same `705e8aa` source, `HTTP 302` auth gate active); authenticated browser click verification awaits PO UAT |

## 4. PO UAT Checklist

1. **HD2AI Pi Beta (`https://hd2lab.duckdns.org/admin/hd2ai-beta/`):**
   - 로그인 후 강제 새로고침(`Cmd+Shift+R`) → 좌측 사이드바 `WORKSPACES` + `+ 추가` 및 `일반 대화` 계층 확인, 좌하단 레거시 `워크스페이스` 버튼 부재 확인
   - 워크스페이스 생성/연결 → `⋯` 메뉴(이름 변경 / 닫기 / 다시 열기 / 연결 해제) 동작 및 성공 토스트 자동 닫힘(3.5초) 확인
   - 일반 대화 ↔ 워크스페이스 세션 전환 시 Explorer 및 상태 바 격리 확인
2. **HDAI Desktop (`AGPilot0017/dist/HDAI.app`):**
   - 동일 UX·바인딩 동작 및 Monochrome 레이아웃 확인
