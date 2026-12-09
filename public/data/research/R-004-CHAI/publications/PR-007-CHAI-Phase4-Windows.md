# PR-007 — CHAI B0.1 Phase 4-WIN: Windows x64 빌드·스모크

- 날짜: 2026-12-09 · 브랜치 **beta** · 빌드 커밋 `b1e89e0e4e6ed6ddf1ff5dba33f9a1ccd40c2327`
- 워크플로: `.github/workflows/windows-x64.yml` (GitHub-hosted `windows-latest` 1개, workflow_dispatch + push)
- 릴리스 라인: draft `v0.1.0-rc.1` (release id `474698578`) — Windows 자산만 추가, macOS 자산은 그대로
- 스모크 판정: **PASS** — PASS 12
- 러너: Microsoft Windows NT 10.0.26100.0 · build 26100 · AMD64

## 1. 만든 것

같은 프런트(`apps/web`)·같은 엔진(`apps/host`)·같은 동결 사이드카(PyInstaller onedir)를 Windows에서
네이티브로 빌드했다. 새 엔진·게이트웨이·프레임워크·DB는 없다. Python/Node/Rust는 런타임에 필요 없다.

| 자산 | 크기 | sha256 |
|---|---|---|
| `CH2AI-server-bundle-0.1.0-windows-x64.zip` | 40.57 MB | `8a8cc170c0bbbfedc6ef318940267bed91b66b1f9ee727dcc681facf3a660740` |
| `ch2ai.ps1` | 0.01 MB | `6aca108bb30be88af28bd4db0b0a1298733589e5375d563b072c6d3027f8e0a1` |
| `CHAI-0.1.0-windows-x64-portable.zip` | 42.38 MB | `84d9e729d198d9b2858c06b7f934c62f1ccbd0638a990b420d7d23f83bb7d4ae` |
| `chai-host-sidecar-0.1.0-windows-x64.zip` | 39.67 MB | `ec391205f772b545c9caaaa7054053c610a58b861e469abfe957413e97efdfdc` |
| `CHAI_0.1.0_x64-setup.exe` | 36.57 MB | `6612a52f37100afa2bb724dbacd907df8295aa6fcf5b18e2a5d757de6441cb1b` |
| `CHAI_0.1.0_x64_en-US.msi` | 42.56 MB | `4c006076ef339186b6c18b968efaee354b7aefa3cb07994fc37abebbbeff9c8f` |
| `KNOWN-ISSUES-WINDOWS.md` | 0.0 MB | `1d34478c97ec13b887bd658c25159a138685254585e6ccf1745732f36370e562` |
| `RELEASE-PHASE4-WINDOWS.md` | 0.01 MB | `22a4012b27f79a984a4a5a6dd8cfff7a723e00b09a334472a2543be205591cd5` |
| `windows-smoke.json` | 0.01 MB | `82fa18a61c9be155e2123472f59a3e1fbe441adfa99e6f00b237d6b122475e43` |
| `windows-smoke.log` | 0.0 MB | `a5e8063d494df40db4faa6963b3a23ca5759bcfb901f20c52f3e12a6f2ce6727` |

포터블 ZIP: 포함(W05 독립 실행 검증 통과)

## 2. 스모크 (실제 Windows 러너)

