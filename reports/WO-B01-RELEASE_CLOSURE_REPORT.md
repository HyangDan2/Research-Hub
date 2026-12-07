# WO-B01-RELEASE — R3.6 Closure & Product Assembly Report

- **Date:** 2026-12-07
- **Release Baseline:** `B0.1` (`R3.6 ARCHITECTURE CLOSED · TWO PRODUCTS. ONE CORE.`)
- **Production Deployment:** **HOLD** (PO 승인 전 기존 Public/Production 서비스 미변경)
- **Release Manifest:** `releases/B0.1_RELEASE_MANIFEST.json`

## 1. B0.1 Repository & Commit SHA Inventory

| Component | Repository | Branch | Commit SHA | Status |
| :--- | :--- | :--- | :--- | :--- |
| AGCore | `https://github.com/HyangDan2/AGPilot0005` | `feat/r36-pre` | `e2cc8ad20adcc722a2610d9526bae1a5abbf6499` | B0.1 Baseline |
| AGTools | `https://github.com/HyangDan2/AGPilot0006` | `feat/r36-pre` | `a3fa49a599d915537d034466668e16b3a4ea2f0f` | B0.1 Baseline |
| HD2AI Frontend | `https://github.com/HyangDan2/AGPilot0011` | `feat/r36-pre` | `83d4006ac07e2219f5584ce59e397c675a15ace6` | B0.1 Monochrome UI (`c522345` base + R3.6 single entry) |
| AI Gateway | `https://github.com/HyangDan2/AGPilot0010` | `recovery/r34-desktop` | `3b9465972a4d9bf365c2f5567c19de842ac5624e` | Frozen (0 diff) |
| DTA | `https://github.com/HyangDan2/CDXPilot0007` | `refactor/dta-model-runtime` | `bbc97e86134946da68399d767daba7b3609fd879` | Frozen (0 diff) |
| **HDAI Standalone Desktop** | **`https://github.com/HyangDan2/AGPilot0017`** | `main` | `778664c8f02cb2c6ee85da3cd6ac003a98a29967` | **New Repo (Assembled, Monochrome)** |
| Research-Hub (Baseline) | `https://github.com/HyangDan2/Research-Hub` | `feat/r36-pre` | `5199187453733095f71aba2980531f6c53818566` | R3.6 Closure Evidence |

## 2. HDAI — Standalone Desktop Agent (`AGPilot0017`)

- **Repository URL:** `https://github.com/HyangDan2/AGPilot0017`
- **Assembled macOS Package:** `AGPilot0017/dist/HDAI.app` (reproducible via `./scripts/assemble_b01.sh`)
- **Zero Server Dependency:** Pi 서버 및 중앙 AI Gateway에 의존하지 않으며, 모든 프로세스(DTA `8767`, AGTools `8781`, AGCore `8782`, Desktop UI Shell `8780`)가 `127.0.0.1` loopback으로 실행됨.
- **User Model Configuration (BYOK / Local):** DTA Operator Console(`http://127.0.0.1:8767`, UI 우측 하단 **Model Settings (DTA)** 버튼)에서 Cloud/Local 모델의 Provider / Base URL / Model / API Key를 직접 설정. 모델 및 Credential 하드코딩 0건.
- **실행 방법 (macOS):**
  - App Bundle: `open AGPilot0017/dist/HDAI.app` (또는 Finder 더블클릭)
  - CLI: `AGPilot0017/bin/hdai start` / `status` / `models` / `stop`
  - 종료 시 `hdai stop` 또는 `Ctrl+C`로 4개 로컬 백엔드 프로세스 전체 정상 종료 확인 (`ORPHAN_PROCESSES: []`).

## 3. HD2AI — Pi Beta Server Agent Deployment

- **PO Beta 접속 URL:** `https://hd2lab.duckdns.org/admin/hd2ai-beta/`
- **Active Releases on Pi:**
  - Frontend (`beta` profile): `2026.12.07.2` (`SHA256: 6a5758a17143dc730ec407dda6071d25de84ce6f07faf2ff263b3c14fc9261ff`, `index-BoQySATt.css` pure Monochrome, `previous: 2026.12.07.1`)
  - AGCore (`hd2lab-agcore.service`, port `8200`): `/var/www/releases/agcore/b01-e2cc8ad` (`93-b01.conf`, SQLite `ExecutionLedger` at `/var/lib/hd2lab-agcore/workflow_ledger.db`)
  - AGTools (`hd2lab-agtools.service`, port `8006`): `/var/www/releases/agtools/b01-a3fa49a` (`93-b01.conf`)
- **Production Isolation Verified:**
  - `hd2lab-agcore-public.service` (port `8201`, `1.0.0-mvp`): **active, untouched**
  - `/HD2AI/` (`public` profile `2026.11.26.1`): **untouched**
- **Pre-deploy Backup:** `/var/backups/hd2ai-b01-pre-20261207/` (`agcore-92-r32.conf`, `agtools-92-r32.conf`, `hd2ai-releases-catalog.json`)

## 4. Verification Results (Executed vs Unexecuted)

### Executed & Passed
1. **Upstream Regression:** AGCore **113/113 PASS**, AGTools **31/31 PASS**, HD2AI Beta `tsc -b` 0 errors / `vite build` PASS.
2. **Live NVIDIA Functional E2E (B-01~B-10 excl. B-07):** **9/9 PASS** (전 시나리오 `status=completed`, `missing=0`, B-02/B-03 Office Evidence 직접 충족, B-10 승인 정지→재개→실제 삭제 완료).
3. **Pi Beta Deployment Health & Live Product E2E:**
   - `hd2lab-agtools`, `hd2lab-agcore`, `hd2lab-agcore-public`, `hd2lab-ai-gateway`: **4/4 `active`**
   - Beta Frontend via `auth.sock`: `/_hd2ai_release/beta/`, `profile.js`, `assets/index-bKm9W3nl.js`, `assets/index-C0J505vm.css` **4/4 `HTTP 200`**
   - AGTools `/api/v1/tools/manifest`: **10 canonical tools**, `/api/v1/r3/office/capabilities`: **`HTTP 404`**
   - Live Pi Beta SSE E2E (`POST /api/v1/agent/runs` → `hd2lab-agcore` `8200` ↔ `hd2lab-ai-gateway` `nvidia/nemotron-3.5-super-vl-120b-a12b`): `math.calculate` + `workspace_create_file` (`b01_check.txt`, `391`) → `artifact.file` → `run.completed` (`status=completed`, `runtime_engine=langgraph_r1`) **PASS**.
4. **HDAI macOS Standalone Assembly Verification (`dist/HDAI.app`):**
   - `start --no-open`: DTA(`8767`), AGTools(`8781`), AGCore(`8782`), Shell(`8780`) **4/4 healthy (`ok`)**
   - Frontend `/`, `/profile.js`, DTA Console `http://127.0.0.1:8767/`: **200 OK**
   - Local Workspace 생성 (`POST /api/v1/workspaces` → `ws_81e765d67e4a`): **PASS** (서버 인증 불필요)
   - `stop`: 4개 프로세스 전원 정상 종료, **`ORPHAN_PROCESSES: []`**

### Unexecuted / Known Issues (PASS로 변경하지 않음)
- **B-07 / GAP-05 (Preview / PDF / Vision):** 로컬 Mac 테스트벤치에 `soffice`/`pdftoppm`/Vision 모델 미구성으로 **BLOCKED**.
- **Frozen-12 / Confirm-4 단독 러너:** 본 릴리스 패스에서 별도 미실행 (113개 회귀 + 9/9 Live NVIDIA E2E로 핵심 경로 검증).
- **HDAI Standalone 실모델 대화 E2E:** PO가 DTA(`http://127.0.0.1:8767`)에서 본인의 Cloud/Local 모델 및 API Key를 직접 입력해 UAT 수행 필요 (Credential 비하드코딩 정책).
- **Smoke 7/7 및 브라우저 UI 클릭 E2E:** API/SSE/Asset 레벨 검증 완료; 실제 브라우저 로그인 후 UI 클릭 UAT는 PO UAT Checklist로 이관.

## 5. PO UAT Checklist

### HD2AI Pi Beta (`https://hd2lab.duckdns.org/admin/hd2ai-beta/`)
- [ ] 관리자 SSO 로그인 후 `/admin/hd2ai-beta/` 정상 로드 (콘솔 404 없음)
- [ ] 워크스페이스 파일 업로드/조회 및 일반 대화 SSE 스트리밍 확인
- [ ] XLSX 분석(`office.xlsx.analyze`) / DOCX 비교(`office.docx.compare`) / PPTX 생성(`office.pptx.generate`) 확인
- [ ] 파괴적 작업(`workspace_delete_file`) 시 승인 정지 → 승인 버튼 → 재개 및 삭제 완료 확인

### HDAI Standalone Mac (`AGPilot0017/dist/HDAI.app`)
- [ ] `open AGPilot0017/dist/HDAI.app` 실행 시 브라우저 자동 오픈 및 `http://127.0.0.1:8780/health` 전체 `ok` 확인
- [ ] 우측 하단 **Model Settings (DTA)** (`http://127.0.0.1:8767`)에서 Cloud 또는 Local(Ollama 등) Provider/Model/API Key 등록 및 연결 테스트
- [ ] HDAI UI에서 로컬 워크스페이스 생성 → 파일 작성/계산/분석 E2E 확인
- [ ] `AGPilot0017/bin/hdai stop` 실행 후 백엔드 프로세스 잔존 0건 확인

## 6. Rollback Procedures

### HD2AI Pi Beta Rollback
```bash
# 1. Revert Frontend Beta release (2026.12.07.1 -> 2026.12.01.3)
sudo -u hd2lab-admin PYTHONPATH=/usr/local/lib/hd2lab-admin /opt/hd2lab-admin-venv/bin/python -c \
  'from pathlib import Path; from admin_auth.hd2ai_releases import ReleaseStore; print(ReleaseStore(Path("/var/lib/hd2lab-admin/hd2ai-releases")).assign("beta", "2026.12.01.3", "2026.12.07.1"))'

# 2. Revert AGCore & AGTools drop-ins to 92-r32.conf
sudo rm -f /etc/systemd/system/hd2lab-agcore.service.d/93-b01.conf \
           /etc/systemd/system/hd2lab-agtools.service.d/93-b01.conf
sudo systemctl daemon-reload
sudo systemctl restart hd2lab-agtools.service hd2lab-agcore.service
```

### HDAI Standalone Rollback
- `AGPilot0017/bin/hdai stop` 실행 후 `rm -rf AGPilot0017/dist/HDAI.app` (로컬 워크스페이스 데이터는 `~/Library/Application Support/HDAI/workspace`에 보존됨).