| ID | 항목 | 판정 | 근거 |
|---|---|---|---|
| W01 | Desktop 설치·실행(NSIS) | **PASS** | NSIS /S 설치 후 chai-desktop.exe 기동, /healthz 200 |
| W02 | 사이드카 자동 기동·health | **PASS** | status=ok runtime=create_deep_agent frozen_sidecar=True |
| W03 | Production Frontend 렌더링 | **PASS** | Chromium 렌더: productText=CH2AI, status-panel/settings 확인 (WebView2 픽셀은 NOT-RUN) |
| W04 | Provider·Model 설정 저장 | **PASS** | stored_keys=NVIDIA_API_KEY,NVIDIA_BASE_URL,NVIDIA_MODEL, settings.json=True |
| W06 | 앱 종료·사이드카 종료 | **PASS** | graceful=True forced=False sidecar_gone=True port_released=True elapsed_ms=1153 |
| W07 | 재실행 후 설정·세션 유지 | **PASS** | settings_persisted=True sessions_http=True sessions=0 db_files=checkpoints.sqlite3,recall.sqlite3,sessions.sqlite3,store.sqlite3 (실제 채팅 세션 내용은 NOT-RUN) |
| W05 | 한글·공백 경로 처리 | **PASS** | sidecar_health=ok; front_http=200; settings_saved=True; portable_health=ok |
| W01B | MSI 설치 패키지 검증 | **PASS** | msiexec /qn 설치 후 <ci-profile>\AppData\Local\CHAI\chai-desktop.exe 존재 |
| W08 | Server Bundle 압축 해제·실행 | **PASS** | start=0 health=True front=200 sessions=200 frozen_in_bundle=True |
| W09 | Server restart·stop | **PASS** | pid 1200 -> 7968 health=True stop=0 port_released=True |
| W10 | Backup·Restore | **PASS** | backup_zip=True restore=0 restored_model=before-backup stop=0 |
| W11 | Secret 및 개발자 절대경로 스캔 | **PASS** | blocking=0 informational=22 |

실행하지 않은 항목:

- WebView2 데스크톱 창 픽셀 증거 — Runner 세션에서 화면 캡처를 수행하지 않음(PO UAT)
- 실제 LLM Live Chat — Runner에 provider 자격증명 없음(WO §6 조건 미충족)
- 세션 대화 내용 복원 — Live run 없이 세션을 생성할 수 없음(설정·SQLite 파일 지속만 확인)

## 3. 실행 방법

```powershell
Start-Process .\CHAI_0.1.0_x64-setup.exe -ArgumentList "/S" -Wait   # 또는 msiexec /i ... /qn
# 설치 폴더 chai-desktop.exe 실행 → 셸이 사이드카를 :8787(충돌 시 임시 포트)에 띄우고 창을 이동

Expand-Archive CH2AI-server-bundle-0.1.0-windows-x64.zip -DestinationPath .
cd ch2ai-0.1.0
pwsh -File apps/server/ch2ai.ps1 start      # 기본 오리진 http://<loopback>:8790 단일 오리진 (127.0.0.1 바인딩)
pwsh -File apps/server/ch2ai.ps1 backup  D:\backup\ch2ai
pwsh -File apps/server/ch2ai.ps1 restore D:\backup\ch2ai.zip
pwsh -File apps/server/ch2ai.ps1 stop
```

## 4. 한계

- 미서명 — SmartScreen 경고 시 '추가 정보 → 실행'. 코드 서명은 이번 범위가 아니다.
- WebView2 Runtime 필요 — Windows 11 기본 포함, 없으면 NSIS 부트스트래퍼가 내려받는다(인터넷 필요).
- CH2AI는 Windows Service 미지원(수동 start/stop). `stop`은 SIGTERM이 없어 강제 종료이며, WAL·원자적
  settings.json으로 재시작 후 데이터가 유지된다(W09/W10 실측).
- 이 러너는 Windows Server 계열이다. 실제 Windows 10/11 데스크톱의 설치·업그레이드 UX, 다중 모니터·고DPI
  렌더링, WebView2 창 픽셀은 [NOT-RUN]으로 남긴다.
- 인증은 단일 공유 토큰(CHAI_ACCESS_TOKEN) — 사용자별 격리 전까지 기본 바인딩 127.0.0.1, 외부 공개 금지.

## 5. 지능 결과와의 관계

Windows 빌드로 Intelligence Benchmark를 다시 돌리지 않았다. Phase 3 지능 결과(E-001·BR-001)와
Phase 4 macOS 결과(E-005·PR-006)는 변경하지 않았고, Intelligence Score는 계속 미평가다.
이 문서의 PASS/FAIL은 기능·제품 스모크이지 지능 점수가 아니다.
